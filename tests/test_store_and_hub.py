"""验证账本持久化与 Hub 策略 / Verify ledger persistence and hub policy."""

import json
import os
import tomllib
import unittest
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch

from polyphonia.drivers.codex import CodexDriver
from polyphonia.hub import PolyphoniaHub
from polyphonia.models import AgentSession, DispatchPolicy, DispatchRecord, GpuInfo
from polyphonia.store import DispatchStore

STAMP = "2026-01-01T00:00:00+00:00"


class FixtureDriver:
    """模拟支持会话的编码代理 / Simulate a session-capable coding agent."""

    def __init__(self):
        self.dispatch = Mock(return_value={"status": "completed", "stdout": "Reviewed", "returncode": 0})
        self.await_turn = Mock(return_value={"status": "completed", "output": "Finished"})
        self.probe = Mock(return_value={"available": True})

    def list_sessions(self, transport, host_name, limit=25):
        return [AgentSession("fixture-thread", host_name, "codex", title="Fixture session", updated_at=STAMP)]

    def peek(self, transport, host_name, session_id, tail=6):
        return {"session": {"session_id": session_id}, "turns": [{"type": "agent_message", "message": "Ready"}][:tail]}


class FixtureHost:
    """离线主机替身 / Offline host double."""

    def __init__(self, host):
        self.host = host
        self.kind = host.kind
        self.check_reachable = Mock(return_value=(True, 3, "fixture"))
        self.probe_gpus = Mock(return_value=[GpuInfo(0, "Fixture GPU", 0, 20480, 0, True)])
        self.run = Mock()
        self.run_python = Mock()


class StoreTests(unittest.TestCase):
    def setUp(self):
        directory = Path(self.enterContext(TemporaryDirectory()))
        self.path = directory / "ledger" / "dispatch.sqlite"
        self.store = DispatchStore(self.path)
        self.record = DispatchRecord("d1", STAMP, STAMP, "local", "codex", None,
                                     "/repo", "Review", DispatchPolicy(repo_scope=["/repo"]))

    def test_persistent_json_fields_round_trip_and_order(self):
        self.assertEqual(self.store.list_recent(), [])
        self.store.create(self.record)
        self.assertEqual(self.path.stat().st_mode & 0o777, 0o600)
        later = replace(self.record, dispatch_id="d2", created_at="2026-01-02T00:00:00+00:00")
        self.store.create(later)
        changed = replace(self.record, status="rejected", metadata={"nested": {"ok": False}},
                          error={"code": "scope", "detail": "Outside scope"})
        self.store.update(changed)
        other = DispatchStore(self.path)
        self.assertEqual(other.get("d1"), changed)
        self.assertIsNone(other.get("missing"))
        self.assertEqual(other.list_recent(1), [later])

    def test_threaded_creation_and_status_compare_and_swap(self):
        def create(index):
            return self.store.create(replace(self.record, dispatch_id=f"id-{index}"))
        with ThreadPoolExecutor(max_workers=4) as workers:
            list(workers.map(create, range(12)))
        self.assertEqual(len(self.store.list_recent()), 12)
        current = self.store.get("id-0")
        completed = self.store.update(replace(current, status="completed"), expected_status="pending")
        attempted = self.store.update(replace(current, status="failed"), expected_status="pending")
        self.assertEqual(completed, attempted)

    def test_environment_ledger_path(self):
        with patch.dict(os.environ, {"POLYPHONIA_DB": str(self.path)}):
            self.assertEqual(DispatchStore().path, self.path)


class HubTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.driver = FixtureDriver()
        self.factory = Mock(side_effect=FixtureHost)
        self.hub = PolyphoniaHub(
            self.directory / "config.yaml", self.directory / "ledger.sqlite",
            transport_factory=self.factory, drivers={"codex": self.driver},
        )

    def test_session_limit_preserves_parent_conversations(self):
        parent = AgentSession("parent", "local", "codex", updated_at=STAMP)
        child = replace(parent, session_id="child", updated_at="2026-02-01",
                        metadata={"is_subagent": True, "parent_session_id": "parent"})
        orphan = replace(child, session_id="orphan", updated_at="2026-03-01",
                         metadata={"is_subagent": True, "parent_session_id": "missing"})
        with patch.object(self.driver, "list_sessions", return_value=[parent, child, orphan]):
            sessions = self.hub.list_sessions(host="local", adapter="codex", limit=1)
        self.assertEqual([s["session_id"] for s in sessions], ["parent", "child"])

    def test_scope_violation_is_persisted_without_driver_or_gpu_probe(self):
        transport = FixtureHost(self.hub.config.hosts["local"])
        self.factory.side_effect = None
        self.factory.return_value = transport
        receipt = self.hub.dispatch_task(
            "local", "codex", str(self.directory), "inspect",
            {"repo_scope": str(self.directory / "repo"), "gpu_policy": "require_free"},
        )
        self.assertEqual(receipt["status"], "rejected")
        self.assertEqual(receipt["error"]["code"], "repo_scope")
        self.assertEqual(self.hub.get_dispatch(receipt["dispatch_id"]), receipt)
        transport.probe_gpus.assert_not_called()
        self.driver.dispatch.assert_not_called()

    def test_probe_gpus_before_dispatch_and_fail_closed(self):
        transport = FixtureHost(self.hub.config.hosts["local"])
        self.factory.side_effect = None
        self.factory.return_value = transport
        transport.probe_gpus.return_value = []
        args = ("local", "codex", str(self.directory), "inspect")
        policy = {"gpu_policy": "require_free", "min_free_gpus": 1}
        rejected = self.hub.dispatch_task(*args, policy=policy)
        self.assertEqual(rejected["error"]["code"], "insufficient_free_gpus")
        self.driver.dispatch.assert_not_called()
        transport.probe_gpus.return_value = [GpuInfo(0, "GPU", 0, 1024, 0, True)]
        self.assertEqual(self.hub.dispatch_task(*args, policy=policy)["status"], "completed")
        self.assertEqual(transport.probe_gpus.call_count, 2)

    def test_remote_scope_rechecks_symlink_destination(self):
        host = self.hub.add_host("staging", kind="ssh", ssh_target="example.invalid", allowed_repos=["/srv/repo"])
        transport = FixtureHost(self.hub.config.hosts[host["name"]])
        transport.run_python.return_value = ["/srv/outside", "/srv/repo"]
        self.factory.side_effect = None
        self.factory.return_value = transport
        receipt = self.hub.dispatch_task("staging", "codex", "/srv/repo/link", "Review")
        self.assertEqual(receipt["error"]["code"], "allowed_repos")
        self.driver.dispatch.assert_not_called()

    def test_live_codex_cannot_dispatch_to_a_different_working_directory(self):
        driver = CodexDriver()
        self.hub._drivers["codex"] = driver
        with patch.object(driver, "peek", return_value={"found": True, "session": {"cwd": "/other"}}):
            with patch.object(driver, "dispatch") as dispatch:
                result = self.hub.dispatch_task("local", "codex", str(self.directory), "Review", target_session="fixture")
        self.assertEqual(result["error"]["code"], "session_cwd_mismatch")
        dispatch.assert_not_called()

    def test_cross_review_forces_read_only_and_gpu_forbid(self):
        result = self.hub.cross_review(
            "local", "codex", str(self.directory), diff="+ content", question="Is the API compatible?",
            policy={"mode": "write", "gpu_policy": "allow", "min_free_gpus": 3, "timeout_sec": 22},
        )
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["policy"], DispatchPolicy(timeout_sec=22).to_dict())
        _, _, prompt, _, policy, _ = self.driver.dispatch.call_args.args
        self.assertIn("Independently review", prompt)
        self.assertIn("+ content", prompt)
        self.assertIn("Is the API compatible?", prompt)
        self.assertEqual(policy.gpu_policy, "forbid")

    def test_wait_updates_queued_record_and_is_idempotent(self):
        self.driver.dispatch.return_value = {"status": "queued", "thread_id": "fixture"}
        self.driver.await_turn.side_effect = [
            {"status": "queued", "timed_out": True},
            {"status": "completed", "output": "Finished"},
        ]
        record = self.hub.dispatch_task("local", "codex", str(self.directory), "Review", target_session="fixture")
        key = record["dispatch_id"]
        self.assertTrue(self.hub.await_dispatch(key, 1)["wait"]["timed_out"])
        completed = self.hub.await_dispatch(key, 1)
        self.assertEqual(completed["output"], "Finished")
        self.assertEqual(self.hub.await_dispatch(key, 1), completed)
        self.assertEqual(self.driver.await_turn.call_count, 2)

    def test_client_snippets(self):
        installed = '/test/环境 "🎼"/bin/polyphonia'
        for resolved, override, expected in (
            (installed, None, installed),
            (None, None, "polyphonia"),
            (installed, "polyphonia", "polyphonia"),
        ):
            for client in ("codex", "antigravity", "claude"):
                with self.subTest(client=client, resolved=resolved, override=override):
                    with patch("polyphonia.hub.shutil.which", return_value=resolved) as which:
                        snippet = self.hub.render_mcp_snippet(client, command=override)
                    if override:
                        which.assert_not_called()
                    else:
                        which.assert_called_once_with("polyphonia")
                    servers = tomllib.loads(snippet)["mcp_servers"] if client == "codex" else json.loads(snippet)["mcpServers"]
                    self.assertEqual(servers["polyphonia"], {"command": expected, "args": ["mcp"]})
