"""读取并原子保存用户配置 / Load and atomically save user configuration."""

import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

import yaml

from .models import AdapterSpec, HostConfig

BUILTIN_DIR = Path(__file__).with_name("builtin_adapters")
NAME_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.-]*")
ENV_PATTERN = re.compile(r"[A-Za-z_][A-Za-z_0-9]*")
DEFAULTS = {
    "connect_timeout_sec": 8,
    "default_mode": "read_only",
    "default_gpu_policy": "forbid",
}


@dataclass
class Config:
    path: Path
    defaults: dict
    hosts: dict[str, HostConfig]
    adapters: dict[str, AdapterSpec]


def config_path(path: str | Path | None = None) -> Path:
    return Path(path or os.getenv("POLYPHONIA_CONFIG") or "~/.config/polyphonia/config.yaml").expanduser()


def read_mapping(path: Path) -> dict:
    resolved = path.resolve()
    if resolved.name == "auth.json" or ".ssh" in resolved.parts or path.name == "auth.json":
        raise ValueError("Credential files cannot be used as Polyphonia configuration")
    with path.open(encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise ValueError("Expected a YAML mapping")
    return data


def parse_host(data: dict, defaults: dict) -> HostConfig:
    host = HostConfig.from_dict({"connect_timeout_sec": defaults["connect_timeout_sec"], **data})
    if not isinstance(host.name, str) or not NAME_PATTERN.fullmatch(host.name):
        raise ValueError("Invalid host name")
    if host.kind not in ("local", "ssh"):
        raise ValueError("Host kind must be local or ssh")
    if host.kind == "ssh" and (
        not isinstance(host.ssh_target, str)
        or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@:%\[\]-]*", host.ssh_target)
    ):
        raise ValueError("Invalid SSH target")
    if type(host.connect_timeout_sec) is not int or host.connect_timeout_sec < 1:
        raise ValueError("SSH connect timeout must be a positive integer")
    if not isinstance(host.enabled, bool):
        raise ValueError("Host enabled must be a boolean")
    if not isinstance(host.allowed_repos, list) or any(
        not isinstance(root, str) or not root.strip() for root in host.allowed_repos
    ):
        raise ValueError("allowed_repos must contain path strings")
    if any(value is not None and not isinstance(value, str) for value in (host.proxy_url, host.path_prefix)):
        raise ValueError("Proxy URL and PATH prefix must be strings")
    host.label = host.label or host.name
    return host


def builtin_adapters() -> dict[str, AdapterSpec]:
    adapters = {
        name: AdapterSpec(name, driver=name, label=label, builtin=True, supports_sessions=True)
        for name, label in (("codex", "Codex"), ("antigravity", "Antigravity"))
    }
    for path in sorted(BUILTIN_DIR.glob("*.yaml")):
        spec = parse_adapter({**read_mapping(path), "builtin": True}, path.parent)
        spec.adapter_file = f"adapters/{path.name}"
        adapters[spec.name] = spec
    return adapters


def parse_adapter(data: dict, directory: Path, inherited: AdapterSpec | None = None) -> AdapterSpec:
    file = data.get("adapter_file")
    merged = inherited.to_dict() if inherited else {}
    if file:
        relative = Path(file).expanduser()
        path = directory / relative
        if not path.is_file() and relative.parent == Path("adapters"):
            path = BUILTIN_DIR / relative.name
        if path.suffix.lower() not in (".yaml", ".yml", ".json"):
            raise ValueError("Adapter files must use YAML or JSON")
        merged.update(read_mapping(path))
    spec = AdapterSpec.from_dict({**merged, **data})
    if not isinstance(spec.name, str) or not NAME_PATTERN.fullmatch(spec.name):
        raise ValueError("Invalid adapter name")
    if spec.driver not in ("generic_cli", "codex", "antigravity"):
        raise ValueError("Unknown adapter driver")
    if spec.driver == "generic_cli" and (
        not isinstance(spec.binary, str) or not spec.binary or spec.binary.startswith("-") or "\0" in spec.binary
    ):
        raise ValueError("A generic adapter requires a valid binary")
    if spec.prompt_mode not in ("stdin", "arg"):
        raise ValueError("Adapter prompt_mode must be stdin or arg")
    if not isinstance(spec.enabled, bool):
        raise ValueError("Adapter enabled must be a boolean")
    for key in ("probe_args", "read_only_args", "write_args", "env_passthrough"):
        values = getattr(spec, key)
        if not isinstance(values, list) or any(not isinstance(value, str) or "\0" in value for value in values):
            raise ValueError(f"{key} must be a list of strings")
    if any(not ENV_PATTERN.fullmatch(key) for key in spec.env_passthrough):
        raise ValueError("Invalid environment variable name")
    if any(value is not None and not isinstance(value, str) for value in (spec.prompt_flag, spec.cwd_flag)):
        raise ValueError("Adapter flags must be strings")
    spec.label = spec.label or spec.name
    return spec


def load_config(path: str | Path | None = None) -> Config:
    path = config_path(path)
    data = read_mapping(path) if path.exists() else {}
    if not isinstance(data.get("defaults", {}), dict):
        raise ValueError("defaults must be a mapping")
    defaults = {**DEFAULTS, **data.get("defaults", {})}
    if not isinstance(data.get("hosts", []), list):
        raise ValueError("hosts must be a list")
    if not isinstance(data.get("adapters", {}), dict):
        raise ValueError("adapters must be a mapping")
    hosts = {}
    for entry in data.get("hosts", [{"name": "local", "label": "Local"}]):
        host = parse_host(entry, defaults)
        if host.name in hosts:
            raise ValueError("Duplicate host name")
        hosts[host.name] = host
    adapters = builtin_adapters()
    for name, entry in data.get("adapters", {}).items():
        adapters[name] = parse_adapter({**entry, "name": name}, path.parent, adapters.get(name))
    return Config(path, defaults, hosts, adapters)


def save_config(config: Config) -> None:
    data = {
        "defaults": config.defaults,
        "hosts": [host.to_dict() for host in config.hosts.values()],
        "adapters": {name: spec.to_dict() for name, spec in config.adapters.items()},
    }
    path = config.path
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        temporary = Path(stream.name)
        try:
            yaml.safe_dump(data, stream, sort_keys=False, allow_unicode=True)
            stream.flush()
            os.fsync(stream.fileno())
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)
