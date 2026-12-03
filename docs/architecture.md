# Polyphonia Architecture

Polyphonia is a local-first control plane for coordinating heterogeneous coding agents across a workstation and SSH-accessible GPU servers. It is designed around four constraints: **no remote daemon installation**, **minimal runtime dependencies** (Python 3.11+ standard library and `PyYAML`), **policy checks before dispatch**, and **dual human / agent interfaces** backed by the same hub.

## System Overview

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/architecture.en.dark.svg">
  <img alt="Polyphonia architecture" src="assets/architecture.en.light.svg">
</picture>

## Package Layout

```text
Polyphonia/
├── adapters/                 # Built-in declarative YAML CLI adapters
├── docs/                     # Architecture documentation and visual assets
├── polyphonia.example.yaml   # Annotated starter configuration
├── pyproject.toml            # Packaging metadata (Python >= 3.11, PyYAML)
├── src/polyphonia/
│   ├── models.py             # Configuration, GPU, session, policy, and dispatch models
│   ├── config.py             # Config discovery, validation, and atomic YAML persistence
│   ├── transport.py          # Local & SSH execution, base64 stdin Python bootstrap, nvidia-smi probe
│   ├── guardrails.py         # Sandbox mode, GPU availability, and repository scope enforcement
│   ├── store.py              # Local SQLite dispatch ledger (~/.local/share/polyphonia/ledger.sqlite)
│   ├── drivers/
│   │   ├── base.py           # Abstract AgentDriver interface
│   │   ├── codex.py          # Read-only SQLite + rollout peek + queue/exec driver
│   │   ├── antigravity.py    # Local Connect JSON ConversationService driver
│   │   └── generic_cli.py    # Declarative YAML adapter runner
│   ├── hub.py                # Shared orchestration facade (concurrent host probing & sessions)
│   ├── demo.py               # Isolated offline demo hub for `polyphonia ui --demo`
│   ├── mcp_server.py         # Pure-stdlib MCP JSON-RPC 2.0 stdio server
│   ├── a2a.py                # A2A Agent Card builder (/.well-known/agent-card.json)
│   ├── server.py             # Loopback HTTP REST API and static console server
│   ├── cli.py                # Command-line interface
│   └── web/                  # Zero-build static HTML/CSS/JS console
└── tests/                    # Offline unittest suite
```

## Transport & Observation Model

- **Zero remote daemons**: Remote hosts only need standard SSH access (`ssh -o BatchMode=yes`) and Python 3.8+ for lightweight read-only inspection snippets.
- **No shell prompt interpolation**: Untrusted prompt text never enters shell quoting. Prompts are delivered via `stdin` or base64-encoded JSON over `stdin` to a fixed Python bootstrap, and `-n` is added whenever no `stdin` payload is passed so remote commands never block waiting for input.
- **Non-blocking read-only observation**: Codex session discovery opens `~/.codex/state_5.sqlite` strictly via `file:<path>?mode=ro` URI mode and inspects `rollout-*.jsonl` backwards in fixed blocks so running daemons are never locked or slowed down.

## Policy Guardrails

Every dispatch passes `PolyphoniaHub.dispatch_task` before invoking any driver:

1. **Repository containment**: `cwd` is checked against both `host.allowed_repos` and optional `policy.repo_scope`. On SSH hosts, Polyphonia resolves `os.path.realpath` remotely to catch symlink escapes; when targeting an active Codex session, Polyphonia also verifies that the requested `cwd` matches the live session's working directory.
2. **GPU gate**: When `gpu_policy` is `require_free`, Polyphonia queries `nvidia-smi` live and rejects the dispatch if free GPUs (`used <= 1024 MiB` and `utilization <= 10%`) are fewer than `min_free_gpus`.
3. **Sandbox mode**: Defaults to `read_only` (`forbid` GPU). Native CLI read-only flags are applied where supported, and a structured guardrail header is prepended to prompts. `cross_review` forces `mode="read_only"` and `gpu_policy="forbid"` server-side.
4. **Audit trail**: Every attempt (`completed`, `queued`, `submitted`, `rejected`, `failed`, `aborted`) is persisted in the local SQLite ledger.

## Local Security Boundaries

- **Loopback HTTP**: `polyphonia ui` binds to `127.0.0.1` by default and validates `Host` and `Origin` headers to defend against DNS rebinding and cross-origin writes.
- **Credential isolation**: Polyphonia never reads `~/.codex/auth.json` contents (checking boolean existence only), strips `ANTIGRAVITY_CSRF_TOKEN` from child process environments, disables HTTP redirects on Antigravity RPCs, and redacts credentials from returned payloads and errors.

## Interfaces

### REST API (`127.0.0.1:7842`)

- `GET /api/health`, `GET /api/meta`, `GET /api/doctor`, `GET /api/overview`
- `GET/POST /api/hosts`, `DELETE /api/hosts/{name}`, `POST /api/hosts/{name}/probe`
- `GET/POST /api/adapters`, `DELETE /api/adapters/{name}`, `POST /api/adapters/{name}/toggle`
- `GET /api/sessions?host=&adapter=&limit=`
- `GET /api/sessions/{host}/{adapter}/{session_id}/peek?tail=6`
- `POST /api/dispatch`, `POST /api/cross-review` (both support `"dry_run": true`)
- `GET /api/dispatches`, `GET /api/dispatches/{dispatch_id}`
- `GET /api/snippets?client=antigravity|codex|claude`
- `GET /.well-known/agent-card.json`

### MCP Stdio (`polyphonia mcp`)

Supports both newline-delimited JSON-RPC and `Content-Length` framing over stdio:

- **Tools**: `list_hosts_and_gpus`, `list_adapters`, `list_sessions`, `peek_session`, `dispatch_task`, `await_dispatch`, `cross_review`
- **Resources**: `polyphonia://overview`, `polyphonia://hosts`, `polyphonia://adapters`, `polyphonia://agent-card`
