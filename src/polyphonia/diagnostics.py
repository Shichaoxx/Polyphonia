"""只读环境诊断 / Read-only environment diagnostics."""

import json
import os
import re
import tomllib
from pathlib import Path

# 配置扫描只保留键与表头，字符串值不进入解析结果 / Preserve keys and table headers while discarding string values.
JSON_STRING = re.compile(rb'"(?:\\.|[^"\\])*"')
TOML_TOKEN = re.compile(
    rb"""\#[^\n]*|^[ \t]*\[+[^\n#]*?\]+(?=[ \t]*(?:\#|$))|"""
    rb'"""(?:\\.|(?!""")[^\\])*"""|' + b"'''[\\s\\S]*?'''|" +
    rb'"(?:\\.|[^"\\])*"|' + rb"'[^'\n]*'",
    re.MULTILINE | re.DOTALL,
)


def registered(path: Path, client: str) -> bool:
    try:
        if path.resolve().name == "auth.json" or not path.is_file():
            return False
        source = path.read_bytes()
        if client == "antigravity":
            def json_key(match):
                return match.group() if re.compile(rb"\s*:").match(source, match.end()) else b'""'
            config = json.loads(JSON_STRING.sub(json_key, source))
            servers = config.get("mcpServers")
        else:
            def toml_key(match):
                if match.group().lstrip().startswith(b"["):
                    return match.group()
                if match.group().startswith(b"#"):
                    return b""
                if re.compile(rb"[ \t]*[.=]").match(source, match.end()):
                    return match.group()
                return b'""'
            config = tomllib.loads(TOML_TOKEN.sub(toml_key, source).decode("utf-8"))
            servers = config.get("mcp_servers")
        return isinstance(servers, dict) and isinstance(servers.get("polyphonia"), dict)
    except (OSError, ValueError, AttributeError, RecursionError):
        return False


def mcp_clients(home: Path) -> dict:
    paths = {"antigravity": home / ".gemini/config/mcp_config.json", "codex": home / ".codex/config.toml"}
    return {name: {"path": str(path), "registered": registered(path, name)} for name, path in paths.items()}


def ledger_writable(path: Path) -> bool:
    # 使用文件权限预检，避免创建数据库或写入探针 / Check permissions without creating a database or writing a probe.
    parent = path.parent
    while not parent.exists() and parent != parent.parent:
        parent = parent.parent
    return (parent.is_dir() and os.access(parent, os.W_OK | os.X_OK)
            and (not path.exists() or (path.is_file() and os.access(path, os.W_OK))))
