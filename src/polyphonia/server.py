"""提供本机 REST API 与静态控制台 / Serve the local REST API and static console."""

import json
import logging
import mimetypes
import socket
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, unquote, urlsplit

from . import __version__
from .a2a import build_agent_card
from .guardrails import GuardrailViolation

LOG = logging.getLogger(__name__)
WEB_DIR = Path(__file__).with_name("web")
MAX_BODY = 8 * 1024 * 1024


class HttpError(ValueError):
    """包含 HTTP 状态的请求错误 / Request error with an HTTP status."""

    def __init__(self, status, detail):
        super().__init__(detail)
        self.status = status


class ConsoleHandler(BaseHTTPRequestHandler):
    """使用同一个 Hub 执行 API 请求 / Execute API requests through the same hub."""

    def setup(self):
        self.request.settimeout(30)
        super().setup()

    def log_message(self, format, *args):
        # 不把客户端提交的 URL 或正文写入日志 / Do not log client-supplied URLs or bodies.
        LOG.debug("HTTP request handled")

    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, value):
        self._send(status, json.dumps(value, ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _body(self):
        if self.headers.get("Transfer-Encoding"):
            raise HttpError(400, "Transfer-Encoding is unsupported")
        length = int(self.headers.get("Content-Length", "0"))
        if length < 0 or length > MAX_BODY:
            raise HttpError(413, "Invalid request body length")
        if not length:
            return {}
        if self.headers.get_content_type() != "application/json":
            raise HttpError(415, "Use Content-Type: application/json")
        body = json.loads(self.rfile.read(length))
        if not isinstance(body, dict):
            raise HttpError(400, "Expected a JSON object")
        return body

    def _authority(self):
        # 仅接受本机域名或显式绑定的地址，阻止 DNS 重绑定 / Accept localhost or the explicit bind address to stop DNS rebinding.
        host = self.headers.get("Host", "")
        if not host or any(ord(char) < 33 for char in host):
            raise HttpError(403, "Invalid Host header")
        url = urlsplit(f"//{host}")
        port = self.server.server_port
        if url.netloc != host or url.username is not None or url.password is not None:
            raise HttpError(403, "Invalid Host header")
        if url.port is not None and url.port != port:
            raise HttpError(403, "Unexpected Host port")
        if url.hostname not in self.server.allowed_hosts and url.hostname != self.request.getsockname()[0]:
            raise HttpError(403, "Unexpected Host name")
        origin = self.headers.get("Origin")
        if origin is not None and origin != f"http://{host}":
            raise HttpError(403, "Cross-origin request denied")

    def _static(self, path):
        if path == "/":
            subpath = "index.html"
        elif path.startswith("/assets/"):
            subpath = path[1:]
        else:
            raise HttpError(404, "Not found")
        root = WEB_DIR.resolve()
        if "\\" in subpath or any(part in ("", ".", "..") for part in subpath.split("/")):
            raise HttpError(404, "Not found")
        file = (root / subpath).resolve()
        if not file.is_relative_to(root) or (
            subpath.startswith("assets/") and not file.is_relative_to(root / "assets")
        ) or not file.is_file():
            raise HttpError(404, "Not found")
        mime = mimetypes.guess_type(file.name)[0] or "application/octet-stream"
        self._send(200, file.read_bytes(), mime)

    def _get(self, parts, query):
        hub = self.server.hub
        integer = lambda key, default: int(query.get(key, [default])[0])
        if parts == ["api", "doctor"]:
            return hub.doctor()
        if parts == ["api", "health"]:
            return {"ok": True, "version": __version__}
        if parts == ["api", "meta"]:
            return {
                "version": __version__,
                "demo": bool(getattr(hub, "demo_mode", False)),
                "config_path": "Temporary demo configuration" if getattr(hub, "demo_mode", False) else str(hub.config.path),
                "defaults": hub.config.defaults,
            }
        if parts == ["api", "overview"]:
            return hub.get_overview()
        if parts == ["api", "hosts"]:
            return hub.list_hosts()
        if parts == ["api", "adapters"]:
            return hub.list_adapters()
        if parts == ["api", "sessions"]:
            return hub.list_sessions(query.get("host", [None])[0], query.get("adapter", [None])[0], integer("limit", 25))
        if len(parts) == 6 and parts[:2] == ["api", "sessions"] and parts[-1] == "peek":
            return hub.peek_session(*parts[2:5], tail=integer("tail", 6))
        if parts == ["api", "dispatches"]:
            return hub.list_dispatches(integer("limit", 50))
        if len(parts) == 3 and parts[:2] == ["api", "dispatches"]:
            return hub.get_dispatch(parts[2])
        if parts == ["api", "snippets"]:
            client = query.get("client", ["codex"])[0]
            return {"client": client, "snippet": hub.render_mcp_snippet(client)}
        if parts == [".well-known", "agent-card.json"]:
            return build_agent_card(hub, self.server.base_url)
        raise HttpError(404, "Not found")

    def _post(self, parts, data):
        hub = self.server.hub
        if parts == ["api", "hosts"]:
            return 201, hub.add_host(**data)
        if len(parts) == 4 and parts[:2] == ["api", "hosts"] and parts[-1] == "probe":
            return 200, hub.probe_host(parts[2])
        if parts == ["api", "adapters"]:
            return 201, hub.add_adapter(data)
        if len(parts) == 4 and parts[:2] == ["api", "adapters"] and parts[-1] == "toggle":
            return 200, hub.toggle_adapter(parts[2], **data)
        if parts == ["api", "dispatch"]:
            return 200, hub.dispatch_task(**data)
        if parts == ["api", "cross-review"]:
            return 200, hub.cross_review(**data)
        raise HttpError(404, "Not found")

    def _handle(self, method):
        try:
            self._authority()
            url = urlsplit(self.path)
            if url.netloc or url.scheme:
                raise HttpError(400, "Expected a relative request URL")
            path = unquote(url.path, errors="strict")
            if "\0" in path:
                raise HttpError(400, "Invalid URL path")
            parts = path.removeprefix("/").split("/")
            if method == "GET":
                if path == "/" or path.startswith("/assets/"):
                    self._static(path)
                else:
                    self._json(200, self._get(parts, parse_qs(url.query)))
            elif method == "POST":
                status, response = self._post(parts, self._body())
                self._json(status, response)
            elif len(parts) == 3 and parts[:2] == ["api", "hosts"]:
                self._json(200, self.server.hub.delete_host(parts[2]))
            elif len(parts) == 3 and parts[:2] == ["api", "adapters"] and getattr(self.server.hub, "demo_mode", False):
                self._json(200, self.server.hub.delete_adapter(parts[2]))
            else:
                raise HttpError(404, "Not found")
        except HttpError as exc:
            self._json(exc.status, {"error": {"code": "http_error", "detail": str(exc)}})
        except GuardrailViolation as exc:
            self._json(400, {"error": exc.to_dict()})
        except KeyError:
            self._json(404, {"error": {"code": "not_found", "detail": "Host, adapter, or dispatch not found"}})
        except (ValueError, TypeError) as exc:
            self._json(400, {"error": {"code": "invalid_request", "detail": str(exc)}})
        except (BrokenPipeError, ConnectionResetError, TimeoutError):
            LOG.debug("HTTP client disconnected or timed out")
        except (OSError, RuntimeError, sqlite3.Error) as exc:
            LOG.warning("HTTP operation failed: %s", exc)
            self._json(502, {"error": {"code": "operation_failed", "detail": str(exc)}})

    def do_GET(self):
        self._handle("GET")

    def do_POST(self):
        self._handle("POST")

    def do_DELETE(self):
        self._handle("DELETE")


def create_server(hub, host="127.0.0.1", port=7842):
    server_type = ThreadingHTTPServer
    if ":" in host:
        class IPv6Server(ThreadingHTTPServer):
            address_family = socket.AF_INET6

        server_type = IPv6Server
    server = server_type((host, port), ConsoleHandler)
    address = server.server_address[0]
    allowed = {host.lower(), address, "localhost", "127.0.0.1", "::1"}
    advertised = "127.0.0.1" if address == "0.0.0.0" else address
    if address == "::":
        advertised = "::1"
    if ":" in advertised:
        advertised = f"[{advertised}]"
    server.allowed_hosts = allowed
    server.base_url = f"http://{advertised}:{server.server_port}"
    server.hub = hub
    return server
