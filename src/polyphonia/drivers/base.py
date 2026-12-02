"""代理驱动契约与共享结果 / Agent driver contract and shared results."""

from abc import ABC, abstractmethod

from ..guardrails import format_guarded_prompt
from ..models import HostConfig


class AgentDriver(ABC):
    """所有代理共用的调度与观察接口 / Shared dispatch and observation interface."""

    @abstractmethod
    def probe(self, transport) -> dict:
        pass

    @abstractmethod
    def list_sessions(self, transport, host_name, limit=25) -> list:
        pass

    @abstractmethod
    def peek(self, transport, host_name, session_id, tail=6) -> dict:
        pass

    @abstractmethod
    def dispatch(self, transport, host_name, prompt, cwd, policy, target_session=None) -> dict:
        pass

    def await_turn(self, transport, session_id, after_ts=None, timeout_sec=120, poll_interval=2.0) -> dict:
        return {"status": "unsupported", "detail": "This adapter does not support turn polling"}


def guarded_prompt(transport, host_name, prompt, cwd, policy):
    host = getattr(transport, "host", None)
    if not isinstance(host, HostConfig):
        host = HostConfig(host_name, kind=getattr(transport, "kind", "local"))
    return format_guarded_prompt(prompt, policy, host, cwd)


def command_probe(transport, binary, probe_args=()) -> dict:
    # 参数通过位置变量传入固定 shell 内建命令 / Pass the binary to a fixed shell builtin as a positional argument.
    result = transport.run(["sh", "-c", 'command -v "$1"', "sh", binary], timeout=8)
    if result.returncode:
        return {"available": False, "detail": f"{binary} was not found on PATH"}
    info = {"available": True, "path": result.stdout.strip()}
    if probe_args:
        version = transport.run([binary, *probe_args], timeout=8)
        if version.returncode == 0:
            info["version"] = (version.stdout or version.stderr).strip()
        else:
            info["detail"] = f"Version probe exited with status {version.returncode}"
    return info


def dispatch_result(result, status="completed", **metadata):
    if result.returncode:
        status = "failed"
    return {
        "status": status,
        "stdout": result.stdout,
        "stderr": result.stderr,
        "returncode": result.returncode,
        **metadata,
    }
