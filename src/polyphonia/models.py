"""配置、会话与任务记录 / Configuration, sessions, and dispatch records."""

from dataclasses import asdict, dataclass, field
from typing import Self


class DictModel:
    """以普通字典交换结构化数据 / Exchange structured data as plain dictionaries."""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        if not isinstance(data, dict):
            raise ValueError(f"{cls.__name__} requires an object")
        return cls(**data)


@dataclass
class GpuProcess(DictModel):
    pid: int
    user: str
    memory_mb: int
    mine: bool


@dataclass
class GpuInfo(DictModel):
    index: int
    name: str
    memory_used_mb: int
    memory_total_mb: int
    utilization_pct: int
    is_free: bool
    processes: list[GpuProcess] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        gpu = super().from_dict(data)
        gpu.processes = [GpuProcess.from_dict(item) if isinstance(item, dict) else item for item in gpu.processes]
        return gpu


@dataclass
class HostConfig(DictModel):
    name: str
    kind: str = "local"
    label: str = ""
    enabled: bool = True
    ssh_target: str | None = None
    proxy_url: str | None = None
    path_prefix: str | None = None
    connect_timeout_sec: int = 8
    allowed_repos: list[str] = field(default_factory=list)


@dataclass
class AdapterSpec(DictModel):
    name: str
    driver: str = "generic_cli"
    label: str = ""
    enabled: bool = True
    builtin: bool = False
    binary: str | None = None
    probe_args: list[str] = field(default_factory=list)
    read_only_args: list[str] = field(default_factory=list)
    write_args: list[str] = field(default_factory=list)
    cwd_flag: str | None = None
    prompt_mode: str = "stdin"
    prompt_flag: str | None = None
    supports_sessions: bool = False
    description: str = ""
    homepage: str = ""
    env_passthrough: list[str] = field(default_factory=list)
    adapter_file: str | None = None
    category: str = "coding"


@dataclass
class AgentSession(DictModel):
    session_id: str
    host: str
    adapter: str
    title: str = ""
    cwd: str = ""
    status: str = "idle"
    updated_at: str | None = None
    rollout_path: str | None = None
    metadata: dict = field(default_factory=dict)


@dataclass
class DispatchPolicy(DictModel):
    mode: str = "read_only"
    gpu_policy: str = "forbid"
    min_free_gpus: int = 0
    repo_scope: str | list[str] | None = None
    timeout_sec: int = 180


@dataclass
class DispatchRecord(DictModel):
    dispatch_id: str
    created_at: str
    updated_at: str
    host: str
    adapter: str
    target_session: str | None
    cwd: str
    prompt_preview: str
    policy: DispatchPolicy = field(default_factory=DispatchPolicy)
    status: str = "pending"
    summary: str = ""
    output: str = ""
    error: dict | None = None
    metadata: dict = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: dict) -> Self:
        data = dict(data)
        if isinstance(data.get("policy"), dict):
            data["policy"] = DispatchPolicy.from_dict(data["policy"])
        return super().from_dict(data)
