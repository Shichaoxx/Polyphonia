"""隔离的交互演示环境 / Isolated interactive demo environment."""

import posixpath
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from .config import save_config
from .drivers.base import AgentDriver
from .guardrails import scope_roots
from .hub import REALPATHS, PolyphoniaHub
from .transport import PYTHON_VERSION
from .models import AgentSession, GpuInfo, GpuProcess, HostConfig

WORK = "~/workspace/polyphonia"
WEB = "~/workspace/web-console"
EVAL = "/srv/projects/eval-suite"
VISION = "/srv/projects/vision-bench"
REVIEW = "Review SSH path-containment and MCP Content-Length parser"
AVAILABILITY = {
    "workstation": {"codex", "antigravity", "claude-code", "kimi-code"},
    "gpu-lab": {"codex", "claude-code", "pi", "hermes"},
}

# 各会话的片段按时间顺序排列 / Each session excerpt is in chronological order.
SESSIONS = (
    ("gpu-lab", "codex", "demo-eval-01", "Eval ablation suite (tau2 retail)", EVAL, "idle", (
        ("task_started", "Freeze the evaluation package."),
        ("user_message", "Verify the sweep matrix before reserving GPUs."),
        ("task_complete", "12-run ablation package frozen; 81/81 tests passing; awaiting >=2 idle GPUs before launch."))),
    ("gpu-lab", "codex", "demo-vision-02", "3D tracking & bundle adjustment batch", VISION, "running", (
        ("task_started", "Compare tracking sequences against the baseline."),
        ("agent_message", "65/80 sequences completed on GPU 0/1; median ATE RMSE reduced 1.03 m -> 0.16 m."))),
    ("workstation", "antigravity", "demo-ui-03", "Design humanist control deck UI", WORK, "running", (
        ("task_started", "Review the console at desktop and phone widths."),
        ("agent_summary", "Polishing light/dark editorial palette, responsive mobile header, and read-only session peek."))),
    ("workstation", "codex", "demo-backend-04", "Harden SSH transport & MCP stdio framing", WORK, "idle", (
        ("task_started", "Check transport invariants."),
        ("user_message", "Exercise both stdio framing modes with quoted input."),
        ("task_complete", "53/53 offline tests green; base64 stdin transport verified against shell metacharacters."))),
    ("gpu-lab", "codex", "demo-readout-05", "Paired candidate edit benchmarks", EVAL, "idle", (
        ("task_started", "Compare paired edits on the held-out cases."),
        ("task_complete", "Paired scores and per-case differences are ready for review."))),
    ("workstation", "antigravity", "demo-release-06", "Prepare open-source release checklist", WEB, "idle", (
        ("agent_summary", "Verified package contents, public examples, and the offline installation checklist."),)),
)


class DemoTransport:
    """仅返回模拟探测结果 / Return simulated probe results only."""

    def __init__(self, host):
        self.host = host

    def check_reachable(self):
        return True, 18 if self.host.kind == "ssh" else 0, "Simulated connection"

    def probe_gpus(self):
        if self.host.name != "gpu-lab":
            return []
        readings = [(16820, 96), (12390, 84), (96, 0), (19140, 99)]
        processes = [[GpuProcess(4102, "demo", 16820, True)], [GpuProcess(4103, "demo", 12390, True)],
                     [], [GpuProcess(5710, "labmate", 19140, False)]]
        return [GpuInfo(i, "NVIDIA GeForce RTX 3090", used, 24576, util, used <= 1024 and util <= 10, processes[i])
                for i, (used, util) in enumerate(readings)]

    def run_python(self, script, payload=None, timeout=20):
        if script == PYTHON_VERSION:
            return "3.11.0"
        if script != REALPATHS:
            raise ValueError("Demo transport only supports virtual path resolution")
        return [posixpath.normpath(path) for path in payload]


class DemoDriver(AgentDriver):
    """模拟代理回执和会话观察 / Simulate agent receipts and session observation."""

    def __init__(self, adapter, catalog):
        self.adapter = adapter
        self.catalog = catalog
        self.requires_session_cwd = adapter == "codex"

    def probe(self, transport):
        available = self.adapter in AVAILABILITY.get(transport.host.name, ())
        return {"available": available, "detail": "Installed in simulation" if available else "Absent in simulation"}

    def list_sessions(self, transport, host_name, limit=25):
        return [session for session, _ in self.catalog.values()
                if session.host == host_name and session.adapter == self.adapter][:limit]

    def peek(self, transport, host_name, session_id, tail=6):
        entry = self.catalog.get((host_name, self.adapter, session_id))
        if not entry:
            return {"found": False, "session": {}, "turns": []}
        session, turns = entry
        return {"found": True, "session": session.to_dict(), "turns": turns[-tail:] if tail else []}

    def dispatch(self, transport, host_name, prompt, cwd, policy, target_session=None):
        if target_session:
            return {"status": "queued", "thread_id": target_session, "output": "Simulated task queued for the next turn."}
        output = f"Simulated {policy.mode} task completed on {host_name}."
        if REVIEW in prompt:
            output = "Review complete. Resolved paths stay within the repository. Framing counts UTF-8 bytes and rejects truncated bodies."
        return {"status": "completed", "output": output}

    def await_turn(self, transport, session_id, after_ts=None, timeout_sec=120, poll_interval=2.0):
        return {"status": "completed", "output": "Simulated queued turn completed.", "thread_id": session_id}


class DemoHub(PolyphoniaHub):
    demo_mode = True

    def __init__(self, directory):
        self._directory = directory
        root = Path(directory.name)
        super().__init__(root / "config.yaml", root / "ledger.sqlite", transport_factory=DemoTransport)
        self.catalog = {}
        start = datetime.now(timezone.utc)
        for i, (host, adapter, key, title, cwd, status, excerpt) in enumerate(SESSIONS):
            updated = start - timedelta(minutes=i + 1)
            session = AgentSession(key, host, adapter, title, cwd, status, updated.isoformat())
            turns = [{"type": kind, "message": message, "timestamp": (
                updated - timedelta(seconds=len(excerpt) - j - 1)).isoformat()}
                for j, (kind, message) in enumerate(excerpt)]
            self.catalog[host, adapter, key] = session, turns

    def _driver(self, adapter):
        return DemoDriver(adapter.name, self.catalog)

    @staticmethod
    def _prepare_path(host, transport, cwd, policy):
        # 在虚拟主目录展开波浪号，再执行真实范围检查 / Expand tildes in a virtual home before the real scope checks.
        if host.kind == "local":
            def virtual(path):
                if isinstance(path, str) and (path == "~" or path.startswith("~/")):
                    return "/demo-home" + path[1:]
                return path
            host = replace(host, kind="ssh", allowed_repos=[virtual(p) for p in host.allowed_repos])
            policy = replace(policy, repo_scope=[virtual(p) for p in scope_roots(policy)])
            cwd = virtual(cwd)
        return PolyphoniaHub._prepare_path(host, transport, cwd, policy)

    def add_adapter(self, spec_dict):
        if spec_dict.get("adapter_file"):
            raise ValueError("Provide the demo adapter fields inline")
        return super().add_adapter(spec_dict)

    def delete_adapter(self, name):
        with self._config_lock:
            adapters = self.config.adapters.copy()
            adapters.pop(name)
            updated = replace(self.config, adapters=adapters)
            save_config(updated)
            self.config = updated
        return {"name": name, "deleted": True}

    def render_mcp_snippet(self, client, command=None):
        return super().render_mcp_snippet(client, command or "polyphonia")

    def close(self):
        self._directory.cleanup()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()


def create_demo_hub() -> DemoHub:
    """每次打开均使用独立的临时配置和账本 / Give each launch its own temporary configuration and ledger."""
    directory = TemporaryDirectory(prefix="polyphonia-demo-")
    try:
        hub = DemoHub(directory)
        hosts = [
            HostConfig("workstation", label="Local Workstation", allowed_repos=[WORK, WEB]),
            HostConfig("gpu-lab", kind="ssh", ssh_target="gpu-lab", label="Lab GPU Node (4×3090)", allowed_repos=[VISION, EVAL]),
        ]
        hub.config.hosts = {host.name: host for host in hosts}
        save_config(hub.config)
        review = hub.cross_review("workstation", "codex", WORK, question=REVIEW)
        record = hub.store.get(review["dispatch_id"])
        record.prompt_preview = REVIEW
        record.metadata["operation"] = "cross_review"
        hub.store.update(record)
        hub.dispatch_task("gpu-lab", "codex", EVAL, "Launch 2-GPU ablation sweep",
                          policy={"gpu_policy": "require_free", "min_free_gpus": 2})
        hub.dispatch_task("gpu-lab", "codex", EVAL, "Verify dry-run checksums and summarize test coverage",
                          target_session="demo-eval-01")
        return hub
    except BaseException:
        directory.cleanup()
        raise
