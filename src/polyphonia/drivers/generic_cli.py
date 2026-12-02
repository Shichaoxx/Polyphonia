"""执行声明式命令行适配器 / Run declarative CLI adapters."""

import os

from ..transport import CSRF_ENV, CommandResult
from .base import AgentDriver, command_probe, dispatch_result, guarded_prompt

# 提示只进入 Python 子进程的参数数组 / The prompt only enters the Python child's argument array.
ARG_RUNNER = """
import json
import subprocess

try:
    result = subprocess.run(
        PAYLOAD["argv"], cwd=PAYLOAD["cwd"], stdin=subprocess.DEVNULL,
        capture_output=True, encoding="utf-8", errors="replace", timeout=PAYLOAD["timeout"],
    )
    receipt = {"returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
except FileNotFoundError:
    receipt = {"returncode": 127, "stdout": "", "stderr": "Adapter binary or working directory was not found"}
except subprocess.TimeoutExpired:
    receipt = {"returncode": 124, "stdout": "", "stderr": "Adapter command timed out"}
print(json.dumps(receipt))
"""
BASE_ENV = {
    "PATH", "HOME", "USER", "LOGNAME", "SHELL", "LANG", "TERM", "TMPDIR", "TEMP", "TMP",
    "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_STATE_HOME", "SSL_CERT_FILE",
    "SSL_CERT_DIR", "http_proxy", "https_proxy", "all_proxy", "no_proxy",
    "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
}


class GenericCliDriver(AgentDriver):
    """按照配置选择参数和提示输入模式 / Select flags and prompt input mode from configuration."""

    def __init__(self, spec):
        self.spec = spec

    def probe(self, transport) -> dict:
        return command_probe(transport, self.spec.binary, self.spec.probe_args)

    def list_sessions(self, transport, host_name, limit=25) -> list:
        return []

    def peek(self, transport, host_name, session_id, tail=6) -> dict:
        return {"supported": False, "session_id": session_id, "detail": "This adapter does not support session peek"}

    def dispatch(self, transport, host_name, prompt, cwd, policy, target_session=None) -> dict:
        if target_session is not None:
            return {"status": "failed", "error": {"code": "unsupported_session", "detail": "This adapter cannot resume a session"}}
        spec = self.spec
        args = spec.read_only_args if policy.mode == "read_only" else spec.write_args
        argv = [spec.binary, *args]
        if spec.cwd_flag:
            argv.extend([spec.cwd_flag, cwd])
        prompt = guarded_prompt(transport, host_name, prompt, cwd, policy)
        remote = getattr(transport, "kind", "local") == "ssh"
        # SSH 使用远端环境，本机只传递基础变量和显式声明的变量 / Use the remote environment over SSH and an explicit local allowlist.
        allowed = BASE_ENV.union(spec.env_passthrough) - {CSRF_ENV}
        env = None if remote else {
            key: os.environ[key] for key in os.environ if key in allowed or key.startswith("LC_")
        }
        if spec.prompt_mode == "stdin":
            if spec.prompt_flag:
                argv.append(spec.prompt_flag)
            result = transport.run(argv, cwd=cwd, env=env, stdin_bytes=prompt.encode("utf-8"), timeout=policy.timeout_sec)
        else:
            if spec.prompt_flag:
                argv.append(spec.prompt_flag)
            argv.append(prompt)
            if remote:
                data = transport.run_python(
                    ARG_RUNNER, {"argv": argv, "cwd": cwd, "timeout": policy.timeout_sec},
                    timeout=policy.timeout_sec + 3,
                )
                result = CommandResult(**data, duration_ms=0)
            else:
                result = transport.run(argv, cwd=cwd, env=env, timeout=policy.timeout_sec)
        return dispatch_result(result)
