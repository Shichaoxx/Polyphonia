"""执行前校验策略并生成代理约束 / Validate dispatch policy and format agent instructions."""

import os
import posixpath

from .models import DispatchPolicy, GpuInfo, HostConfig


class GuardrailViolation(ValueError):
    """带稳定错误码的护栏拒绝 / Policy rejection with a stable error code."""

    def __init__(self, code: str, detail: str):
        super().__init__(detail)
        self.code = code
        self.detail = detail

    def to_dict(self) -> dict:
        return {"code": self.code, "detail": self.detail}


def scope_roots(policy: DispatchPolicy) -> list[str]:
    scope = policy.repo_scope
    if scope is None or scope == "":
        return []
    if isinstance(scope, str):
        return [scope]
    if isinstance(scope, list) and all(isinstance(root, str) and root.strip() for root in scope):
        return scope
    raise GuardrailViolation("invalid_repo_scope", "repo_scope must be a path or a list of paths")


def normalize_path(path: str, host: HostConfig) -> str:
    if not isinstance(path, str) or not path.strip() or "\0" in path:
        raise GuardrailViolation("invalid_cwd", "Expected a non-empty path")
    if host.kind == "local":
        return os.path.realpath(os.path.expanduser(path))
    # 远端路径按 POSIX 语义处理 / Use POSIX semantics for remote paths.
    return posixpath.normpath(path)


def validate_scope(host: HostConfig, cwd: str, policy: DispatchPolicy) -> None:
    if policy.mode not in ("read_only", "write"):
        raise GuardrailViolation("invalid_mode", "mode must be read_only or write")
    if policy.gpu_policy not in ("forbid", "allow", "require_free"):
        raise GuardrailViolation("invalid_gpu_policy", "gpu_policy must be forbid, allow, or require_free")
    if type(policy.min_free_gpus) is not int or policy.min_free_gpus < 0:
        raise GuardrailViolation("invalid_min_free_gpus", "min_free_gpus must be a non-negative integer")
    if type(policy.timeout_sec) is not int or policy.timeout_sec < 1:
        raise GuardrailViolation("invalid_timeout", "timeout_sec must be a positive integer")
    path = normalize_path(cwd, host)
    for field, roots in (("allowed_repos", host.allowed_repos), ("repo_scope", scope_roots(policy))):
        if not roots:
            continue
        normalized = [normalize_path(root, host) for root in roots]
        if not path.startswith("/") or any(not root.startswith("/") for root in normalized):
            raise GuardrailViolation(field, f"Scoped paths for {field} must be absolute")
        if not any(path == root or path.startswith(root.rstrip("/") + "/") for root in normalized):
            raise GuardrailViolation(field, f"Working directory is outside {field}")


def validate_gpus(policy: DispatchPolicy, gpus: list[GpuInfo]) -> None:
    if policy.gpu_policy == "require_free":
        required = max(1, policy.min_free_gpus)
        free = sum(gpu.is_free for gpu in gpus)
        if free < required:
            raise GuardrailViolation("insufficient_free_gpus", f"Required {required} free GPU(s), found {free}")


def validate_dispatch(host: HostConfig, cwd: str, policy: DispatchPolicy, gpus: list[GpuInfo]) -> None:
    validate_scope(host, cwd, policy)
    validate_gpus(policy, gpus)


def format_guarded_prompt(prompt: str, policy: DispatchPolicy, host: HostConfig, cwd: str) -> str:
    mode = (
        "READ ONLY. Inspect and report. Do not modify files or persistent state."
        if policy.mode == "read_only" else "WRITE. Limit changes to the allowed repository scope."
    )
    gpu = {
        "forbid": "FORBID GPU/MODEL LAUNCH. Do not launch GPU jobs or model inference, training, or servers.",
        "allow": "GPU use is permitted.",
        "require_free": f"Use only free GPUs. At least {max(1, policy.min_free_gpus)} must be available.",
    }[policy.gpu_policy]
    return "\n".join([
        "[POLYPHONIA GUARDRAILS]",
        f"Mode ({policy.mode}): {mode}",
        f"GPU policy ({policy.gpu_policy}): {gpu}",
        f"Host: {host.name}",
        f"Allowed host repositories: {', '.join(host.allowed_repos) or 'unrestricted'}",
        f"Allowed repo scope: {', '.join(scope_roots(policy)) or 'unrestricted'}",
        f"Working directory: {cwd}",
        "[/POLYPHONIA GUARDRAILS]",
        "",
        prompt,
    ])
