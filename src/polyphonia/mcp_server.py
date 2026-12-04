"""通过标准输入输出处理 MCP JSON-RPC / Handle MCP JSON-RPC over stdio."""

import json
import logging
import os
import sys
from pathlib import Path

from . import __version__
from .a2a import build_agent_card
from .guardrails import GuardrailViolation
from .server import console_meta

LOG = logging.getLogger(__name__)
MAX_MESSAGE = 8 * 1024 * 1024
VERSIONS = ("2025-11-25", "2025-06-18", "2025-03-26", "2024-11-05")
STRING = {"type": "string"}
COUNT = {"type": "integer", "minimum": 0}
POLICY = {
    "type": "object",
    "properties": {
        "mode": {"enum": ["read_only", "write"]},
        "gpu_policy": {"enum": ["forbid", "allow", "require_free"]},
        "min_free_gpus": COUNT,
        "repo_scope": {"type": ["string", "array", "null"], "items": STRING},
        "timeout_sec": {"type": "integer", "minimum": 1},
    },
    "additionalProperties": False,
}
DISPATCH_PROPERTIES = {
    "host": STRING, "adapter": STRING, "cwd": STRING, "target_session": STRING,
    "policy": POLICY, "wait": {"type": "boolean"}, "dry_run": {"type": "boolean"},
}


UI_URI = "ui://polyphonia/console.html"
UI_RESOURCE = {
    "uri": UI_URI, "mimeType": "text/html;profile=mcp-app",
    "_meta": {"ui": {"prefersBorder": False}},
}
APP_ONLY = {"ui": {"visibility": ["app"]}}
STRINGS = {"type": "array", "items": STRING}
BOOL = {"type": "boolean"}


def app_html():
    override = os.environ.get("POLYPHONIA_APP_HTML")
    if override:
        path = Path(override)
        try:
            if path.is_file():
                return path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            pass
    return (Path(__file__).with_name("web") / "mcp_app.html").read_text(encoding="utf-8")


def tool(name, description, properties=None, required=(), *, title=None, meta=None):
    return {
        "name": name, "description": description,
        **({"title": title} if title else {}),
        **({"_meta": meta} if meta else {}),
        "inputSchema": {
            "type": "object", "properties": properties or {},
            "required": list(required), "additionalProperties": False,
        },
    }


TOOLS = [
    tool("open_console", "Open the Polyphonia multi-host agent control plane UI.",
         {"view": {"enum": ["deck", "ledger", "connect"]}, "host": STRING, "adapter": STRING},
         title="Polyphonia", meta={
             "ui": {"resourceUri": UI_URI},
             "com.google.antigravity/ui": {"entrypoints": [
                 {"type": "aux_pane", "title": "Polyphonia"}, {"type": "global", "title": "Polyphonia"},
             ]},
         }),
    tool("app_get_overview", "Load the console overview.", meta=APP_ONLY),
    tool("app_get_connect_info", "Load client connection details.", {"client": STRING}, meta=APP_ONLY),
    tool("app_probe_host", "Probe a host.", {"name": STRING}, ("name",), meta=APP_ONLY),
    tool("app_add_host", "Register a host.", {
        "name": STRING, "kind": STRING, "label": STRING, "ssh_target": STRING, "proxy_url": STRING,
        "path_prefix": STRING, "allowed_repos": STRINGS, "connect_timeout_sec": COUNT, "enabled": BOOL,
    }, ("name",), meta=APP_ONLY),
    tool("app_delete_host", "Remove a host.", {"name": STRING}, ("name",), meta=APP_ONLY),
    tool("app_add_adapter", "Register an adapter.", {
        "name": STRING, "driver": STRING, "label": STRING, "enabled": BOOL, "binary": STRING,
        "probe_args": STRINGS, "read_only_args": STRINGS, "write_args": STRINGS, "cwd_flag": STRING,
        "prompt_mode": STRING, "prompt_flag": STRING, "supports_sessions": BOOL, "description": STRING,
        "homepage": STRING, "env_passthrough": STRINGS, "adapter_file": STRING, "category": STRING,
    }, ("name", "binary"), meta=APP_ONLY),
    tool("app_toggle_adapter", "Set adapter availability.", {"name": STRING, "enabled": BOOL}, ("name",), meta=APP_ONLY),
    tool("app_delete_adapter", "Remove a demo adapter.", {"name": STRING}, ("name",), meta=APP_ONLY),
    tool("app_doctor", "Run console diagnostics.", meta=APP_ONLY),
    tool("app_list_dispatches", "List dispatch receipts.", {"limit": COUNT}, meta=APP_ONLY),
    tool("app_get_dispatch", "Read a dispatch receipt.", {"dispatch_id": STRING}, ("dispatch_id",), meta=APP_ONLY),
    tool("list_hosts_and_gpus", "Check configured hosts and GPU availability."),
    tool("list_adapters", "List configured agent adapters."),
    tool("list_sessions", "Find recent agent sessions.", {"host": STRING, "adapter": STRING, "limit": COUNT}),
    tool("peek_session", "Read recent turns in an agent session.",
         {"host": STRING, "adapter": STRING, "session_id": STRING, "tail": COUNT}, ("host", "adapter", "session_id")),
    tool("dispatch_task", "Run a policy-checked task.", {**DISPATCH_PROPERTIES, "prompt": STRING},
         ("host", "adapter", "cwd", "prompt")),
    tool("await_dispatch", "Wait for a queued dispatch to finish.", {"dispatch_id": STRING, "timeout_sec": COUNT}, ("dispatch_id",)),
    tool("cross_review", "Request an independent read-only review of a diff or question.",
         {**DISPATCH_PROPERTIES, "diff": STRING, "question": STRING}, ("host", "adapter", "cwd")),
]
RESOURCES = {
    "polyphonia://overview": "Polyphonia overview",
    "polyphonia://hosts": "Configured hosts",
    "polyphonia://adapters": "Configured adapters",
    "polyphonia://agent-card": "A2A Agent Card",
}


class RpcError(ValueError):
    """带 JSON-RPC 错误码的请求错误 / Request error carrying a JSON-RPC status code."""

    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def read_message(stream, line):
    # 按字节读取帧，以正确处理 UTF-8 字节数 / Read frames as bytes so UTF-8 lengths remain accurate.
    if not line.lower().startswith(b"content-length:"):
        if len(line) > MAX_MESSAGE:
            raise RpcError(-32700, "Message too large")
        return line
    try:
        length = int(line.split(b":", 1)[1])
        if not 0 < length <= MAX_MESSAGE:
            raise ValueError
        for _ in range(32):
            header = stream.readline(8192)
            if header in (b"\n", b"\r\n"):
                break
            if b":" not in header or not header.endswith(b"\n"):
                raise ValueError
        else:
            raise ValueError
        raw = stream.read(length)
        if len(raw) != length:
            raise ValueError
    except ValueError:
        raise RpcError(-32700, "Invalid Content-Length frame") from None
    return raw


class McpStdioServer:
    """在同一标准流兼容换行和长度帧 / Accept newline and length framing on the same stdio stream."""

    def __init__(self, hub):
        self.hub = hub
        self._tools = {
            "open_console": self._open_console,
            "app_get_overview": self._overview,
            "app_get_connect_info": self._connect_info,
            "app_probe_host": hub.probe_host,
            "app_add_host": hub.add_host,
            "app_delete_host": hub.delete_host,
            "app_add_adapter": lambda **args: hub.add_adapter(args),
            "app_toggle_adapter": hub.toggle_adapter,
            "app_delete_adapter": self._delete_adapter,
            "app_doctor": hub.doctor,
            "app_list_dispatches": hub.list_dispatches,
            "app_get_dispatch": hub.get_dispatch,
            "list_hosts_and_gpus": lambda: hub.list_hosts(probe=True),
            "list_adapters": hub.list_adapters,
            "list_sessions": hub.list_sessions,
            "peek_session": hub.peek_session,
            "dispatch_task": hub.dispatch_task,
            "await_dispatch": hub.await_dispatch,
            "cross_review": hub.cross_review,
        }
        self._resources = dict(zip(RESOURCES, (
            hub.get_overview, hub.list_hosts, hub.list_adapters, lambda: build_agent_card(hub),
        )))

    def _overview(self):
        return {"health": {"ok": True, "version": __version__}, "meta": console_meta(self.hub),
                "overview": self.hub.get_overview()}

    def _open_console(self, view=None, host=None, adapter=None):
        return {"view": view or "deck", "host": host, "adapter": adapter, **self._overview()}

    def _connect_info(self, client="antigravity"):
        return {"client": client, "snippet": self.hub.render_mcp_snippet(client),
                "agent_card": build_agent_card(self.hub), "meta": console_meta(self.hub)}

    def _delete_adapter(self, name):
        if not getattr(self.hub, "demo_mode", False):
            raise ValueError("Deleting adapters is only supported in demo mode")
        return self.hub.delete_adapter(name)

    def _dispatch(self, method, params):
        if method == "initialize":
            version = params.get("protocolVersion")
            return {
                "protocolVersion": version if version in VERSIONS else VERSIONS[0],
                "serverInfo": {"name": "polyphonia", "version": __version__},
                "capabilities": {"tools": {}, "resources": {}},
            }
        if method in ("ping", "notifications/initialized"):
            return {}
        if method == "tools/list":
            return {"tools": TOOLS}
        if method == "tools/call":
            name, arguments = params.get("name"), params.get("arguments", {})
            if not isinstance(name, str) or name not in self._tools:
                raise RpcError(-32602, "Unknown tool")
            if not isinstance(arguments, dict):
                raise RpcError(-32602, "Invalid tool arguments")
            try:
                result = self._tools[name](**arguments)
            except (GuardrailViolation, KeyError, TypeError, ValueError, RuntimeError, OSError) as exc:
                return {"content": [{"type": "text", "text": str(exc)}], "isError": True}
            return {
                "content": [{"type": "text", "text": json.dumps(result, ensure_ascii=False)}],
                "structuredContent": result if isinstance(result, dict) else {"items": result},
                "isError": isinstance(result, dict) and result.get("status") in ("failed", "rejected", "aborted"),
            }
        if method == "resources/list":
            return {"resources": [
                {"uri": uri, "name": name, "mimeType": "application/json"} for uri, name in RESOURCES.items()
            ] + [{**UI_RESOURCE, "name": "Polyphonia Console"}]}
        if method == "resources/read":
            uri = params.get("uri")
            if uri == UI_URI:
                return {"contents": [{**UI_RESOURCE, "text": app_html()}]}
            if not isinstance(uri, str) or uri not in self._resources:
                raise RpcError(-32002, "Resource not found")
            return {"contents": [{
                "uri": uri, "mimeType": "application/json",
                "text": json.dumps(self._resources[uri](), ensure_ascii=False),
            }]}
        raise RpcError(-32601, "Method not found")

    @staticmethod
    def _error(request_id, code, message):
        return {"jsonrpc": "2.0", "id": request_id, "error": {"code": code, "message": message}}

    def handle_request(self, request):
        if not isinstance(request, dict) or request.get("jsonrpc") != "2.0" or not isinstance(request.get("method"), str):
            return self._error(None, -32600, "Invalid Request")
        request_id = request.get("id")
        if type(request_id) not in (str, int, type(None)):
            return self._error(None, -32600, "Invalid Request ID")
        if "id" not in request:
            return None
        try:
            params = request.get("params", {})
            if not isinstance(params, dict):
                raise RpcError(-32602, "Invalid params")
            return {"jsonrpc": "2.0", "id": request_id, "result": self._dispatch(request["method"], params)}
        except RpcError as exc:
            return self._error(request_id, exc.code, str(exc))
        except (KeyError, TypeError, ValueError, RuntimeError, OSError) as exc:
            LOG.warning("MCP request failed: %s", exc)
            return self._error(request_id, -32603, "Internal error")

    def run(self, stdin=None, stdout=None):
        source = stdin if stdin is not None else sys.stdin.buffer
        sink = stdout if stdout is not None else sys.stdout.buffer
        while line := source.readline(MAX_MESSAGE + 1):
            if not line.strip():
                continue
            framed = line.lower().startswith(b"content-length:")
            try:
                response = self.handle_request(json.loads(read_message(source, line)))
            except (UnicodeError, ValueError) as exc:
                response = self._error(None, -32700, str(exc) if isinstance(exc, RpcError) else "Parse error")
            if response is None:
                continue
            data = json.dumps(response, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
            if framed:
                sink.write(f"Content-Length: {len(data)}\r\n\r\n".encode("ascii") + data)
            else:
                sink.write(data + b"\n")
            sink.flush()
