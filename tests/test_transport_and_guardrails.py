"""验证传输边界和调度门禁 / Verify transport boundaries and dispatch policy gates."""

import ast
import base64
import json
import os
import shlex
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from polyphonia.guardrails import GuardrailViolation, format_guarded_prompt, validate_dispatch
from polyphonia.models import DispatchPolicy, GpuInfo, HostConfig
from polyphonia.transport import GPU_QUERY, PYTHON_BOOTSTRAP, CommandResult, LocalTransport, SshTransport


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.host = HostConfig(
            "test-remote", kind="ssh", ssh_target="test.example", connect_timeout_sec=6,
            path_prefix="$HOME/.local/bin", proxy_url="http://127.0.0.1:7890",
        )
        self.transport = SshTransport(self.host)

    @patch("polyphonia.transport.subprocess.run")
    def test_ssh_without_input_disables_stdin(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, b"", b"")
        self.transport.run(["tool", "a; b"], cwd="/srv/space dir")
        args, kwargs = run.call_args
        self.assertEqual(args[0][:8], ["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=6", "-n", "--", "test.example"])
        command = args[0][-1]
        self.assertIn("cd '/srv/space dir' &&", command)
        self.assertIn('PATH="$HOME"/.local/bin:"$PATH"', command)
        self.assertIn("https_proxy=http://127.0.0.1:7890", command)
        self.assertEqual(shlex.split(command)[-2:], ["tool", "a; b"])
        self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
        self.assertIsNone(kwargs["input"])

    @patch("polyphonia.transport.subprocess.run")
    def test_ssh_input_is_independent_of_remote_command(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, b"", b"")
        prompt = b"""$(printf unexpected) `printf unexpected` "single'\nnext line"""
        for data in (prompt, b""):
            with self.subTest(data=data):
                self.transport.run(["tool", "-"], stdin_bytes=data)
                (argv,), kwargs = run.call_args
                self.assertNotIn("-n", argv)
                self.assertNotIn(prompt.decode(), argv[-1])
                self.assertEqual(kwargs["input"], data)
                self.assertIsNone(kwargs["stdin"])

    @patch("polyphonia.transport.subprocess.run")
    def test_run_python_uses_fixed_bootstrap_and_base64_json(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, b'{"ok": true}', b"")
        payload = {"prompt": "quoted $(test) `test` \"'\n第二行"}
        script = 'print("script")'
        self.assertEqual(self.transport.run_python(script, payload), {"ok": True})
        (argv,), kwargs = run.call_args
        packet = json.loads(base64.b64decode(kwargs["input"]))
        self.assertEqual(packet, {"script": script, "payload": payload})
        self.assertIn(PYTHON_BOOTSTRAP, shlex.split(argv[-1]))
        self.assertNotIn(payload["prompt"], argv[-1])
        ast.parse(PYTHON_BOOTSTRAP, feature_version=(3, 8))

    def test_local_python_bootstrap_round_trip(self):
        payload = {"prompt": "逐行检查\n`literal` $(literal) \"'"}
        self.assertEqual(
            LocalTransport().run_python("import json\nprint(json.dumps(PAYLOAD))", payload),
            payload,
        )

    @patch("polyphonia.transport.subprocess.run")
    def test_local_stdin_and_credential_isolation(self, run):
        run.return_value = subprocess.CompletedProcess([], 0, b"", b"")
        with patch.dict(os.environ, {"ANTIGRAVITY_CSRF_TOKEN": "fixture-secret"}):
            LocalTransport().run(["tool"], stdin_bytes=b"prompt")
        self.assertIsNone(run.call_args.kwargs["stdin"])
        self.assertNotIn("ANTIGRAVITY_CSRF_TOKEN", run.call_args.kwargs["env"])

    def test_gpu_csv_thresholds_and_unreported_metrics(self):
        output = '0, "GPU, A", 1024, 20480, 10\n1, GPU B, 1025, 20480, 0\n2, GPU C, 0, 20480, 11\n3, unknown, N/A, 0, 0'
        with patch.object(self.transport, "run", return_value=CommandResult(0, output, "", 1)) as run:
            gpus = self.transport.probe_gpus()
        run.assert_called_once_with(GPU_QUERY, timeout=10)
        self.assertEqual([gpu.is_free for gpu in gpus], [True, False, False])
        self.assertEqual(gpus[0].name, "GPU, A")

    def test_missing_nvidia_smi_and_nonzero_exit(self):
        transport = LocalTransport()
        with patch("polyphonia.transport.subprocess.run", side_effect=FileNotFoundError):
            self.assertEqual(transport.probe_gpus(), [])
        with patch.object(transport, "run", return_value=CommandResult(1, "unexpected", "", 1)):
            self.assertEqual(transport.probe_gpus(), [])

    def test_ssh_target_option_injection_rejected(self):
        transport = SshTransport(HostConfig("unsafe", kind="ssh", ssh_target="-oProxyCommand=anything"))
        with patch("polyphonia.transport.subprocess.run") as run:
            with self.assertRaises(ValueError):
                transport.run(["true"])
        run.assert_not_called()


class GuardrailTests(unittest.TestCase):
    def setUp(self):
        self.host = HostConfig("remote", kind="ssh", allowed_repos=["/srv/repo"])

    def test_scope_requires_membership_in_both_and_rejects_traversal(self):
        policy = DispatchPolicy(repo_scope=["/srv/repo/sub"])
        validate_dispatch(self.host, "/srv/repo/sub/inside", policy, [])
        for path, code in (
            ("/srv/repo/sub/../elsewhere", "repo_scope"),
            ("/srv/repo/../../elsewhere", "allowed_repos"),
            ("/srv/repo-other", "allowed_repos"),
        ):
            with self.subTest(path=path), self.assertRaises(GuardrailViolation) as captured:
                validate_dispatch(self.host, path, policy, [])
            self.assertEqual(captured.exception.code, code)

    def test_local_expands_home_and_rejects_symlink_escape(self):
        with TemporaryDirectory() as directory, patch.dict(os.environ, {"HOME": directory}):
            root = Path(directory) / "repo"
            root.mkdir()
            outside = Path(directory) / "outside"
            outside.mkdir()
            (root / "link").symlink_to(outside, target_is_directory=True)
            host = HostConfig("local", allowed_repos=["~/repo"])
            validate_dispatch(host, "~/repo/nested", DispatchPolicy(), [])
            with self.assertRaises(GuardrailViolation):
                validate_dispatch(host, "~/repo/link", DispatchPolicy(), [])

    def test_free_gpu_count_and_minimum_of_one(self):
        free = GpuInfo(0, "GPU", 10, 20480, 5, True)
        busy = GpuInfo(1, "GPU", 12000, 20480, 90, False)
        cwd = "/srv/repo"
        validate_dispatch(self.host, cwd, DispatchPolicy(gpu_policy="require_free", min_free_gpus=1), [free, busy])
        for minimum, cards in ((0, []), (2, [free, busy])):
            with self.subTest(minimum=minimum), self.assertRaises(GuardrailViolation) as captured:
                validate_dispatch(self.host, cwd, DispatchPolicy(gpu_policy="require_free", min_free_gpus=minimum), cards)
            self.assertEqual(captured.exception.code, "insufficient_free_gpus")

    def test_mode_gpu_policy_and_prompt_header(self):
        for policy, code in (
            (DispatchPolicy(mode="other"), "invalid_mode"),
            (DispatchPolicy(gpu_policy="other"), "invalid_gpu_policy"),
        ):
            with self.subTest(code=code), self.assertRaises(GuardrailViolation) as captured:
                validate_dispatch(self.host, "/srv/repo", policy, [])
            self.assertEqual(captured.exception.code, code)
        prompt = format_guarded_prompt("Review this.", DispatchPolicy(repo_scope="/srv/repo/sub"), self.host, "/srv/repo/sub")
        for expected in ("[POLYPHONIA GUARDRAILS]", "READ ONLY", "FORBID GPU/MODEL LAUNCH", "/srv/repo/sub"):
            self.assertIn(expected, prompt)
        self.assertTrue(prompt.endswith("\n\nReview this."))
        self.assertIn("WRITE", format_guarded_prompt("Edit.", DispatchPolicy(mode="write"), self.host, "/srv/repo"))
