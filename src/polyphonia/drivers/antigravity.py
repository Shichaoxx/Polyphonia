"""访问本机 Antigravity 会话服务 / Access the local Antigravity conversation service."""

import ipaddress
import json
import os
from urllib.error import URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener

from ..models import AgentSession
from ..transport import CSRF_ENV
from .base import AgentDriver, guarded_prompt

ADDR_ENV = "ANTIGRAVITY_LS_ADDRESS"
SERVICE = "/product.v1.ConversationService/"


class NoRedirect(HTTPRedirectHandler):
    """禁止携带凭据重定向 / Prevent redirects carrying the credential."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class ConversationError(RuntimeError):
    """无凭据的会话服务错误 / Credential-free conversation service error."""


def endpoint(address: str) -> str:
    if any(ord(char) < 33 for char in address):
        raise ValueError("Invalid Antigravity address")
    url = urlsplit(address if "://" in address else f"http://{address}")
    if url.scheme != "http" or url.username is not None or url.password is not None or (
        url.path not in ("", "/") or url.query or url.fragment
    ):
        raise ValueError("Antigravity requires a local HTTP address")
    if url.hostname == "localhost":
        host = "127.0.0.1"
    else:
        ip = ipaddress.ip_address(url.hostname or "")
        if not ip.is_loopback:
            raise ValueError("Antigravity address must be loopback")
        host = f"[{ip}]" if ip.version == 6 else str(ip)
    return f"http://{host}" + (f":{url.port}" if url.port is not None else "")


def sanitized(value, token):
    if isinstance(value, dict):
        return {
            sanitized(key, token): sanitized(data, token)
            for key, data in value.items()
            if "csrf" not in key.lower()
        }
    if isinstance(value, list):
        return [sanitized(data, token) for data in value]
    if isinstance(value, str):
        return value.replace(token, "[redacted]")
    return value


class AntigravityDriver(AgentDriver):
    """在本机使用 Connect JSON 调用会话 RPC / Use local Connect JSON conversation RPCs."""

    def __init__(self, opener=None):
        self._opener = opener or build_opener(ProxyHandler({}), NoRedirect()).open

    def _settings(self, transport):
        if getattr(transport, "kind", "local") != "local":
            raise ConversationError("Antigravity is available only on the local host")
        address = os.environ.get(ADDR_ENV)
        if not address or CSRF_ENV not in os.environ:
            raise ConversationError(f"Set {ADDR_ENV} and {CSRF_ENV} to connect to Antigravity")
        try:
            return endpoint(address)
        except ValueError:
            raise ConversationError(f"{ADDR_ENV} must be a loopback HTTP address") from None

    def _call(self, transport, method, payload, timeout=10):
        url = self._settings(transport)
        # 凭据只在 HTTP 调用期间使用 / Use the credential only for the HTTP request.
        token = os.environ.get(CSRF_ENV)
        if not token or "\r" in token or "\n" in token:
            raise ConversationError("Antigravity credential is missing or invalid")
        request = Request(
            url + SERVICE + method, data=json.dumps(payload).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Connect-Protocol-Version": "1",
                "x-antigravity-csrf-token": token,
            },
            method="POST",
        )
        try:
            with self._opener(request, timeout=timeout) as response:
                result = json.load(response)
            if not isinstance(result, dict):
                raise ValueError("Invalid response")
            return sanitized(result, token)
        except (URLError, ValueError, OSError):
            raise ConversationError(f"Antigravity {method} request failed") from None

    def probe(self, transport) -> dict:
        try:
            self._settings(transport)
        except ConversationError as exc:
            return {"available": False, "detail": str(exc)}
        available = bool(os.environ.get(CSRF_ENV))
        return {
            "available": available,
            "detail": "Local Antigravity service configured" if available else "Antigravity credential is empty",
        }

    @staticmethod
    def _run_state(value) -> str:
        mapping = {
            "RUN_STATE_RUNNING": "running",
            "RUN_STATE_IDLE": "idle",
            "RUN_STATE_CANCELLING": "cancelling",
        }
        if isinstance(value, str):
            return mapping.get(value, value.lower())
        return "idle"

    @classmethod
    def _session(cls, conversation, host_name):
        session_id = conversation.get("conversationId") or conversation.get("id")
        annotations = conversation.get("annotations") if isinstance(conversation.get("annotations"), dict) else {}
        state = conversation.get("state") if isinstance(conversation.get("state"), dict) else {}
        meta = conversation.get("metadata") if isinstance(conversation.get("metadata"), dict) else {}
        title = (
            annotations.get("title")
            or state.get("summary")
            or conversation.get("title")
            or conversation.get("summary")
            or session_id
        )
        raw_status = state.get("runState") or conversation.get("status")
        status = "archived" if annotations.get("archived") else cls._run_state(raw_status)
        updated_at = (
            state.get("updateTime")
            or conversation.get("updatedAt")
            or conversation.get("updated_at")
            or meta.get("createTime")
        )
        return AgentSession(
            session_id=session_id, host=host_name, adapter="antigravity",
            title=title,
            cwd=conversation.get("cwd") or conversation.get("workingDirectory") or "",
            status=status,
            updated_at=updated_at,
            metadata={
                key: value for key, value in {
                    "project_id": meta.get("projectId"),
                    "tags": annotations.get("tags") or meta.get("tags"),
                    "pinned": annotations.get("pinned"),
                    "starred": annotations.get("starred"),
                }.items() if value not in (None, [], False)
            },
        )

    def list_sessions(self, transport, host_name, limit=25) -> list:
        if not self.probe(transport)["available"]:
            return []
        page_size = min(max(1, limit), 100)
        result = self._call(transport, "ListConversations", {"pageSize": page_size, "includeArchived": False})
        return [
            self._session(item, host_name) for item in result.get("conversations", [])
            if isinstance(item, dict) and (item.get("conversationId") or item.get("id"))
        ][:limit]

    def peek(self, transport, host_name, session_id, tail=6) -> dict:
        result = self._call(transport, "GetConversation", {"conversationId": session_id})
        conversation = result.get("conversation", result)
        session = self._session({"conversationId": session_id, **conversation}, host_name)
        raw_turns = conversation.get("turns") or conversation.get("messages") or []
        if raw_turns:
            turns = raw_turns[-tail:] if tail else []
        else:
            state = conversation.get("state") if isinstance(conversation.get("state"), dict) else {}
            summary = state.get("summary") or conversation.get("summary") or session.title
            turns = (
                [{"type": "agent_summary", "timestamp": session.updated_at, "message": summary}]
                if tail and summary else []
            )
        return {"found": True, "session": session.to_dict(), "turns": turns}

    def dispatch(self, transport, host_name, prompt, cwd, policy, target_session=None) -> dict:
        if target_session is not None:
            return {"status": "failed", "error": {"code": "unsupported_session", "detail": "Antigravity dispatch starts new conversations"}}
        body = {
            "prompt": [{"text": guarded_prompt(transport, host_name, prompt, cwd, policy)}],
            "tags": ["polyphonia"],
        }
        project_id = os.environ.get("ANTIGRAVITY_PROJECT_ID")
        if project_id:
            body["projectId"] = project_id
        result = self._call(transport, "CreateConversation", body, timeout=policy.timeout_sec)
        conversation = result.get("conversation", result)
        session_id = conversation.get("conversationId") or conversation.get("id")
        if not session_id:
            raise ConversationError("Antigravity did not return a conversation ID")
        state = conversation.get("state") if isinstance(conversation.get("state"), dict) else {}
        summary = state.get("summary") or conversation.get("summary") or ""
        return {"status": "submitted", "conversation_id": session_id, "output": summary}
