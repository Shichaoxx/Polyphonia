"""离线验证 MCP 和 REST 公共入口 / Verify public MCP and REST entry points offline."""

import io
import json
import os
import unittest
from http.client import HTTPResponse
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from polyphonia import __version__
from polyphonia.guardrails import GuardrailViolation
from polyphonia.hub import PolyphoniaHub
from polyphonia.mcp_server import McpStdioServer, read_message
from polyphonia.server import create_server
from test_store_and_hub import FixtureDriver, FixtureHost


class ApiFixture(unittest.TestCase):
    def setUp(self):
        # 隔离宿主 Antigravity 环境变量，确保离线测试可复现 / Isolate host Antigravity env vars for deterministic offline tests.
        self.enterContext(patch.dict(os.environ, {"ANTIGRAVITY_LS_ADDRESS": "", "ANTIGRAVITY_CSRF_TOKEN": ""}))
        self.directory = Path(self.enterContext(TemporaryDirectory()))
        self.hub = PolyphoniaHub(
            self.directory / "config.yaml", self.directory / "ledger.sqlite",
            transport_factory=FixtureHost, drivers={"codex": FixtureDriver()},
        )
        self.target = {"host": "local", "adapter": "codex", "cwd": str(self.directory)}


class McpTests(ApiFixture):
    @staticmethod
    def rpc(method, request_id=None, **params):
        request = {"jsonrpc": "2.0", "method": method, "params": params}
        if request_id is not None:
            request["id"] = request_id
        return request

    def round_trip(self, requests, framed):
        source = io.BytesIO()
        sink = io.BytesIO()
        for request in requests:
            data = json.dumps(request, ensure_ascii=False).encode("utf-8")
            if framed:
                source.write(f"Content-Length: {len(data)}\r\nContent-Type: application/json\r\n\r\n".encode() + data)
            else:
                source.write(data + b"\n")
        source.seek(0)
        McpStdioServer(self.hub).run(source, sink)
        sink.seek(0)
        responses = []
        while line := sink.readline():
            self.assertEqual(line.startswith(b"Content-Length:"), framed)
            responses.append(json.loads(read_message(sink, line)))
        return responses

    def test_full_round_trip_in_both_framing_modes(self):
        requests = [
            self.rpc("initialize", 1, protocolVersion="2025-06-18"),
            self.rpc("notifications/initialized"),
            self.rpc("ping", 2),
            self.rpc("tools/list", 3),
            self.rpc("tools/call", 4, name="list_hosts_and_gpus"),
            self.rpc("tools/call", 5, name="list_adapters"),
            self.rpc("tools/call", 6, name="dispatch_task", arguments={**self.target, "prompt": "检查"}),
            self.rpc("tools/call", 7, name="cross_review", arguments={
                **self.target, "diff": "+ 输入", "policy": {"mode": "write", "gpu_policy": "allow"},
            }),
            self.rpc("tools/call", 8, name="list_sessions", arguments={"host": "local"}),
            self.rpc("tools/call", 9, name="peek_session", arguments={
                "host": "local", "adapter": "codex", "session_id": "fixture-thread",
            }),
            self.rpc("resources/list", 10),
            self.rpc("resources/read", 11, uri="polyphonia://overview"),
            self.rpc("resources/read", 12, uri="polyphonia://hosts"),
            self.rpc("resources/read", 13, uri="polyphonia://adapters"),
            self.rpc("resources/read", 14, uri="polyphonia://agent-card"),
        ]
        for framed in (False, True):
            with self.subTest(framed=framed):
                replies = self.round_trip(requests, framed)
                self.assertEqual([response["id"] for response in replies], list(range(1, 15)))
                results = {response["id"]: response["result"] for response in replies}
                self.assertEqual(results[1]["protocolVersion"], "2025-06-18")
                self.assertEqual(results[1]["serverInfo"]["version"], __version__)
                self.assertEqual(len(results[3]["tools"]), 19)
                self.assertTrue(results[4]["structuredContent"]["items"][0]["gpus"][0]["is_free"])
                self.assertEqual(len(results[5]["structuredContent"]["items"]), 9)
                receipt = results[6]["structuredContent"]
                self.assertEqual(receipt["status"], "completed")
                self.assertEqual(receipt["prompt_preview"], "检查")
                self.assertEqual(results[7]["structuredContent"]["policy"]["mode"], "read_only")
                self.assertEqual(results[7]["structuredContent"]["policy"]["gpu_policy"], "forbid")
                self.assertEqual(results[8]["structuredContent"]["items"][0]["session_id"], "fixture-thread")
                self.assertEqual(results[9]["structuredContent"]["turns"][0]["message"], "Ready")
                self.assertEqual(len(results[10]["resources"]), 5)
                self.assertIn("recent_dispatches", json.loads(results[11]["contents"][0]["text"]))
                self.assertEqual(json.loads(results[12]["contents"][0]["text"])[0]["name"], "local")
                self.assertEqual(len(json.loads(results[13]["contents"][0]["text"])), 9)
                self.assertEqual(json.loads(results[14]["contents"][0]["text"])["name"], "Polyphonia")
                [awaited] = self.round_trip([self.rpc("tools/call", 1, name="await_dispatch", arguments={
                    "dispatch_id": receipt["dispatch_id"],
                })], framed)
                self.assertEqual(awaited["result"]["structuredContent"]["status"], "completed")

    def result(self, method, **params):
        [response] = self.round_trip([self.rpc(method, 1, **params)], False)
        return response["result"]

    def call(self, tool_name, **arguments):
        result = self.result("tools/call", name=tool_name, arguments=arguments)
        self.assertFalse(result["isError"], result["content"])
        return result["structuredContent"]

    def test_native_entrypoints_and_app_visibility(self):
        tools = {t["name"]: t for t in self.result("tools/list")["tools"]}
        entry = tools["open_console"]
        self.assertEqual(entry["title"], "Polyphonia")
        self.assertEqual(entry["_meta"]["ui"]["resourceUri"], "ui://polyphonia/console.html")
        self.assertEqual(entry["_meta"]["com.google.antigravity/ui"]["entrypoints"], [
            {"type": "aux_pane", "title": "Polyphonia"}, {"type": "global", "title": "Polyphonia"},
        ])
        self.assertEqual(entry["inputSchema"]["required"], [])
        self.assertEqual({name for name, t in tools.items() if t.get("_meta", {}).get("ui", {}).get("visibility") == ["app"]},
                         {"app_get_overview", "app_get_connect_info", "app_probe_host", "app_add_host",
                          "app_delete_host", "app_add_adapter", "app_toggle_adapter", "app_delete_adapter",
                          "app_doctor", "app_list_dispatches", "app_get_dispatch"})
        launch = self.call("open_console")
        self.assertEqual((launch["view"], launch["host"], launch["adapter"]), ("deck", None, None))
        self.assertEqual(launch["health"], {"ok": True, "version": __version__})
        self.assertEqual(launch["meta"]["config_path"], str(self.hub.config.path))
        launch = self.call("open_console", view="ledger", host="local", adapter="codex")
        self.assertEqual((launch["view"], launch["host"], launch["adapter"]), ("ledger", "local", "codex"))
        self.assertEqual(self.call("app_get_overview")["overview"].keys(), launch["overview"].keys())

    def test_app_html_and_iteration_override(self):
        uri = "ui://polyphonia/console.html"
        attrs = {"uri": uri, "mimeType": "text/html;profile=mcp-app", "_meta": {"ui": {"prefersBorder": False}}}
        self.assertIn({**attrs, "name": "Polyphonia Console"}, self.result("resources/list")["resources"])
        path = self.directory / "iteration.html"
        with patch.dict(os.environ, {"POLYPHONIA_APP_HTML": str(path)}):
            [content] = self.result("resources/read", uri=uri)["contents"]
            html = content.pop("text")
            self.assertEqual(content, attrs)
            self.assertIn("window.__POLYPHONIA_MCP_APP__ = true", html)
            self.assertLess(len(html.encode()), 1024 * 1024)
            self.assertNotRegex(html, r"<link\b|<script\b[^>]*\bsrc=")
            path.write_text("<p>工作台</p>", encoding="utf-8")
            self.assertEqual(self.result("resources/read", uri=uri)["contents"], [{**attrs, "text": "<p>工作台</p>"}])

    def test_app_operations(self):
        info = self.call("app_get_connect_info")
        self.assertEqual(info["client"], "antigravity")
        self.assertEqual(info["agent_card"]["name"], "Polyphonia")
        self.assertIn("mcp_servers.polyphonia", self.call("app_get_connect_info", client="codex")["snippet"])
        self.call("app_add_host", name="fixture")
        self.assertTrue(self.call("app_probe_host", name="fixture")["reachable"])
        self.assertTrue(self.call("app_delete_host", name="fixture")["deleted"])
        self.call("app_add_adapter", name="fixture", binary="helper")
        self.assertFalse(self.call("app_toggle_adapter", name="fixture", enabled=False)["enabled"])
        error = self.result("tools/call", name="app_delete_adapter", arguments={"name": "fixture"})
        self.assertTrue(error["isError"])
        self.assertEqual(error["content"][0]["text"], "Deleting adapters is only supported in demo mode")
        with patch.object(self.hub, "demo_mode", True, create=True), patch.object(
            self.hub, "delete_adapter", create=True, return_value={"deleted": True}
        ) as delete:
            self.assertTrue(self.call("app_delete_adapter", name="fixture")["deleted"])
            delete.assert_called_once_with("fixture")
        host = FixtureHost(self.hub.config.hosts["local"])
        host.run_python.return_value = "3.11"
        with patch.object(self.hub, "_transport_factory", return_value=host):
            self.assertIn("ledger", self.call("app_doctor"))
        receipt = self.call("dispatch_task", **self.target, prompt="inspect")
        self.assertEqual(self.call("app_list_dispatches", limit=1)["items"], [receipt])
        self.assertEqual(self.call("app_get_dispatch", dispatch_id=receipt["dispatch_id"]), receipt)
        with patch.object(self.hub, "probe_host", side_effect=GuardrailViolation("scope", "outside scope")):
            result = self.result("tools/call", name="app_probe_host", arguments={"name": "local"})
            self.assertTrue(result["isError"])
            self.assertEqual(result["content"][0]["text"], "outside scope")

    def test_rpc_errors_and_recovery(self):
        source = io.BytesIO(b'{bad json\n{"jsonrpc":"2.0","id":2,"method":"unknown"}\n'
                            b'{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"missing"}}\n')
        sink = io.BytesIO()
        McpStdioServer(self.hub).run(source, sink)
        errors = [json.loads(line)["error"]["code"] for line in sink.getvalue().splitlines()]
        self.assertEqual(errors, [-32700, -32601, -32602])

    def test_truncated_content_length_frame_returns_parse_error(self):
        sink = io.BytesIO()
        McpStdioServer(self.hub).run(io.BytesIO(b"Content-Length: 24\r\n\r\n{}"), sink)
        sink.seek(0)
        message = json.loads(read_message(sink, sink.readline()))
        self.assertEqual(message["error"]["code"], -32700)


class MemorySocket:
    """通过内存字节流驱动 HTTP 处理器 / Drive the HTTP handler with in-memory bytes."""

    def __init__(self, raw=b""):
        self.input = io.BytesIO(raw)
        self.output = bytearray()

    def settimeout(self, timeout):
        pass

    def makefile(self, *args, **kwargs):
        return self.input

    def sendall(self, data):
        self.output.extend(data)

    def getsockname(self):
        return ("127.0.0.1", 0)


class ServerTests(ApiFixture):
    def setUp(self):
        super().setUp()
        self.server = self.enterContext(create_server(self.hub, port=0))
        self.assertEqual(self.server.server_address[0], "127.0.0.1")
        self.assertGreater(self.server.server_port, 0)

    def request(self, method, path, data=None, *, headers=None, status=200, is_json=True):
        authority = f"127.0.0.1:{self.server.server_port}"
        headers = {"Host": authority, **(headers or {})}
        body = b"" if data is None else json.dumps(data).encode()
        if body:
            headers.setdefault("Content-Type", "application/json")
            headers["Content-Length"] = str(len(body))
        lines = [f"{method} {path} HTTP/1.1", *[f"{k}: {v}" for k, v in headers.items()], "", ""]
        request = MemorySocket("\r\n".join(lines).encode() + body)
        self.server.finish_request(request, ("127.0.0.1", 45000))
        with HTTPResponse(MemorySocket(request.output)) as response:
            response.begin()
            response_body = response.read()
            self.assertEqual(response.status, status, response_body)
        return json.loads(response_body) if is_json else response_body

    def test_health_overview_and_card(self):
        self.assertEqual(self.request("GET", "/api/health"), {"ok": True, "version": __version__})
        meta = self.request("GET", "/api/meta")
        self.assertEqual(meta["version"], __version__)
        self.assertIn("defaults", meta)
        overview = self.request("GET", "/api/overview")
        self.assertEqual(set(overview), {"hosts", "adapters", "sessions", "recent_dispatches"})
        self.assertTrue(overview["hosts"][0]["gpus"][0]["is_free"])
        card = self.request("GET", "/.well-known/agent-card.json")
        self.assertEqual(card["url"], f"http://127.0.0.1:{self.server.server_port}")
        self.assertEqual(len(card["skills"]), 9)

    def test_host_add_probe_list_and_delete(self):
        self.assertEqual(self.request("GET", "/api/hosts")[0]["name"], "local")
        created = self.request("POST", "/api/hosts", {"name": "staging", "kind": "ssh", "ssh_target": "example.invalid"}, status=201)
        self.assertEqual(created["name"], "staging")
        report = self.request("POST", "/api/hosts/staging/probe")
        self.assertTrue(report["reachable"])
        self.assertTrue(report["adapters"]["codex"]["available"])
        self.assertTrue(self.request("DELETE", "/api/hosts/staging")["deleted"])
        self.request("DELETE", "/api/hosts/staging", status=404)

    def test_adapter_create_list_and_toggle(self):
        adapters = self.request("GET", "/api/adapters")
        self.assertEqual(len(adapters), 9)
        custom = self.request("POST", "/api/adapters", {"name": "custom", "binary": "helper"}, status=201)
        self.assertTrue(custom["enabled"])
        self.assertFalse(self.request("POST", "/api/adapters/custom/toggle")["enabled"])
        self.assertTrue(self.request("POST", "/api/adapters/custom/toggle", {"enabled": True})["enabled"])

    def test_session_filters_peek_and_invalid_limit(self):
        sessions = self.request("GET", "/api/sessions?host=local&adapter=codex&limit=1")
        self.assertEqual(len(sessions), 1)
        peek = self.request("GET", "/api/sessions/local/codex/fixture-thread/peek?tail=1")
        self.assertEqual(peek["turns"][0]["type"], "agent_message")
        self.request("GET", "/api/sessions?limit=-1", status=400)

    def test_dispatch_cross_review_and_ledger_endpoints(self):
        receipt = self.request("POST", "/api/dispatch", {**self.target, "prompt": "Inspect"})
        self.assertEqual(receipt["status"], "completed")
        key = receipt["dispatch_id"]
        self.assertEqual(self.request("GET", f"/api/dispatches/{key}"), receipt)
        review = self.request("POST", "/api/cross-review", {
            **self.target, "question": "Any issues?", "policy": {"mode": "write", "gpu_policy": "allow"},
        })
        self.assertEqual(review["policy"]["mode"], "read_only")
        self.assertEqual(review["policy"]["gpu_policy"], "forbid")
        self.assertEqual(self.request("GET", "/api/dispatches?limit=1"), [review])
        self.request("GET", "/api/dispatches/unknown", status=404)

    def test_snippets_and_console(self):
        installed = "/fixture/bin/polyphonia"
        with patch("polyphonia.hub.shutil.which", return_value=installed):
            for client in ("codex", "claude", "antigravity"):
                snippet = self.request("GET", f"/api/snippets?client={client}")
                self.assertIn(f'"{installed}"', snippet["snippet"])
        self.assertIn(b"<title>Polyphonia</title>", self.request("GET", "/", is_json=False))

    def test_static_path_traversal_and_symlink_escape(self):
        with TemporaryDirectory() as directory:
            root = Path(directory) / "web"
            assets = root / "assets"
            assets.mkdir(parents=True)
            (assets / "ok.txt").write_text("asset")
            outside = root.parent / "outside.txt"
            outside.write_text("external")
            (assets / "escape.txt").symlink_to(outside)
            with patch("polyphonia.server.WEB_DIR", root):
                self.assertEqual(self.request("GET", "/assets/ok.txt", is_json=False), b"asset")
                for path in ("/assets/%2e%2e/outside.txt", "/assets/%2e%2e%2foutside.txt", "/assets/escape.txt"):
                    self.request("GET", path, status=404)

    def test_cross_origin_dns_rebinding_and_non_json_post_rejected(self):
        self.request("GET", "/api/health", headers={"Host": "external.invalid"}, status=403)
        self.request("POST", "/api/hosts", {"name": "injected"}, headers={"Origin": "http://external.invalid"}, status=403)
        self.request("POST", "/api/hosts", {"name": "injected"}, headers={"Content-Type": "text/plain"}, status=415)
        self.assertEqual([host["name"] for host in self.hub.list_hosts()], ["local"])
