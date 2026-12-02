# Polyphonia Architecture & Milestone 1 Contract

> **Polyphonia（复调协奏）** — 面向本地与多台 SSH 服务器的异构 Coding Agent 协同控制面（本地控制台 UI + MCP / A2A 插件）。

## 1. Core Positioning

1. **Zero-Daemon SSH Multi-Host**: Never require installing custom remote daemons or opening public ports on shared lab/GPU servers. Reuse standard `ssh -n` + remote native tool stores/CLIs.
2. **Heterogeneous Coding Agent Fleet**: Support both **deep live-session drivers** (`codex`, `antigravity`, `claude-code`) and **declarative YAML CLI adapters** (`kimi-code`, `qcoder`, `dsh`, `pi`, `hermes`, `opencode`, `gemini-cli`, or any custom CLI).
3. **Policy-First Guardrails**: Every cross-agent dispatch carries an explicit machine-checked `DispatchPolicy` (`mode`: `read_only` | `write`, `gpu_policy`: `forbid` | `allow` | `require_free`, `min_free_gpus`, `repo_scope`, `timeout_sec`).
4. **Dual Surface (CC-Switch Style)**:
   - **Agent Surface**: Spec-compliant **MCP Server over stdio** (`polyphonia mcp`) + **A2A Agent Card JSON** (`/.well-known/agent-card.json`) so a primary agent (Antigravity, Claude Code, Codex) can orchestrate all peers.
   - **Human Surface**: Local HTTP API + humanist light/dark Web Console (`polyphonia ui`, `http://127.0.0.1:7842`) to manage hosts/adapters, monitor GPUs, peek live sessions, dispatch guarded tasks, and copy MCP install snippets.

## 2. Exact Package Layout & Responsibilities

```text
Polyphonia/
├── pyproject.toml                   # Python 3.11+, runtime dep: PyYAML only; entry point `polyphonia`
├── polyphonia.example.yaml          # Public example config (hosts + adapters + default policies)
├── adapters/                        # Built-in declarative YAML adapters (kimi-code, qcoder, dsh, claude-code, gemini-cli, pi, hermes)
├── src/polyphonia/
│   ├── __init__.py
│   ├── models.py                    # Dataclasses: HostConfig, GpuInfo, AdapterSpec, AgentSession, DispatchPolicy, DispatchRecord
│   ├── config.py                    # Load/save YAML config (~/.config/polyphonia/config.yaml or POLYPHONIA_CONFIG) + load built-in adapters
│   ├── transport.py                 # Safe LocalTransport & SshTransport: ALWAYS `ssh -n -o BatchMode=yes`, pass payloads via stdin/base64 (ZERO shell injection / backtick expansion / stdin hang), nvidia-smi GPU probe
│   ├── guardrails.py                # Validate policy (repo_scope, gpu availability check, read-only enforcement) & format structured guardrail header
│   ├── store.py                     # Lightweight local SQLite ledger (~/.local/share/polyphonia/ledger.sqlite) for dispatch receipts & audit history
│   ├── drivers/
│   │   ├── __init__.py
│   │   ├── base.py                  # Abstract AgentDriver: probe(), list_sessions(), peek(), dispatch(), await_turn()
│   │   ├── codex.py                 # Deep Codex driver: read-only SQLite discovery (~/.codex/state_5.sqlite + session_index.jsonl + thread-writer-locks), rollout.jsonl peek/wait, safe `codex queue --thread ... --resume` & `codex --no-daemon exec --ephemeral`
│   │   ├── antigravity.py           # Deep Antigravity driver: official ConversationService HTTP+JSON (`ListConversations`, `GetConversation`, `CreateConversation`) via ANTIGRAVITY_LS_ADDRESS + ANTIGRAVITY_CSRF_TOKEN
│   │   └── generic_cli.py           # Declarative YAML adapter runner for claude-code, kimi-code, qcoder, dsh, pi, hermes, gemini-cli, custom tools
│   ├── hub.py                       # PolyphoniaHub facade: aggregates hosts, GPUs, adapters, sessions, guarded dispatch, await_turn, cross_review, MCP client config export
│   ├── mcp_server.py                # Zero-dependency MCP JSON-RPC 2.0 stdio server (`initialize`, `tools/list`, `tools/call`, `resources/list`, `resources/read`)
│   ├── a2a.py                       # A2A Agent Card (`/.well-known/agent-card.json`) builder mapping registered hosts/adapters to skills
│   ├── server.py                    # Local stdlib ThreadingHTTPServer exposing REST JSON API + A2A card + serving `src/polyphonia/web/`
│   ├── cli.py                       # CLI: `polyphonia hosts|gpus|adapters|sessions|peek|dispatch|mcp|ui|snippet`
│   └── web/                         # Frontend UI assets (minimal stub in Milestone 1; polished separately in Milestone 2)
└── tests/                           # 100% offline unittest suite (mocked SSH/SQLite/rollout/MCP stdio/HTTP API)
```

## 3. Hard Technical Invariants (Must Enforce)

1. **Zero Shell Injection & Zero Stdin Hang**:
   - Every SSH call MUST pass `-n -o BatchMode=yes -o ConnectTimeout=<timeout>` when no stdin payload is needed, OR pass payload strictly via `subprocess.run(..., input=payload_bytes)` to a fixed non-interpolated remote command (`python3 -` or `codex queue --thread ... --message "$(cat)"` / base64 decode). NEVER interpolate user prompt text into double-quoted bash strings.
   - Always close stdin (`stdin=subprocess.DEVNULL` or explicit EOF) when running `codex exec` or remote CLIs so they never block on `"Reading additional input from stdin..."`.
2. **Read-Only Inspection Guarantee**:
   - Inspecting remote SQLite (`~/.codex/state_5.sqlite`) MUST use `file:<path>?mode=ro` URI mode so live Codex daemons are never locked or mutated.
   - Never read or log `auth.json`, SSH private keys, or API tokens.
3. **Policy Gate Before Execution**:
   - If `policy.gpu_policy == "require_free"`, probe `nvidia-smi` first and refuse dispatch cleanly with a structured error if free GPU count < `min_free_gpus`.
   - If `policy.repo_scope` is set and `cwd` is outside allowed roots, refuse dispatch cleanly before invoking any driver.
   - If `policy.mode == "read_only"`, pass driver read-only sandbox flags (`-s read-only` for `codex exec`) AND prepend explicit read-only guardrail block for live-session `codex queue`.
4. **REST API Contract (for Milestone 2 Humanist Frontend)**:
   - `GET /api/health` → `{ok, version}`
   - `GET /api/overview` → `{hosts, adapters, sessions, recent_dispatches}`
   - `GET /api/hosts` & `POST /api/hosts` & `DELETE /api/hosts/{name}` & `POST /api/hosts/{name}/probe`
   - `GET /api/adapters` & `POST /api/adapters/{name}/toggle` & `POST /api/adapters` (add custom YAML/JSON CLI adapter)
   - `GET /api/sessions?host=&adapter=`
   - `GET /api/sessions/{host}/{adapter}/{session_id}/peek?tail=6`
   - `POST /api/dispatch` (JSON body: `host`, `adapter`, `target_session` optional, `cwd`, `prompt`, `policy`, `wait`)
   - `GET /api/dispatches` & `GET /api/dispatches/{dispatch_id}`
   - `GET /api/snippets?client=antigravity|codex|claude` → ready-to-paste MCP config JSON/TOML
   - `GET /.well-known/agent-card.json` → standard A2A Agent Card
   - Bind strictly to `127.0.0.1` by default (never `0.0.0.0` unless explicit flag).
5. **MCP Tools Contract (`polyphonia mcp`)**:
   - `list_hosts_and_gpus`
   - `list_adapters`
   - `list_sessions`
   - `peek_session`
   - `dispatch_task`
   - `await_dispatch`
   - `cross_review` (structured wrapper that dispatches a read-only independent review to a second agent/model)
6. **Code Style**:
   - Bilingual Chinese-first comments (`中文 / English`) on modules and key helpers.
   - Clean dataclasses, type hints, zero silent exception swallowing, 100% offline tests passing via `python3 -m unittest discover -s tests -v`.
