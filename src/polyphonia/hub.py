"""聚合主机、会话、调度与配置 / Coordinate hosts, sessions, dispatch, and configuration."""

import json
import logging
import platform
import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from threading import RLock
from uuid import uuid4

from .config import load_config, parse_adapter, parse_host, save_config
from .diagnostics import ledger_writable, mcp_clients
from .drivers.antigravity import AntigravityDriver
from .drivers.codex import CodexDriver
from .drivers.generic_cli import GenericCliDriver
from .guardrails import GuardrailViolation, format_guarded_prompt, normalize_path, scope_roots, validate_gpus, validate_scope
from .models import DispatchPolicy, DispatchRecord
from .store import DispatchStore
from .transport import PYTHON_VERSION, LocalTransport, SshTransport

LOG = logging.getLogger(__name__)

# 远端按真实路径复核，避免通过符号链接越过范围 / Recheck real paths remotely to catch symlink escapes.
REALPATHS = """
import json
import os
print(json.dumps([os.path.realpath(path) for path in PAYLOAD]))
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


def count(value, label):
    if type(value) is not int or value < 0:
        raise ValueError(f"{label} must be a non-negative integer")
    return value


def default_transport(host):
    return LocalTransport(host) if host.kind == "local" else SshTransport(host)


class PolyphoniaHub:
    """共享 CLI、MCP 与 REST 行为 / Share behavior across CLI, MCP, and REST."""

    def __init__(self, config_path=None, db_path=None, transport_factory=None, drivers=None):
        self.config = load_config(config_path)
        self.store = DispatchStore(db_path)
        self._config_lock = RLock()
        self._transport_factory = transport_factory or default_transport
        self._drivers = {"codex": CodexDriver(), "antigravity": AntigravityDriver(), **(drivers or {})}

    def _driver(self, adapter):
        if adapter.name in self._drivers:
            return self._drivers[adapter.name]
        if adapter.driver in self._drivers:
            return self._drivers[adapter.driver]
        return GenericCliDriver(adapter)

    def _target(self, host, adapter):
        with self._config_lock:
            host_config = self.config.hosts[host]
            spec = self.config.adapters[adapter]
        if not host_config.enabled:
            raise ValueError("Host is disabled")
        if not spec.enabled:
            raise ValueError("Adapter is disabled")
        return host_config, self._driver(spec), self._transport_factory(host_config)

    def list_hosts(self, probe=False):
        with self._config_lock:
            hosts = list(self.config.hosts.values())
        if not probe:
            return [host.to_dict() for host in hosts]
        if len(hosts) <= 1:
            return [self._probe(host) for host in hosts]
        # 多主机并发探测，避免单个离线节点拖慢控制台刷新 / Probe multiple hosts concurrently so an offline node does not stall refresh.
        with ThreadPoolExecutor(max_workers=min(8, len(hosts))) as pool:
            return list(pool.map(self._probe, hosts))

    def add_host(self, name, **values):
        with self._config_lock:
            if name in self.config.hosts:
                raise ValueError("Host already exists")
            host = parse_host({"name": name, **values}, self.config.defaults)
            updated = replace(self.config, hosts={**self.config.hosts, name: host})
            save_config(updated)
            self.config = updated
        return host.to_dict()

    def delete_host(self, name):
        with self._config_lock:
            hosts = self.config.hosts.copy()
            hosts.pop(name)
            updated = replace(self.config, hosts=hosts)
            save_config(updated)
            self.config = updated
        return {"name": name, "deleted": True}

    def _probe(self, host):
        info = {**host.to_dict(), "reachable": False, "latency_ms": None, "detail": "Host is disabled", "gpus": []}
        if not host.enabled:
            return info
        transport = self._transport_factory(host)
        ok, latency, detail = transport.check_reachable()
        info.update(reachable=ok, latency_ms=latency, detail=detail)
        if ok:
            info["gpus"] = [gpu.to_dict() for gpu in transport.probe_gpus()]
        return info

    def probe_host(self, name):
        with self._config_lock:
            host = self.config.hosts[name]
            specs = list(self.config.adapters.values())
        info = self._probe(host)
        reports = {}
        if info["reachable"]:
            transport = self._transport_factory(host)
            for spec in specs:
                if not spec.enabled:
                    continue
                try:
                    reports[spec.name] = self._driver(spec).probe(transport)
                except (OSError, RuntimeError) as exc:
                    reports[spec.name] = {"available": False, "detail": str(exc)}
        return {**info, "adapters": reports}

    def doctor(self):
        with self._config_lock:
            config = self.config
            names = [host.name for host in config.hosts.values() if host.enabled]

        def inspect(name):
            host = config.hosts[name]
            try:
                info = self.probe_host(name)
            except (OSError, RuntimeError, ValueError) as exc:
                info = {"reachable": False, "latency_ms": None, "detail": str(exc), "adapters": {}, "gpus": []}
            version = None
            if info["reachable"]:
                try:
                    version = self._transport_factory(host).run_python(
                        PYTHON_VERSION, timeout=5)
                except (OSError, RuntimeError, ValueError):
                    version = None
            cards = info["gpus"]
            return {"name": name, "kind": host.kind, "reachable": info["reachable"], "latency_ms": info["latency_ms"],
                    "detail": info["detail"], "python_version": version, "gpu_count": len(cards),
                    "free_gpu_count": sum(card["is_free"] for card in cards), "adapters": info["adapters"]}

        with ThreadPoolExecutor(max_workers=min(8, len(names)) or 1) as pool:
            hosts = list(pool.map(inspect, names))
        supported = sys.version_info >= (3, 11)
        writable = ledger_writable(self.store.path)
        home = config.path.parent if getattr(self, "demo_mode", False) else Path.home()
        return {
            "python": {"version": platform.python_version(), "supported": supported},
            "config": {"path": str(config.path), "exists": config.path.is_file(), "host_count": len(config.hosts),
                       "enabled_adapters": sum(adapter.enabled for adapter in config.adapters.values())},
            "ledger": {"path": str(self.store.path), "writable": writable},
            "hosts": hosts, "mcp_clients": mcp_clients(home),
            "ok": supported and writable and all(host["reachable"] for host in hosts),
        }

    def list_adapters(self):
        with self._config_lock:
            return [spec.to_dict() for spec in self.config.adapters.values()]

    def toggle_adapter(self, name, enabled=None):
        if enabled is not None and type(enabled) is not bool:
            raise ValueError("enabled must be a boolean")
        with self._config_lock:
            spec = self.config.adapters[name]
            spec = replace(spec, enabled=not spec.enabled if enabled is None else enabled)
            updated = replace(self.config, adapters={**self.config.adapters, name: spec})
            save_config(updated)
            self.config = updated
        return spec.to_dict()

    def add_adapter(self, spec_dict):
        with self._config_lock:
            spec = parse_adapter({**spec_dict, "builtin": False}, self.config.path.parent)
            if spec.name in self.config.adapters:
                raise ValueError("Adapter already exists")
            updated = replace(self.config, adapters={**self.config.adapters, spec.name: spec})
            save_config(updated)
            self.config = updated
        return spec.to_dict()

    def list_sessions(self, host=None, adapter=None, limit=25):
        count(limit, "limit")
        with self._config_lock:
            hosts = [self.config.hosts[host]] if host is not None else list(self.config.hosts.values())
            specs = [self.config.adapters[adapter]] if adapter is not None else list(self.config.adapters.values())
        if not limit:
            return []
        strict = host is not None and adapter is not None

        def collect_for_host(host_config):
            if not host_config.enabled:
                return []
            found_rows = []
            transport = self._transport_factory(host_config)
            for spec in specs:
                if not spec.enabled or not spec.supports_sessions:
                    continue
                try:
                    found = self._driver(spec).list_sessions(transport, host_config.name, limit)
                except (OSError, RuntimeError) as exc:
                    if strict:
                        raise
                    LOG.warning("Session discovery failed on %s/%s: %s", host_config.name, spec.name, exc)
                    continue
                found_rows.extend(item.to_dict() for item in found)
            return found_rows

        sessions = []
        if len(hosts) <= 1:
            for host_config in hosts:
                sessions.extend(collect_for_host(host_config))
        else:
            with ThreadPoolExecutor(max_workers=min(8, len(hosts))) as pool:
                for batch in pool.map(collect_for_host, hosts):
                    sessions.extend(batch)
        sessions.sort(key=lambda item: item.get("updated_at") or "", reverse=True)
        parents, children = [], []
        for session in sessions:
            metadata = session.get("metadata") or {}
            if metadata.get("is_subagent") or metadata.get("parent_session_id"):
                children.append(session)
            elif len(parents) < limit:
                parents.append(session)
        selected = {(s["host"], s["adapter"], s["session_id"]) for s in parents}
        children.sort(key=lambda s: (s["host"], s["adapter"], s["metadata"].get("parent_session_id")) not in selected)
        return parents + children[:limit]

    def peek_session(self, host, adapter, session_id, tail=6):
        count(tail, "tail")
        _, driver, transport = self._target(host, adapter)
        return driver.peek(transport, host, session_id, tail)

    def _policy(self, policy):
        if isinstance(policy, DispatchPolicy):
            return policy
        values = {} if policy is None else policy
        if not isinstance(values, dict):
            raise ValueError("policy must be an object")
        defaults = self.config.defaults
        return DispatchPolicy.from_dict({
            "mode": defaults["default_mode"], "gpu_policy": defaults["default_gpu_policy"], **values,
        })

    @staticmethod
    def _prepare_path(host, transport, cwd, policy):
        validate_scope(host, cwd, policy)
        cwd = normalize_path(cwd, host)
        roots = scope_roots(policy)
        if host.kind == "ssh" and (host.allowed_repos or roots):
            values = transport.run_python(REALPATHS, [cwd, *host.allowed_repos, *roots])
            boundary = 1 + len(host.allowed_repos)
            cwd = values[0]
            real_host = replace(host, allowed_repos=values[1:boundary])
            real_policy = replace(policy, repo_scope=values[boundary:])
            validate_scope(real_host, cwd, real_policy)
        return cwd

    def dispatch_task(self, host, adapter, cwd, prompt, policy=None, target_session=None, wait=False, dry_run: bool = False):
        if not all(isinstance(value, str) for value in (host, adapter, cwd)):
            raise ValueError("host, adapter, and cwd must be strings")
        if target_session is not None and (not isinstance(target_session, str) or not target_session):
            raise ValueError("target_session must be a non-empty string")
        if not isinstance(prompt, str) or not prompt.strip() or "\0" in prompt:
            raise ValueError("prompt must be a non-empty string without NUL characters")
        if type(dry_run) is not bool:
            raise ValueError("dry_run must be a boolean")
        if type(wait) is not bool:
            raise ValueError("wait must be a boolean")
        policy = self._policy(policy)
        created = now()
        record = DispatchRecord(uuid4().hex, created, created, host, adapter, target_session, cwd, prompt[:240], policy)
        host_config = None
        free_gpus = None
        if not dry_run:
            self.store.create(record)
        try:
            host_config, driver, transport = self._target(host, adapter)
            cwd = self._prepare_path(host_config, transport, cwd, policy)
            record.cwd = cwd
            if target_session is not None and getattr(driver, "requires_session_cwd", False) is True:
                session = driver.peek(transport, host, target_session, tail=0)
                target_cwd = session["session"].get("cwd")
                if not session["found"] or not target_cwd:
                    raise GuardrailViolation("unknown_session_cwd", "Cannot verify the live session working directory")
                target_cwd = self._prepare_path(host_config, transport, target_cwd, policy)
                if cwd != target_cwd:
                    raise GuardrailViolation("session_cwd_mismatch", "Live session working directory differs from the requested directory")
            if policy.gpu_policy == "require_free":
                cards = transport.probe_gpus()
                free_gpus = sum(card.is_free for card in cards)
                validate_gpus(policy, cards)
            if not dry_run:
                record.metadata["started_at"] = now()
                result = driver.dispatch(transport, host, prompt, cwd, policy, target_session)
                self._apply_result(record, result)
        except GuardrailViolation as exc:
            record.status, record.error = "rejected", exc.to_dict()
        except (KeyError, TypeError, ValueError, OSError, RuntimeError) as exc:
            record.status = "failed"
            record.error = {"code": "dispatch_failed", "detail": str(exc)}
        if dry_run:
            preview = ""
            if host_config is not None:
                try:
                    preview = format_guarded_prompt(prompt, policy, host_config, cwd)[:2048]
                except (KeyError, TypeError, ValueError):
                    # 无法格式化无效策略时保留验证错误 / Preserve the validation error for an unformattable policy.
                    preview = ""
            return {"dry_run": True, "allowed": record.error is None, "host": host, "adapter": adapter,
                    "cwd": cwd, "target_session": target_session, "policy": policy.to_dict(),
                    "free_gpus": free_gpus, "guarded_prompt_preview": preview, "error": record.error}
        record.updated_at = now()
        record = self.store.update(record, expected_status="pending")
        if wait and record.status == "queued":
            return self.await_dispatch(record.dispatch_id, policy.timeout_sec)
        return record.to_dict()

    @staticmethod
    def _apply_result(record, result):
        record.status = result["status"]
        record.output = result.get("output") or result.get("stdout") or record.output
        record.summary = result.get("summary") or record.output.strip()[:240]
        record.error = result.get("error")
        if record.status in ("failed", "aborted") and not record.error:
            record.error = {
                "code": f"dispatch_{record.status}",
                "detail": result.get("stderr") or result.get("output") or f"Dispatch {record.status}",
            }
        record.metadata.update({
            key: value for key, value in result.items()
            if key not in {"status", "output", "stdout", "summary", "error"}
        })

    def await_dispatch(self, dispatch_id, timeout_sec=60):
        count(timeout_sec, "timeout_sec")
        record = self.store.get(dispatch_id)
        if record is None:
            raise KeyError(dispatch_id)
        if record.status != "queued" or not record.target_session:
            return record.to_dict()
        _, driver, transport = self._target(record.host, record.adapter)
        result = driver.await_turn(
            transport, record.target_session, after_ts=record.metadata.get("started_at", record.created_at),
            timeout_sec=timeout_sec,
        )
        if result["status"] in ("queued", "unsupported"):
            return {**self.get_dispatch(dispatch_id), "wait": result}
        self._apply_result(record, result)
        record.updated_at = now()
        return self.store.update(record, expected_status="queued").to_dict()

    def cross_review(self, host, adapter, cwd, diff="", question="", policy=None, target_session=None, wait=False, dry_run: bool = False):
        if not isinstance(diff, str) or not isinstance(question, str) or not (diff.strip() or question.strip()):
            raise ValueError("Supply a diff or a review question")
        policy = replace(self._policy(policy), mode="read_only", gpu_policy="forbid", min_free_gpus=0)
        prompt = (
            "Independently review the proposed change. Prioritize correctness, regressions, security, "
            "and missing tests. For each finding provide severity, file and line, impact, and a concrete fix. "
            "State when you have no findings and identify any verification gaps.\n\n"
            f"Review question:\n{question}\n\nProposed diff:\n{diff}"
        )
        return self.dispatch_task(host, adapter, cwd, prompt, policy, target_session, wait, dry_run=dry_run)

    def list_dispatches(self, limit=50):
        return [record.to_dict() for record in self.store.list_recent(limit)]

    def get_dispatch(self, dispatch_id):
        record = self.store.get(dispatch_id)
        if record is None:
            raise KeyError(dispatch_id)
        return record.to_dict()

    def get_overview(self):
        return {
            "hosts": self.list_hosts(probe=True), "adapters": self.list_adapters(),
            "sessions": self.list_sessions(), "recent_dispatches": self.list_dispatches(),
        }

    def render_mcp_snippet(self, client, command=None):
        # 桌面客户端可能未继承虚拟环境的 PATH / Desktop clients may not inherit the virtual environment's PATH.
        command = command or shutil.which("polyphonia") or "polyphonia"
        if client == "codex":
            quoted = json.dumps(command, ensure_ascii=False).replace("\x7f", "\\u007f")
            return f'[mcp_servers.polyphonia]\ncommand = {quoted}\nargs = ["mcp"]'
        if client in ("antigravity", "claude"):
            return json.dumps({"mcpServers": {"polyphonia": {"command": command, "args": ["mcp"]}}}, indent=2)
        raise ValueError("Supported MCP clients are antigravity, codex, and claude")
