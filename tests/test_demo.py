"""演示控制台的隔离与端到端策略测试 / Isolation and end-to-end policy tests for the demo console."""

import io
import json
import os
import unittest
from contextlib import redirect_stderr
from http.client import HTTPResponse
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from polyphonia.a2a import build_agent_card
from polyphonia.cli import main
from polyphonia.demo import EVAL, VISION, WORK, create_demo_hub
from polyphonia.hub import PolyphoniaHub
from polyphonia.server import create_server
from test_mcp_and_server import MemorySocket


class DemoTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {
            "HOME": str(self.directory),
            "POLYPHONIA_CONFIG": str(self.directory / "private.yaml"),
            "POLYPHONIA_DB": str(self.directory / "private.sqlite"),
        }))
        self.enterContext(patch("subprocess.run", side_effect=AssertionError("Unexpected subprocess")))
        self.enterContext(patch("polyphonia.drivers.antigravity.AntigravityDriver._call",
                                side_effect=AssertionError("Unexpected RPC")))
        # 损坏的哨兵文件可检测意外读取 / Invalid sentinel files reveal accidental reads.
        for name in ("private.yaml", "private.sqlite"):
            (self.directory / name).write_bytes(b"[invalid")
        self.hub = self.enterContext(create_demo_hub())

    def test_overview_and_seed_receipts(self):
        view = self.hub.get_overview()
        self.assertEqual([h["latency_ms"] for h in view["hosts"]], [0, 18])
        self.assertEqual(view["hosts"][0]["gpus"], [])
        cards = view["hosts"][1]["gpus"]
        self.assertEqual([g["is_free"] for g in cards], [False, False, True, False])
        self.assertEqual(len(view["adapters"]), 9)
        self.assertTrue(all(a["enabled"] for a in view["adapters"]))
        self.assertEqual(len(view["sessions"]), 6)
        self.assertEqual(sorted(r["status"] for r in view["recent_dispatches"]), ["completed", "queued", "rejected"])
        self.assertEqual(len(build_agent_card(self.hub)["skills"]), 9)
        self.assertEqual(json.loads(self.hub.render_mcp_snippet("claude"))["mcpServers"]["polyphonia"]["command"], "polyphonia")

    def test_peek_probes_and_dispatch(self):
        turns = self.hub.peek_session("gpu-lab", "codex", "demo-eval-01", tail=2)["turns"]
        self.assertEqual([t["type"] for t in turns], ["user_message", "task_complete"])
        self.assertIn("81/81", turns[-1]["message"])
        self.assertFalse(self.hub.probe_host("gpu-lab")["adapters"]["antigravity"]["available"])
        self.assertTrue(self.hub.probe_host("workstation")["adapters"]["antigravity"]["available"])
        receipt = self.hub.dispatch_task("gpu-lab", "codex", EVAL, "Inspect", target_session="demo-eval-01")
        self.assertEqual(receipt["status"], "queued")
        self.assertEqual(self.hub.await_dispatch(receipt["dispatch_id"])["status"], "completed")
        self.assertEqual(self.hub.dispatch_task("gpu-lab", "pi", VISION, "Inspect")["status"], "completed")

    def test_real_policy_gates(self):
        for cwd, options, code in (
            (EVAL, {"policy": {"gpu_policy": "require_free", "min_free_gpus": 2}}, "insufficient_free_gpus"),
            ("/etc", {}, "allowed_repos"),
            (EVAL, {"policy": {"repo_scope": VISION}}, "repo_scope"),
            (VISION, {"target_session": "demo-eval-01"}, "session_cwd_mismatch"),
        ):
            with self.subTest(code=code):
                record = self.hub.dispatch_task("gpu-lab", "codex", cwd, "Inspect", **options)
                self.assertEqual((record["status"], record["error"]["code"]), ("rejected", code))
                self.assertEqual(self.hub.get_dispatch(record["dispatch_id"]), record)
                if code == "insufficient_free_gpus":
                    self.assertEqual(record["error"]["detail"], "Required 2 free GPU(s), found 1")
        record = self.hub.cross_review("workstation", "codex", WORK, question="Review",
                                       policy={"mode": "write", "gpu_policy": "allow"})
        self.assertEqual((record["status"], record["policy"]["mode"], record["policy"]["gpu_policy"]),
                         ("completed", "read_only", "forbid"))

    def test_mutations_are_isolated_and_cleanup_is_explicit(self):
        self.hub.add_host("extra", kind="ssh", ssh_target="example.invalid")
        self.hub.add_adapter({"name": "extra", "binary": "fixture"})
        self.assertEqual(self.hub.dispatch_task("extra", "extra", "/project", "Inspect")["status"], "completed")
        self.hub.toggle_adapter("extra", False)
        self.hub.delete_host("extra")
        self.hub.delete_adapter("extra")
        with self.assertRaises(ValueError):
            self.hub.add_adapter({"name": "private", "adapter_file": str(self.directory / "private.yaml")})
        with create_demo_hub() as fresh:
            self.assertEqual(len(fresh.list_dispatches()), 3)
        temp = self.hub.config.path.parent
        self.hub.close()
        self.assertFalse(temp.exists())
        self.assertEqual(sorted(p.name for p in self.directory.iterdir()), ["private.sqlite", "private.yaml"])
        self.assertTrue(all(p.read_bytes() == b"[invalid" for p in self.directory.iterdir()))

    def test_server_meta(self):
        normal = PolyphoniaHub(self.directory / "normal.yaml", self.directory / "normal.sqlite")
        for hub, expected in ((normal, False), (self.hub, True)):
            with create_server(hub, port=0) as server:
                request = MemorySocket(f"GET /api/meta HTTP/1.1\r\nHost: 127.0.0.1:{server.server_port}\r\n\r\n".encode())
                server.finish_request(request, ("127.0.0.1", 45000))
                with HTTPResponse(MemorySocket(request.output)) as response:
                    response.begin()
                    self.assertEqual(response.status, 200)
                    self.assertIs(json.loads(response.read())["demo"], expected)

    def test_cli_serves_only_demo_and_cleans_up(self):
        with patch("polyphonia.cli.create_server") as factory, redirect_stderr(io.StringIO()) as stderr:
            server = factory.return_value.__enter__.return_value
            server.base_url = "http://127.0.0.1:7842"
            self.assertEqual(main(["ui", "--demo"]), 0)
            hub, host, port = factory.call_args.args
            self.assertTrue(hub.demo_mode)
            self.assertEqual((host, port), ("127.0.0.1", 7842))
            server.serve_forever.assert_called_once()
            self.assertFalse(hub.config.path.parent.exists())
            self.assertIn("simulated hosts & GPUs, no real SSH calls", stderr.getvalue())
