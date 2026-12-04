"""通过只读会话存储观察 Codex / Observe Codex through its read-only session store."""

import re
import time
from datetime import datetime, timezone

from ..models import AgentSession
from ..transport import CommandResult
from .base import AgentDriver, command_probe, dispatch_result, guarded_prompt

# 远端脚本须兼容 Python 3.8 / Remote scripts must remain Python 3.8 compatible.
INSPECT = r"""
import datetime
import json
import os
import pathlib
import sqlite3
import time

home = (pathlib.Path.home() / ".codex").resolve()
database = home / "state_5.sqlite"
index_file = home / "session_index.jsonl"
session_dirs = [home / "sessions", home / "archived_sessions"]
user_wrappers = ("<environment_context>", "<permissions instructions>", "<collaboration_mode>",
                 "<user_instructions>", "<AGENTS.md>", "<turn_aborted>")

def timestamp(value):
    if isinstance(value, (int, float)):
        return value / 1000 if value > 100000000000 else value
    if isinstance(value, str):
        try:
            return timestamp(float(value))
        except ValueError:
            try:
                date = datetime.datetime.fromisoformat(value.replace("Z", "+00:00"))
                if date.tzinfo is None:
                    date = date.replace(tzinfo=datetime.timezone.utc)
                return date.timestamp()
            except ValueError:
                return None
    return None

def iso(value):
    return datetime.datetime.fromtimestamp(value, datetime.timezone.utc).isoformat() if value is not None else None

def parent_id(source):
    if not isinstance(source, str) or not source.lstrip().startswith("{"):
        return None
    try:
        root = json.loads(source)
    except (ValueError, RecursionError):
        return None
    pending = [root] if isinstance(root, dict) else []
    while pending:
        node = pending.pop()
        if isinstance(node, dict):
            parent = node.get("parent_thread_id")
            if isinstance(parent, str) and parent.strip():
                return parent.strip()
            pending.extend(node.values())
        elif isinstance(node, list):
            pending.extend(node)
    return None

def codex_source(source):
    if source in ("vscode", "desktop", "app"):
        return "app"
    if source in ("exec", "cli"):
        return "cli"
    return source or ""

def is_guardian(source):
    if not isinstance(source, str) or "guardian" not in source.lower():
        return False
    if parent_id(source) is None:
        return True
    subagent = json.loads(source).get("subagent")
    return isinstance(subagent, dict) and subagent.get("other") == "guardian"

def rows(session_id=None, limit=None, database_ids=None):
    if not database.is_file() or database.is_symlink():
        return []
    # URI 对路径编码，确保只读模式不能被路径字符覆盖 / Encode the path to preserve SQLite read-only mode.
    db = sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=2)
    db.row_factory = sqlite3.Row
    try:
        columns = {row[1] for row in db.execute("PRAGMA table_info(threads)")}
        id_column = next((key for key in ("id", "thread_id", "session_id") if key in columns), None)
        if not id_column:
            return []
        keys = ("rollout_path", "cwd", "title", "first_user_message", "updated_at", "updated_at_ms",
                "source", "agent_nickname", "agent_role", "archived")
        selected = [id_column + " AS session_id"] + [key for key in keys if key in columns]
        query = "SELECT " + ", ".join(selected) + " FROM threads"
        if session_id is not None:
            return [dict(row) for row in db.execute(query + " WHERE " + id_column + " = ?", (session_id,))]
        where = " WHERE COALESCE(archived, 0) = 0" if "archived" in columns else " WHERE 1"
        order = [key + " DESC" for key in ("updated_at_ms", "updated_at") if key in columns]
        order.append(id_column)
        root_order = list(order)
        if "source" in columns:
            db.create_function("parent_id", 1, parent_id)
            db.create_function("is_guardian", 1, is_guardian)
            db.create_function("codex_source", 1, codex_source)
            where += " AND NOT is_guardian(source)"
            root_order.insert(0, "(codex_source(source) = 'app') DESC")
        roots = query + where
        if "source" in columns:
            roots += " AND parent_id(source) IS NULL"
        recent = " ORDER BY " + ", ".join(root_order) + " LIMIT ?"
        result = [dict(row) for row in db.execute(roots + recent, (limit,))]
        if database_ids is not None and sum(1 for row in result if valid_id(row["session_id"])) < limit:
            database_ids.update(row[0] for row in db.execute(
                "SELECT " + id_column + " FROM threads"
            ))
        if "source" in columns:
            selected_ids = {row["session_id"] for row in result}
            db.create_function("selected_parent", 1, lambda key: key in selected_ids)
            children = query + where + " AND parent_id(source) IS NOT NULL"
            children += " ORDER BY selected_parent(parent_id(source)) DESC, " + ", ".join(order) + " LIMIT ?"
            result.extend(dict(row) for row in db.execute(children, (limit,)))
        return result
    finally:
        db.close()

def candidate(path):
    if path:
        path = home / path
        resolved = path.resolve()
        # 仅允许会话目录内的 rollout 文件 / Only allow rollout files contained in the session directories.
        if resolved.match("rollout-*.jsonl") and any(root in resolved.parents for root in session_dirs):
            if resolved.is_file():
                return resolved
    return None

def rollout(session_id, row):
    direct = candidate(row.get("rollout_path"))
    if direct is not None:
        return direct
    for root in session_dirs:
        for path in root.glob("**/rollout-*-" + session_id + ".jsonl"):
            found = candidate(path)
            if found is not None:
                return found
    return None

def jsonlines(path):
    with path.open(encoding="utf-8", errors="replace") as stream:
        for line in stream:
            event = decode_line(line)
            if event is not None:
                yield event

def decode_line(line):
    try:
        event = json.loads(line)
    except ValueError:
        # 写入中的最后一行可能不完整 / The last line can be incomplete during a write.
        return None
    return event if isinstance(event, dict) else None

def newest_lines(path):
    # 从文件尾分块读取，避免轮询时反复扫描历史 / Read from the end in blocks to avoid rescanning history.
    with path.open("rb") as stream:
        offset = stream.seek(0, os.SEEK_END)
        carry = b""
        while offset:
            length = min(offset, 65536)
            offset -= length
            stream.seek(offset)
            carry, *lines = (stream.read(length) + carry).split(b"\n")
            yield from reversed(lines)
        if carry:
            yield carry

def valid_id(key):
    return isinstance(key, str) and key and all(
        c.isascii() and (c.isalnum() or c in "_-") for c in key
    )

def latest_lifecycle(path):
    # 从尾部找到最近的回合边界后立即返回 / Stop at the newest turn boundary.
    for line in newest_lines(path):
        row = decode_line(line)
        if row is None or row.get("type") != "event_msg":
            continue
        payload = row.get("payload")
        if isinstance(payload, dict) and payload.get("type") in ("task_started", "task_complete", "turn_aborted"):
            return payload["type"]
    return None

def session_info(session_id, row, names):
    path = rollout(session_id, row)
    mtime = None
    if path:
        try:
            mtime = path.stat().st_mtime
        except FileNotFoundError:
            path = None
    if row.get("archived") or (path and session_dirs[1] in path.parents):
        status = "archived"
    else:
        try:
            lifecycle = latest_lifecycle(path) if path else None
        except FileNotFoundError:
            # 扫描前文件可能已被归档 / The rollout may have moved before scanning.
            lifecycle = path = mtime = None
        age = time.time() - mtime if mtime is not None else float("inf")
        if lifecycle == "task_started":
            running = True
        elif lifecycle in ("task_complete", "turn_aborted"):
            running = age < 10
        else:
            # 桌面端可在回合结束后保留写锁 / Desktop can retain a writer lock after a turn ends.
            lock_dir = home / "thread-writer-locks"
            running = age < 30 or any(lock.exists() for lock in (
                lock_dir / session_id, lock_dir / (session_id + ".lock"), lock_dir / (session_id + ".json"),
            ))
        status = "running" if running else "idle"
    info = names.get(session_id, {})
    updated = [
        stamp for stamp in (timestamp(row.get("updated_at_ms")), timestamp(row.get("updated_at")),
                            timestamp(info.get("updated_at")), mtime) if stamp is not None
    ]
    parent = parent_id(row.get("source"))
    nickname = (row.get("agent_nickname") or "").strip()
    role = (row.get("agent_role") or "").strip()
    source = "subagent" if parent else codex_source(row.get("source"))
    metadata = {"codex_source": source, "in_codex_app": source == "app"}
    if parent:
        metadata.update(is_subagent=True, parent_session_id=parent)
        if nickname:
            metadata["agent_nickname"] = nickname
        if role:
            metadata["agent_role"] = role
    titles = (info.get("thread_name"), info.get("title"), row.get("title"), nickname, row.get("first_user_message"))
    raw_title = next((title for title in titles if isinstance(title, str) and title.strip()), session_id)
    first_line = next((part.strip() for part in str(raw_title).splitlines() if part.strip()), session_id)
    compact_title = first_line if len(first_line) <= 140 else first_line[:139] + "…"
    return {
        "session_id": session_id, "title": compact_title,
        "cwd": row.get("cwd") or "", "status": status, "updated_at": iso(max(updated) if updated else None),
        "rollout_path": str(path) if path else None, "metadata": metadata,
    }

def conversation_turn(event_type, data):
    kind = data.get("type")
    if event_type == "event_msg" and kind in ("user_message", "agent_message"):
        body = data.get("message") or data.get("last_agent_message") or data.get("reason")
    elif event_type == "response_item" and kind == "message":
        role = data.get("role")
        content = data.get("content")
        if role not in ("user", "assistant") or not isinstance(content, list):
            return None
        kind = "user_message" if role == "user" else "agent_message"
        text_type = "input_text" if role == "user" else "output_text"
        body = "\n".join(
            item["text"] for item in content
            if isinstance(item, dict) and item.get("type") in (text_type, "text")
            and isinstance(item.get("text"), str) and item["text"].strip()
        )
    else:
        return None
    if not isinstance(body, str) or not body.strip():
        return None
    if kind == "user_message" and body.lstrip().startswith(user_wrappers):
        return None
    return kind, body

def recent_events(path, limit, after=None, terminal_only=False):
    events = []
    previous_turn = None
    if path is None or limit == 0:
        return events
    for line in newest_lines(path):
        row = decode_line(line)
        if row is None:
            continue
        stamp = timestamp(row.get("timestamp"))
        if after is not None and stamp is not None and stamp <= after:
            break
        data = row.get("payload")
        if not isinstance(data, dict) or (after is not None and stamp is None):
            continue
        if terminal_only:
            kind = data.get("type")
            if row.get("type") != "event_msg" or kind not in ("task_complete", "turn_aborted"):
                continue
            body = str(data.get("message") or data.get("last_agent_message") or data.get("reason") or "")
        else:
            turn = conversation_turn(row.get("type"), data)
            if turn is None or turn == previous_turn:
                continue
            previous_turn = turn
            kind, body = turn
        event = {
            "type": kind, "timestamp": row.get("timestamp"), "turn_id": data.get("turn_id"),
            "message": body if len(body) <= 4000 else body[:3999] + "…",
        }
        # 取队列提交后的首个结束事件 / Use the first completion event after submission.
        if terminal_only:
            events = [event]
        else:
            events.append(event)
            if len(events) == limit:
                break
    return list(reversed(events))

def main():
    action = PAYLOAD["action"]
    if action == "auth":
        return {"authenticated": (home / "auth.json").is_file()}
    session_id = PAYLOAD.get("session_id")
    if action == "await":
        row = next(iter(rows(session_id)), {})
        events = recent_events(rollout(session_id, row), 1, timestamp(PAYLOAD["after_ts"]), True)
        return events[0] if events else None
    names = {}
    if index_file.is_file() and not index_file.is_symlink():
        for info in jsonlines(index_file):
            key = info.get("id") or info.get("thread_id") or info.get("session_id")
            if isinstance(key, str):
                names[key] = info
    if action == "list":
        limit = PAYLOAD["limit"]
        database_ids = set()
        entries = [
            session_info(row["session_id"], row, names)
            for row in rows(limit=limit, database_ids=database_ids) if valid_id(row["session_id"])
        ]
        remaining = limit - sum(not entry["metadata"].get("is_subagent") for entry in entries)
        if remaining > 0:
            extra = sorted(
                names.items(), key=lambda pair: timestamp(pair[1].get("updated_at")) or 0, reverse=True,
            )
            for key, info in extra:
                if key not in database_ids and valid_id(key) and not is_guardian(info.get("source")):
                    entries.append(session_info(key, info, names))
                    remaining -= 1
                    if remaining == 0:
                        break
        entries.sort(key=lambda entry: entry["updated_at"] or "", reverse=True)
        return sorted(entries, key=lambda entry: (
            bool(entry["metadata"].get("is_subagent")), not entry["metadata"]["in_codex_app"],
        ))
    row = next(iter(rows(session_id)), {})
    info = session_info(session_id, row, names)
    path = pathlib.Path(info["rollout_path"]) if info["rollout_path"] else None
    if path and not info["cwd"]:
        with path.open(encoding="utf-8", errors="replace") as stream:
            try:
                first = json.loads(stream.readline())
            except ValueError:
                first = {}
        if isinstance(first, dict) and first.get("type") == "session_meta":
            meta = first.get("payload") or {}
            if isinstance(meta, dict):
                info["cwd"] = meta.get("cwd") or ""
    return {"found": bool(row or path or session_id in names), "session": info,
            "turns": recent_events(path, PAYLOAD["tail"])}

print(json.dumps(main()))
"""

QUEUE = """
import json
import subprocess

try:
    result = subprocess.run(
        ["codex", "queue", "--thread", PAYLOAD["thread_id"], "--resume", "--message", PAYLOAD["prompt"]],
        stdin=subprocess.DEVNULL, cwd=PAYLOAD["cwd"], capture_output=True,
        encoding="utf-8", errors="replace", timeout=PAYLOAD["timeout"],
    )
    receipt = {"returncode": result.returncode, "stdout": result.stdout, "stderr": result.stderr}
except FileNotFoundError:
    receipt = {"returncode": 127, "stdout": "", "stderr": "Codex or its working directory was not found"}
except subprocess.TimeoutExpired:
    receipt = {"returncode": 124, "stdout": "", "stderr": "Codex queue timed out"}
print(json.dumps(receipt))
"""


def check_session_id(session_id: str) -> None:
    if not isinstance(session_id, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,127}", session_id):
        raise ValueError("Invalid Codex session ID")


class CodexDriver(AgentDriver):
    """Codex 会话发现、观察与调度 / Codex session discovery, observation, and dispatch."""

    requires_session_cwd = True

    def probe(self, transport) -> dict:
        report = command_probe(transport, "codex", ["--version"])
        report.update(transport.run_python(INSPECT, {"action": "auth"}))
        return report

    def list_sessions(self, transport, host_name, limit=25) -> list:
        rows = transport.run_python(INSPECT, {"action": "list", "limit": limit})
        return [AgentSession(host=host_name, adapter="codex", **row) for row in rows]

    def peek(self, transport, host_name, session_id, tail=6) -> dict:
        check_session_id(session_id)
        result = transport.run_python(INSPECT, {"action": "peek", "session_id": session_id, "tail": tail})
        result["session"].update(host=host_name, adapter="codex")
        return result

    def dispatch(self, transport, host_name, prompt, cwd, policy, target_session=None) -> dict:
        prompt = guarded_prompt(transport, host_name, prompt, cwd, policy)
        if target_session is not None:
            check_session_id(target_session)
            data = transport.run_python(
                QUEUE, {"thread_id": target_session, "prompt": prompt, "cwd": cwd, "timeout": policy.timeout_sec},
                timeout=policy.timeout_sec + 3,
            )
            return dispatch_result(CommandResult(**data, duration_ms=0), "queued", thread_id=target_session)
        sandbox = "read-only" if policy.mode == "read_only" else "workspace-write"
        result = transport.run(
            ["codex", "--no-daemon", "exec", "-s", sandbox, "-C", cwd, "-"],
            stdin_bytes=prompt.encode("utf-8"), timeout=policy.timeout_sec,
        )
        return dispatch_result(result)

    def await_turn(self, transport, session_id, after_ts=None, timeout_sec=120, poll_interval=2.0) -> dict:
        check_session_id(session_id)
        if after_ts is None:
            after_ts = datetime.now(timezone.utc).isoformat()
        if isinstance(after_ts, datetime):
            after_ts = after_ts.isoformat()
        deadline = time.monotonic() + timeout_sec
        while (remaining := deadline - time.monotonic()) > 0:
            event = transport.run_python(
                INSPECT, {"action": "await", "session_id": session_id, "after_ts": after_ts},
                timeout=min(20, remaining),
            )
            if event:
                status = "completed" if event["type"] == "task_complete" else "aborted"
                return {"status": status, "event": event, "output": event["message"]}
            time.sleep(min(max(0, deadline - time.monotonic()), poll_interval))
        return {"status": "queued", "timed_out": True, "thread_id": session_id}
