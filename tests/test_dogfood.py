"""离线验证进程归属、诊断与策略预演 / Offline tests for ownership, diagnostics and policy simulation."""

import ast
import io
import json
import os
import subprocess
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import patch

from polyphonia.cli import main
from polyphonia.demo import create_demo_hub, EVAL, VISION
from polyphonia.diagnostics import mcp_clients
from polyphonia.hub import PolyphoniaHub
from polyphonia.mcp_server import DISPATCH_PROPERTIES, McpStdioServer
from polyphonia.models import GpuInfo, GpuProcess
from polyphonia.server import create_server
from polyphonia.transport import CommandResult, GPU_PROCESSES, LEGACY_GPU_QUERY, LocalTransport, TransportError
import test_mcp_and_server as http_fixtures
from test_store_and_hub import FixtureHost, FixtureDriver


class OwnershipTests(unittest.TestCase):
    def test_compute_app_ownership_on_target(self):
        ast.parse(GPU_PROCESSES, feature_version=(3, 8))
        data = "GPU-B, 20, 1100\nGPU-A, 11, 800\nGPU-A, 12, 180\nGPU-A, 99, N/A\n"
        output = io.StringIO()
        users = {20: 202, 11: 101, 12: 202}
        with (patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, data)) as run,
              patch("os.stat", side_effect=lambda p: SimpleNamespace(st_uid=users[int(p.split("/")[-1])])),
              patch("os.getuid", return_value=101),
              patch("pwd.getpwuid", side_effect=lambda uid: SimpleNamespace(pw_name=str(uid))),
              redirect_stdout(output)):
            exec(GPU_PROCESSES, {})
        self.assertIn("--query-compute-apps=gpu_uuid,pid,used_memory", run.call_args.args[0])
        transport = LocalTransport()
        metrics = CommandResult(0, "0,GPU,1100,24576,50,GPU-B\n1,GPU,980,24576,5,GPU-A", "", 1)
        with patch.object(transport, "run", return_value=metrics), patch.object(
            transport, "run_python", return_value=json.loads(output.getvalue())
        ):
            first, second = transport.probe_gpus()
        self.assertEqual(first.processes, [GpuProcess(20, "202", 1100, False)])
        self.assertEqual(second.processes, [GpuProcess(11, "101", 800, True), GpuProcess(12, "202", 180, False)])
        self.assertEqual(GpuInfo.from_dict(second.to_dict()), second)

    def test_legacy_metrics_and_owner_probe_failure(self):
        transport = LocalTransport()
        row = "0,A,0,24576,0"
        with patch.object(transport, "run", side_effect=[CommandResult(1, "", "", 1), CommandResult(0, row, "", 1)]) as run:
            self.assertTrue(transport.probe_gpus()[0].is_free)
            self.assertEqual(run.call_args.args[0], LEGACY_GPU_QUERY)
        with patch.object(transport, "run", return_value=CommandResult(0, row + ",GPU-A", "", 1)), patch.object(
            transport, "run_python", side_effect=TransportError("missing")
        ):
            gpu = transport.probe_gpus()[0]
        self.assertTrue(gpu.is_free)
        self.assertEqual(gpu.processes, [])


class DogfoodTests(unittest.TestCase):
    request = http_fixtures.ServerTests.request

    def setUp(self):
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"HOME": str(self.directory)}))
        self.hub = self.enterContext(create_demo_hub())
        self.enterContext(patch("subprocess.run", side_effect=AssertionError("Unexpected subprocess")))

    def test_registration_detects_only_target_server(self):
        ag = self.directory / ".gemini/config/mcp_config.json"
        cx = self.directory / ".codex/config.toml"
        ag.parent.mkdir(parents=True)
        cx.parent.mkdir()
        ag.write_text(json.dumps({"mcpServers": {"other": {"env": {"polyphonia": "secret"}}}}))
        cx.write_text('note = """\n[mcp_servers.polyphonia]\n"""\n[mcp_servers.other]\ntoken = "secret"')
        self.assertFalse(any(s["registered"] for s in mcp_clients(self.directory).values()))
        ag.write_text('{"mcpServers":{"polyphonia":{},"other":{"token":"secret"}}}')
        cx.write_text('[mcp_servers."polyphonia"]\ncommand="polyphonia"\n[mcp_servers.other]\ntoken="secret"')
        clients = mcp_clients(self.directory)
        self.assertTrue(all(s["registered"] for s in clients.values()))
        self.assertEqual(set(clients["codex"]), {"registered", "path"})
        self.assertNotIn("secret", json.dumps(clients))
        ag.write_text("invalid")
        cx.unlink()
        self.assertFalse(any(s["registered"] for s in mcp_clients(self.directory).values()))

    def test_doctor_parallel_enabled_hosts_and_writable_ledger(self):
        db = self.directory / "new/ledger.sqlite"
        hub = PolyphoniaHub(self.directory / "config.yaml", db, drivers={"codex": FixtureDriver()})
        hub.add_host("remote", kind="ssh", ssh_target="example.invalid")
        hub.add_host("disabled", enabled=False)
        barrier = Barrier(2)
        def transport(host):
            instance = FixtureHost(host)
            def reachable():
                barrier.wait(timeout=3)
                return host.kind == "local", 8, "fixture"
            instance.check_reachable.side_effect = reachable
            instance.run_python.return_value = "3.9.0"
            return instance
        hub._transport_factory = transport
        report = hub.doctor()
        self.assertFalse(report["ok"])
        self.assertEqual(report["config"]["host_count"], 3)
        self.assertEqual([h["name"] for h in report["hosts"]], ["local", "remote"])
        self.assertEqual(report["hosts"][0]["python_version"], "3.9.0")
        self.assertIsNone(report["hosts"][1]["python_version"])
        self.assertEqual(report["hosts"][0]["free_gpu_count"], 1)
        self.assertTrue(report["ledger"]["writable"])
        self.assertFalse(db.parent.exists())

    def test_demo_doctor_gpu_owners_and_read_only_cli(self):
        self.server = self.enterContext(create_server(self.hub, port=0))
        report = self.request("GET", "/api/doctor")
        self.assertTrue(report["ok"])
        self.assertEqual(report["config"]["enabled_adapters"], 9)
        cards = self.hub.probe_host("gpu-lab")["gpus"]
        self.assertEqual([[p["mine"] for p in gpu["processes"]] for gpu in cards], [[True], [True], [], [False]])
        for args in (["doctor"], ["doctor", "--json"]):
            stream = io.StringIO()
            with patch("polyphonia.cli.PolyphoniaHub", return_value=self.hub), redirect_stdout(stream):
                self.assertEqual(main(args), 0)
            if "--json" in args:
                self.assertEqual(json.loads(stream.getvalue()), report)
            else:
                self.assertIn("1/4 GPUs free", stream.getvalue())

    def test_simulation_shares_gates_without_driver_or_store_writes(self):
        before = self.hub.list_dispatches()
        with (patch.object(self.hub.store, "create", side_effect=AssertionError),
              patch.object(self.hub.store, "update", side_effect=AssertionError),
              patch("polyphonia.demo.DemoDriver.dispatch", side_effect=AssertionError)):
            for cwd, args, code, free in (
                (EVAL, {}, None, None),
                (EVAL, {"policy": {"gpu_policy": "require_free"}}, None, 1),
                (EVAL, {"policy": {"gpu_policy": "require_free", "min_free_gpus": 2}}, "insufficient_free_gpus", 1),
                ("/etc", {}, "allowed_repos", None),
                (EVAL, {"policy": {"repo_scope": VISION}}, "repo_scope", None),
                (VISION, {"target_session": "demo-eval-01"}, "session_cwd_mismatch", None),
                (EVAL, {"target_session": "demo-eval-01"}, None, None),
            ):
                result = self.hub.dispatch_task("gpu-lab", "codex", cwd, "Inspect", dry_run=True, wait=True, **args)
                self.assertEqual(result["allowed"], code is None)
                self.assertEqual(result["free_gpus"], free)
                if code:
                    self.assertEqual(result["error"]["code"], code)
                else:
                    self.assertIn("[POLYPHONIA GUARDRAILS]", result["guarded_prompt_preview"])
            with patch("polyphonia.demo.DemoTransport.run_python", return_value=["/outside", EVAL, VISION]):
                self.assertFalse(self.hub.dispatch_task("gpu-lab", "codex", EVAL, "Inspect", dry_run=True)["allowed"])
        self.assertEqual(before, self.hub.list_dispatches())

    def test_dry_run_cli_http_and_mcp(self):
        self.server = self.enterContext(create_server(self.hub, port=0))
        rpc = McpStdioServer(self.hub)
        target = dict(host="gpu-lab", adapter="codex", cwd=EVAL, dry_run=True)
        self.assertEqual(DISPATCH_PROPERTIES["dry_run"], {"type": "boolean"})
        for tool, route, prompt in (
            ("cross_review", "cross-review", {"question": "Review", "policy": {"mode": "write"}}),
            ("dispatch_task", "dispatch", {"prompt": "Check"}),
        ):
            args = {**target, **prompt}
            http = self.request("POST", "/api/" + route, args)
            response = rpc.handle_request({"jsonrpc": "2.0", "id": 1, "method": "tools/call",
                                           "params": {"name": tool, "arguments": args}})
            self.assertEqual(http, response["result"]["structuredContent"])
            self.assertTrue(http["allowed"])
            self.assertEqual(http["policy"]["mode"], "read_only")
            stream = io.StringIO()
            cli_prompt = ["--question", "Review", "--mode", "write"] if tool == "cross_review" else ["Check"]
            with patch("polyphonia.cli.PolyphoniaHub", return_value=self.hub), redirect_stdout(stream):
                self.assertEqual(main([route, "--dry-run", "--host", "gpu-lab", "--cwd", EVAL, *cli_prompt]), 0)
            self.assertEqual(json.loads(stream.getvalue()), http)
        self.assertEqual(len(self.hub.list_dispatches()), 3)
