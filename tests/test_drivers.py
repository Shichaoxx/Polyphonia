"""用本地样本与替身验证代理驱动 / Verify agent drivers with local fixtures and mocks."""

import ast
import io
import json
import os
import sqlite3
import subprocess
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import Mock, patch
from urllib.error import URLError

from polyphonia.config import builtin_adapters
from polyphonia.drivers.antigravity import AntigravityDriver, ConversationError
from polyphonia.drivers.codex import CodexDriver
from polyphonia.drivers.generic_cli import GenericCliDriver
from polyphonia.models import DispatchPolicy, HostConfig
from polyphonia.transport import CommandResult


class FixtureTransport:
    """在临时本机目录中执行检查代码 / Run inspection code against a temporary local directory."""

    kind = "local"

    def __init__(self):
        self.run = Mock(return_value=CommandResult(0, "fixture output", "", 1))

    def run_python(self, script, payload, timeout=20):
        ast.parse(script, feature_version=(3, 8))
        stream = io.StringIO()
        with redirect_stdout(stream):
            exec(compile(script, "<fixture>", "exec"), {"PAYLOAD": payload})
        return json.loads(stream.getvalue())


class CodexTests(unittest.TestCase):
    def setUp(self):
        home = Path(self.enterContext(TemporaryDirectory()))
        self.enterContext(patch.dict(os.environ, {"HOME": str(home)}))
        self.codex = home / ".codex"
        sessions = self.codex / "sessions" / "2026"
        sessions.mkdir(parents=True)
        self.rollout = sessions / "rollout-fixture-thread-1.jsonl"
        self.rollout.write_text("", encoding="utf-8")
        (self.codex / "session_index.jsonl").write_text(
            '{"id":"thread-1","thread_name":"Friendly thread"}\n{incomplete\n', encoding="utf-8",
        )
        locks = self.codex / "thread-writer-locks"
        locks.mkdir()
        (locks / "thread-1.lock").touch()
        self.database = self.codex / "state_5.sqlite"
        db = sqlite3.connect(self.database)
        with db:
            db.execute("CREATE TABLE threads (thread_id TEXT, cwd TEXT, title TEXT, updated_at_ms INTEGER, archived INTEGER)")
            db.executemany("INSERT INTO threads VALUES (?, ?, ?, ?, ?)", [
                ("thread-1", "/srv/repo", "Database title", 1700000000000, 0),
                ("archived", "/srv/repo", "Archived", 1600000000000, 1),
                ("idle", "/srv/repo", "Idle", 1500000000000, 0),
            ])
        db.close()
        self.transport = FixtureTransport()
        self.driver = CodexDriver()

    def append_events(self, *events):
        with self.rollout.open("a", encoding="utf-8") as stream:
            for timestamp, kind, message in events:
                stream.write(json.dumps({
                    "timestamp": timestamp,
                    "type": "event_msg",
                    "payload": {"type": kind, "message": message, "turn_id": "turn-1"},
                }) + "\n")

    def append_response(self, timestamp, role, *parts):
        content = [{"type": kind, "text": text} for kind, text in parts]
        with self.rollout.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps({
                "timestamp": timestamp, "type": "response_item",
                "payload": {"type": "message", "role": role, "content": content},
            }) + "\n")

    def test_session_discovery_uses_read_only_dynamic_schema(self):
        with (self.codex / "session_index.jsonl").open("a") as index:
            index.write('{"id":"archived","thread_name":"Stale index entry"}\n')
        before = self.database.read_bytes()
        with patch("sqlite3.connect", wraps=sqlite3.connect) as connect:
            sessions = self.driver.list_sessions(self.transport, "node")
        self.assertEqual([s.session_id for s in sessions], ["thread-1", "idle"])
        (uri,), kwargs = connect.call_args
        self.assertTrue(uri.endswith("?mode=ro"))
        self.assertTrue(kwargs["uri"])
        self.assertEqual(sessions[0].title, "Friendly thread")
        self.assertEqual(sessions[0].rollout_path, str(self.rollout.resolve()))
        self.assertEqual([item.status for item in sessions], ["running", "idle"])
        self.assertEqual(self.database.read_bytes(), before)

    def test_guardian_reviews_excluded_even_with_index_entries(self):
        sources = {
            "review": '{"subagent":{"other":"guardian"}}',
            "legacy-review": "internal-guardian",
            "child-review": '{"subagent":{"other":"guardian","parent_thread_id":"thread-1"}}',
            "real-child": '{"subagent":{"thread_spawn":{"parent_thread_id":"guardian-parent"}}}',
        }
        with sqlite3.connect(self.database) as db:
            db.execute("ALTER TABLE threads ADD COLUMN source TEXT")
            db.executemany("INSERT INTO threads (thread_id, source) VALUES (?, ?)", sources.items())
        with (self.codex / "session_index.jsonl").open("a") as index:
            for key in sources:
                index.write(json.dumps({"id": key}) + "\n")
        sessions = self.driver.list_sessions(self.transport, "node")
        self.assertEqual({s.session_id for s in sessions}, {"thread-1", "idle", "real-child"})
        self.assertTrue(self.driver.peek(self.transport, "node", "review")["found"])

    def test_codex_app_visibility_and_priority_over_exec_flood(self):
        with sqlite3.connect(self.database) as db:
            db.execute("ALTER TABLE threads ADD COLUMN source TEXT")
            db.execute("UPDATE threads SET source = 'vscode' WHERE thread_id = 'idle'")
            db.executemany("INSERT INTO threads (thread_id, updated_at_ms, source) VALUES (?, ?, 'exec')",
                           [("exec-" + str(i), 1800000000000 + i) for i in range(20)])
        app, cli = self.driver.list_sessions(self.transport, "node", limit=2)
        self.assertEqual([app.session_id, cli.session_id], ["idle", "exec-19"])
        self.assertEqual(app.metadata, {"in_codex_app": True, "codex_source": "app"})
        self.assertEqual(cli.metadata, {"in_codex_app": False, "codex_source": "cli"})

    def test_recent_subagents_do_not_displace_parents(self):
        db = sqlite3.connect(self.database)
        with db:
            for column in ("source", "agent_nickname", "agent_role"):
                db.execute("ALTER TABLE threads ADD COLUMN " + column + " TEXT")
            db.execute("UPDATE threads SET source = 'malformed parent_thread_id'")
            source = json.dumps({"subagent": {"thread_spawn": {"parent_thread_id": "thread-1"}}})
            db.executemany(
                "INSERT INTO threads (thread_id, title, updated_at_ms, source, agent_nickname, agent_role) "
                "VALUES (?, '  ', ?, ?, ' Hilbert ', 'reviewer')",
                [("child-" + str(i), 1800000000000 + i, source) for i in range(20)],
            )
            db.execute("INSERT INTO threads (thread_id, updated_at_ms, source) VALUES (?, ?, ?)",
                       ("orphan", 1900000000000, '{"nested":[{"parent_thread_id":"missing"}]}'))
        db.close()
        sessions = self.driver.list_sessions(self.transport, "node", limit=2)
        self.assertEqual([s.session_id for s in sessions], ["thread-1", "idle", "child-19", "child-18"])
        self.assertEqual(sessions[2].title, "Hilbert")
        self.assertEqual(sessions[2].metadata, {
            "in_codex_app": False, "codex_source": "subagent",
            "is_subagent": True, "parent_session_id": "thread-1", "agent_nickname": "Hilbert", "agent_role": "reviewer",
        })
        with (self.codex / "session_index.jsonl").open("a") as index:
            index.write('{"id":"child-0"}\n{"id":"index-only"}\n')
        sessions = self.driver.list_sessions(self.transport, "node", limit=3)
        self.assertIn("index-only", [s.session_id for s in sessions])
        self.assertNotIn("child-0", [s.session_id for s in sessions])
        orphan = self.driver.peek(self.transport, "node", "orphan")["session"]
        self.assertEqual(orphan["metadata"]["parent_session_id"], "missing")

    def test_peek_skips_lifecycle_and_blank_turns_before_tail_limit(self):
        self.append_events((1, "user_message", "Question"), (2, "agent_message", "Answer"),
                           (3, "task_complete", "Answer"), (4, "task_started", ""),
                           (5, "agent_message", "  "), (6, "turn_aborted", "interrupted"))
        turns = self.driver.peek(self.transport, "node", "thread-1", tail=2)["turns"]
        self.assertEqual([turn["message"] for turn in turns], ["Question", "Answer"])

    def test_peek_reads_response_messages_and_skips_injected_content(self):
        for role in ("system", "developer"):
            self.append_response(1, role, ("input_text", "Instructions"))
        for prefix in ("<environment_context>", "<permissions instructions>", "<collaboration_mode>",
                       "<user_instructions>", "<AGENTS.md>", "<turn_aborted>"):
            self.append_response(2, "user", ("input_text", "  " + prefix + "\nInjected content"))
        self.append_response(3, "user", ("input_text", "Explain <environment_context>"))
        self.append_response(4, "assistant", ("output_text", "First"), ("output_text", " "),
                             ("input_text", "Ignore"), ("text", "Second"))
        self.append_response(5, "assistant", ("output_text", "\n"))
        turns = self.driver.peek(self.transport, "node", "thread-1", tail=20)["turns"]
        self.assertEqual([(t["type"], t["message"], t["timestamp"]) for t in turns], [
            ("user_message", "Explain <environment_context>", 3), ("agent_message", "First\nSecond", 4),
        ])

    def test_peek_deduplicates_mixed_formats_before_tail_limit(self):
        self.append_response(1, "user", ("input_text", "Hello"))
        self.append_events((2, "user_message", "Hello"), (3, "agent_message", "Hello"),
                           (4, "task_complete", "Hello"))
        self.append_response(5, "assistant", ("output_text", "Hello"))
        self.append_events((6, "user_message", "Hello"))
        turns = self.driver.peek(self.transport, "node", "thread-1", tail=3)["turns"]
        self.assertEqual([(t["type"], t["message"]) for t in turns], [
            ("user_message", "Hello"), ("agent_message", "Hello"), ("user_message", "Hello"),
        ])

    def test_probe_uses_boolean_auth_existence_only(self):
        (self.codex / "auth.json").touch()
        with patch.object(Path, "open", side_effect=AssertionError("Probe cannot read any file")):
            probe = self.driver.probe(self.transport)
        self.assertTrue(probe["authenticated"])
        self.assertTrue(probe["available"])
        self.assertEqual(self.transport.run.call_args_list[1].args[0], ["codex", "--version"])

    def test_locked_finished_turn_uses_rollout_grace_period(self):
        for terminal in ("task_complete", "turn_aborted"):
            self.append_events((1, "task_started", ""), (2, terminal, ""), (3, "agent_message", "summary"))
            os.utime(self.rollout, (1000, 1000))
            for age, expected in ((9, "running"), (10, "idle"), (300, "idle")):
                with self.subTest(terminal=terminal, age=age), patch("time.time", return_value=1000 + age):
                    sessions = self.driver.list_sessions(self.transport, "node")
                    self.assertEqual(next(s.status for s in sessions if s.session_id == "thread-1"), expected)

    def test_latest_start_keeps_old_rollout_running(self):
        self.append_events((1, "task_complete", ""), (2, "task_started", ""))
        os.utime(self.rollout, (1000, 1000))
        lock = self.codex / "thread-writer-locks" / "thread-1.lock"
        for locked in (True, False):
            if not locked:
                lock.unlink()
            with self.subTest(locked=locked), patch("time.time", return_value=1300):
                sessions = self.driver.list_sessions(self.transport, "node")
                self.assertEqual(next(s.status for s in sessions if s.session_id == "thread-1"), "running")

    def test_peek_filters_and_truncates_structured_events(self):
        self.append_events(
            ("2026-01-01T00:00:01Z", "task_started", ""),
            ("2026-01-01T00:00:02Z", "user_message", "Question"),
            ("2026-01-01T00:00:03Z", "irrelevant", "Ignore"),
            ("2026-01-01T00:00:04Z", "agent_message", "a" * 4100),
        )
        with self.rollout.open("a", encoding="utf-8") as stream:
            stream.write("{partial")
        response = self.driver.peek(self.transport, "node", "thread-1", tail=2)
        self.assertTrue(response["found"])
        self.assertEqual(response["session"]["cwd"], "/srv/repo")
        self.assertEqual([item["type"] for item in response["turns"]], ["user_message", "agent_message"])
        self.assertEqual(len(response["turns"][1]["message"]), 4000)

    def test_peek_recovers_rollout_by_id_without_database(self):
        self.database.unlink()
        self.rollout.write_text(json.dumps({"type": "session_meta", "payload": {"cwd": "/srv/checkout"}}) + "\n")
        result = self.driver.peek(self.transport, "node", "thread-1", tail=0)
        self.assertEqual(result["session"]["cwd"], "/srv/checkout")
        self.assertEqual(result["turns"], [])
        self.assertFalse(self.driver.peek(self.transport, "node", "unknown")["found"])

    def test_peek_spans_rollout_read_blocks_and_preserves_order(self):
        self.append_events(
            ("2026-01-01T00:00:01Z", "user_message", "First"),
            ("2026-01-01T00:00:02Z", "irrelevant", "a" * 140000),
            ("2026-01-01T00:00:03Z", "agent_message", "Last"),
        )
        result = self.driver.peek(self.transport, "node", "thread-1", tail=2)
        self.assertEqual([event["message"] for event in result["turns"]], ["First", "Last"])

    def test_await_records_completed_or_aborted_after_cutoff(self):
        self.append_events(
            ("2026-01-01T00:00:01Z", "task_complete", "old"),
            ("2026-01-01T00:00:03Z", "task_complete", "new"),
            ("2026-01-01T00:00:05Z", "turn_aborted", "cancelled"),
        )
        for cutoff, status, output in (
            ("2026-01-01T00:00:02Z", "completed", "new"),
            ("2026-01-01T00:00:04Z", "aborted", "cancelled"),
        ):
            with self.subTest(status=status):
                result = self.driver.await_turn(self.transport, "thread-1", cutoff, timeout_sec=1)
                self.assertEqual((result["status"], result["output"]), (status, output))
        self.assertTrue(self.driver.await_turn(self.transport, "thread-1", timeout_sec=0)["timed_out"])

    def test_persistent_dispatch_sends_prompt_via_stdin_and_selects_sandbox(self):
        for mode, sandbox in (("read_only", "read-only"), ("write", "workspace-write")):
            with self.subTest(mode=mode):
                prompt = "$(literal) `literal`\n'quoted'"
                result = self.driver.dispatch(self.transport, "node", prompt, "/srv/repo", DispatchPolicy(mode=mode))
                (argv,), kwargs = self.transport.run.call_args
                self.assertEqual(argv, ["codex", "--no-daemon", "exec", "-s", sandbox, "-C", "/srv/repo", "-"])
                self.assertTrue(kwargs["stdin_bytes"].decode().endswith(prompt))
                self.assertEqual(result["status"], "completed")

    def test_live_queue_uses_argument_array_in_python_wrapper(self):
        prompt = "$(literal) `literal`\n'\""
        with patch("subprocess.run", return_value=subprocess.CompletedProcess([], 0, "queued", "")) as run:
            result = self.driver.dispatch(
                self.transport, "node", prompt, "/srv/repo", DispatchPolicy(), "thread-1",
            )
        (argv,), kwargs = run.call_args
        self.assertEqual(argv[:-1], ["codex", "queue", "--thread", "thread-1", "--resume", "--message"])
        self.assertIn("READ ONLY", argv[-1])
        self.assertTrue(argv[-1].endswith(prompt))
        self.assertEqual(kwargs["stdin"], subprocess.DEVNULL)
        self.assertEqual((result["status"], result["thread_id"]), ("queued", "thread-1"))


class AntigravityTests(unittest.TestCase):
    def setUp(self):
        self.token = "fixture-csrf-value"
        self.enterContext(patch.dict(os.environ, {
            "ANTIGRAVITY_LS_ADDRESS": "localhost:8765",
            "ANTIGRAVITY_CSRF_TOKEN": self.token,
        }))
        self.transport = FixtureTransport()
        self.responses = {
            "ListConversations": {"conversations": [
                {
                    "id": "c1",
                    "annotations": {"title": f"Overview {self.token}", "pinned": True},
                    "state": {"summary": "Summary", "runState": "RUN_STATE_RUNNING", "updateTime": "2026-12-03T00:00:00Z"},
                    "csrfToken": self.token,
                },
            ]},
            "GetConversation": {"conversation": {
                "id": "c1",
                "state": {"summary": "Summary", "runState": "RUN_STATE_IDLE"},
                "turns": [
                    {"message": f"Echoed {self.token}", "x-antigravity-csrf-token": self.token},
                ],
            }},
            "CreateConversation": {"conversation": {"id": "c2", "state": {"summary": self.token}}},
        }
        self.calls = []

        def opener(request, timeout):
            method = request.full_url.rsplit("/", 1)[1]
            self.calls.append((method, json.loads(request.data)))
            self.assertEqual(request.full_url, f"http://127.0.0.1:8765/product.v1.ConversationService/{method}")
            headers = {key.lower(): value for key, value in request.header_items()}
            self.assertEqual(headers["x-antigravity-csrf-token"], self.token)
            self.assertEqual(headers["connect-protocol-version"], "1")
            return io.BytesIO(json.dumps(self.responses[method]).encode("utf-8"))

        self.driver = AntigravityDriver(opener)

    def test_local_rpcs_send_header_and_redact_outputs(self):
        self.assertTrue(self.driver.probe(self.transport)["available"])
        sessions = self.driver.list_sessions(self.transport, "local")
        peek = self.driver.peek(self.transport, "local", "c1")
        receipt = self.driver.dispatch(self.transport, "local", "inspect", "/repo", DispatchPolicy())
        self.assertEqual([method for method, _ in self.calls], list(self.responses))
        self.assertEqual(self.calls[0][1]["pageSize"], 25)
        self.assertEqual(sessions[0].session_id, "c1")
        self.assertEqual(sessions[0].status, "running")
        self.assertEqual(peek["session"]["title"], "Summary")
        self.assertEqual(receipt["conversation_id"], "c2")
        self.assertIn("FORBID GPU/MODEL LAUNCH", self.calls[-1][1]["prompt"][0]["text"])
        self.assertNotIn(self.token, json.dumps([sessions[0].to_dict(), peek, receipt]))

    def test_missing_remote_and_non_local_address(self):
        self.assertFalse(self.driver.probe(Mock(kind="ssh"))["available"])
        with patch.dict(os.environ, {}, clear=True):
            self.assertFalse(self.driver.probe(self.transport)["available"])
        with patch.dict(os.environ, {"ANTIGRAVITY_LS_ADDRESS": "https://example.invalid"}):
            self.assertFalse(self.driver.probe(self.transport)["available"])
        self.assertEqual(self.calls, [])

    def test_transport_exception_is_redacted(self):
        driver = AntigravityDriver(Mock(side_effect=URLError(self.token)))
        with self.assertRaises(ConversationError) as captured:
            driver.peek(self.transport, "local", "c1")
        self.assertNotIn(self.token, str(captured.exception))


class GenericDriverTests(unittest.TestCase):
    def test_builtin_commands_in_both_modes_and_prompt_channels(self):
        specs = builtin_adapters()
        commands = {
            "claude-code": (["-p", "--permission-mode", "plan"], ["-p"]),
            "kimi-code": (["--print", "--plan"], ["--print"]),
            "qcoder": (["--approval-mode", "plan"], ["--approval-mode", "auto-edit"]),
            "dsh": (
                ["--profile", "headless", "--permission-mode", "read-only", "-"],
                ["--profile", "headless", "--permission-mode", "workspace-write", "-"],
            ),
        }
        for name, modes in commands.items():
            for mode, flags in zip(("read_only", "write"), modes):
                with self.subTest(name=name, mode=mode):
                    spec = specs[name]
                    transport = FixtureTransport()
                    driver = GenericCliDriver(spec)
                    result = driver.dispatch(transport, "local", "Review `literal`", "/repo", DispatchPolicy(mode=mode))
                    (argv,), kwargs = transport.run.call_args
                    expected = [spec.binary, *flags]
                    if spec.cwd_flag:
                        expected.extend([spec.cwd_flag, "/repo"])
                    if spec.prompt_mode == "arg":
                        expected.append(spec.prompt_flag)
                        self.assertTrue(argv[-1].endswith("Review `literal`"))
                        self.assertEqual(argv[:-1], expected)
                        self.assertNotIn("stdin_bytes", kwargs)
                    else:
                        self.assertEqual(argv, expected)
                        self.assertTrue(kwargs["stdin_bytes"].decode().endswith("Review `literal`"))
                    self.assertEqual(kwargs["cwd"], "/repo")
                    self.assertEqual(result["status"], "completed")
                    self.assertEqual(driver.list_sessions(transport, "local"), [])
                    self.assertFalse(driver.peek(transport, "local", "x")["supported"])

    def test_remote_arg_prompt_is_only_in_python_payload(self):
        spec = builtin_adapters()["qcoder"]
        transport = Mock(kind="ssh", host=HostConfig("remote", kind="ssh"))
        transport.run_python.return_value = {"returncode": 0, "stdout": "done", "stderr": ""}
        prompt = "$(literal) `literal`\n'\""
        result = GenericCliDriver(spec).dispatch(transport, "remote", prompt, "/repo", DispatchPolicy())
        script, payload = transport.run_python.call_args.args
        ast.parse(script, feature_version=(3, 8))
        self.assertNotIn(prompt, script)
        self.assertTrue(payload["argv"][-1].endswith(prompt))
        self.assertEqual(payload["cwd"], "/repo")
        self.assertEqual(result["status"], "completed")
        transport.run.assert_not_called()
