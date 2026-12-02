"""通过本机和 SSH 执行固定命令 / Execute fixed commands locally and over SSH."""

import base64
import csv
import io
import json
import os
import re
import shlex
import subprocess
import time
from dataclasses import dataclass

from .models import GpuInfo, HostConfig

# 引导程序兼容 Python 3.8，程序和数据均来自标准输入 / Python 3.8 bootstrap receives code and data over stdin.
PYTHON_BOOTSTRAP = (
    "import base64,json,sys;"
    "data=json.loads(base64.b64decode(sys.stdin.buffer.read(),validate=True));"
    "exec(compile(data['script'],'<polyphonia>','exec'),"
    "{'__name__':'__main__','PAYLOAD':data['payload']})"
)
GPU_QUERY = [
    "nvidia-smi", "--query-gpu=index,name,memory.used,memory.total,utilization.gpu",
    "--format=csv,noheader,nounits",
]
CSRF_ENV = "ANTIGRAVITY_CSRF_TOKEN"


@dataclass
class CommandResult:
    returncode: int
    stdout: str
    stderr: str
    duration_ms: int


class TransportError(RuntimeError):
    """命令成功返回结构化结果之前发生的错误 / Failure before a command returns structured data."""


def execute(argv, cwd=None, env=None, stdin_bytes=None, timeout=30) -> CommandResult:
    start = time.monotonic()

    def result(code, stdout=b"", stderr=b""):
        return CommandResult(
            code, (stdout or b"").decode("utf-8", errors="replace"),
            (stderr or b"").decode("utf-8", errors="replace"),
            round((time.monotonic() - start) * 1000),
        )

    try:
        completed = subprocess.run(
            argv, cwd=cwd, env=env, input=stdin_bytes,
            stdin=subprocess.DEVNULL if stdin_bytes is None else None,
            capture_output=True, timeout=timeout,
        )
    except FileNotFoundError as exc:
        return result(127, stderr=os.fsencode(str(exc)))
    except subprocess.TimeoutExpired as exc:
        return result(124, exc.stdout, b"Command timed out")
    return result(completed.returncode, completed.stdout, completed.stderr)


class LocalTransport:
    """本机执行和通用探测 / Local execution and shared probes."""

    kind = "local"

    def __init__(self, host_config: HostConfig | None = None):
        self.host = host_config

    def run(self, argv, cwd=None, env=None, stdin_bytes=None, timeout=30) -> CommandResult:
        # 专用 HTTP 凭据不进入子进程 / Keep the HTTP-only credential out of child processes.
        source = os.environ if env is None else env
        child_env = {key: source[key] for key in source if key != CSRF_ENV}
        return execute(argv, cwd, child_env, stdin_bytes, timeout)

    def run_python(self, script_source: str, payload=None, timeout=20):
        packet = json.dumps({"script": script_source, "payload": payload}).encode("utf-8")
        result = self.run(
            ["python3", "-c", PYTHON_BOOTSTRAP],
            stdin_bytes=base64.b64encode(packet), timeout=timeout,
        )
        if result.returncode:
            raise TransportError(result.stderr.strip() or f"Python exited with status {result.returncode}")
        try:
            return json.loads(result.stdout)
        except ValueError as exc:
            raise TransportError("Host Python returned invalid JSON") from exc

    def probe_gpus(self) -> list[GpuInfo]:
        result = self.run(GPU_QUERY, timeout=10)
        if result.returncode:
            return []
        gpus = []
        for row in csv.reader(io.StringIO(result.stdout), skipinitialspace=True):
            if len(row) != 5:
                continue
            index, name, used, total, utilization = (item.strip() for item in row)
            try:
                index, used, total, utilization = map(int, (index, used, total, utilization))
            except ValueError:
                # 跳过驱动未报告指标的卡 / Skip devices with unavailable metrics.
                continue
            gpus.append(GpuInfo(index, name, used, total, utilization, used <= 1024 and utilization <= 10))
        return gpus

    def check_reachable(self) -> tuple[bool, int, str]:
        return True, 0, "Local"


class SshTransport(LocalTransport):
    """通过 SSH 传输固定参数与独立的标准输入 / Send fixed arguments and an independent stdin stream over SSH."""

    kind = "ssh"

    def __init__(self, host_config: HostConfig):
        self.host = host_config

    def run(self, argv, cwd=None, env=None, stdin_bytes=None, timeout=30) -> CommandResult:
        target = self.host.ssh_target
        if not target or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@:%\[\]-]*", target):
            raise ValueError("Invalid SSH target")
        ssh = ["ssh", "-o", "BatchMode=yes", "-o", f"ConnectTimeout={self.host.connect_timeout_sec}"]
        if stdin_bytes is None:
            ssh.append("-n")
        assignments = []
        if self.host.path_prefix:
            prefix = self.host.path_prefix
            # 只展开固定的远端 HOME 前缀 / Expand only the fixed remote HOME prefix.
            if prefix == "$HOME" or prefix.startswith("$HOME/"):
                prefix = '"$HOME"' + shlex.quote(prefix[len("$HOME"):])
            else:
                prefix = shlex.quote(prefix)
            assignments.append(f'PATH={prefix}:"$PATH"')
        variables = dict(env or {})
        if self.host.proxy_url:
            variables.update(dict.fromkeys(("http_proxy", "https_proxy", "all_proxy"), self.host.proxy_url))
        for key, value in variables.items():
            if key == CSRF_ENV or not re.fullmatch(r"[A-Za-z_][A-Za-z_0-9]*", key):
                raise ValueError("Invalid SSH environment variable")
            assignments.append(f"{key}={shlex.quote(value)}")
        command = " ".join([*assignments, shlex.join(argv)])
        if cwd:
            # 单独引用工作目录，且只在切换成功后运行 / Quote the directory and execute only after a successful cd.
            directory = cwd if cwd.startswith("/") else f"./{cwd}"
            command = f"cd {shlex.quote(directory)} && {command}"
        return super().run([*ssh, "--", target, command], stdin_bytes=stdin_bytes, timeout=timeout)

    def check_reachable(self) -> tuple[bool, int, str]:
        result = self.run(["true"], timeout=self.host.connect_timeout_sec + 2)
        return result.returncode == 0, result.duration_ms, result.stderr.strip() or (
            "SSH reachable" if result.returncode == 0 else f"SSH exited with status {result.returncode}"
        )
