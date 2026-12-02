# Polyphonia · 复调协奏

> **A local-first, zero-daemon control plane for orchestrating heterogeneous coding agents across your workstation and SSH GPU servers.**
>
> **面向本机与多台 SSH 服务器的异构 Coding Agent 协同控制面（本地人文控制台 UI + MCP / A2A 插件）。**

*Polyphonia* (复调) is the baroque musical art of independent voices moving together in disciplined counterpoint. Modern AI coding workflows look remarkably similar: your primary interactive agent (Antigravity, Claude Code, Codex) works alongside heterogeneous peers (`codex`, `claude-code`, `kimi-code`, `qcoder`, `dsh`, `gemini-cli`, `pi`, `hermes`, or custom CLIs) running on both your laptop and remote multi-GPU lab servers.

Polyphonia gives those voices a single **policy-guarded, zero-remote-daemon** local control plane — usable directly by humans through a calm CC-Switch-style console UI, or plugged directly into your primary agent via standard **MCP (stdio)** and **A2A Agent Card**.

---

## Why Polyphonia? / 为什么做 Polyphonia？

1. **Zero-Daemon SSH Multi-Host（零远端守护进程）**：Shared lab and GPU servers rarely allow custom background daemons or open ports. Polyphonia reuses standard `ssh -o BatchMode=yes` and each tool's native local store (strictly read-only SQLite `?mode=ro` + `rollout.jsonl` tailing).
2. **Heterogeneous Coding Agent Fleet（异构声部协同）**：Combines **deep live-session drivers** (`codex`, `antigravity`) with **declarative YAML CLI adapters** (`claude-code`, `kimi-code`, `qcoder`, `dsh`, `gemini-cli`, `pi`, `hermes`) plus one-click custom CLI registration.
3. **Policy-First Guardrails（先门禁、后调度）**：Every cross-agent dispatch passes machine-checked gates before touching a host:
   - `mode`: `read_only` (default) vs `write`
   - `gpu_policy`: `forbid` (default) | `allow` | `require_free` (live `nvidia-smi` check + `min_free_gpus`)
   - `repo_scope` & `allowed_repos`: normalized path containment + remote `os.path.realpath` symlink-escape check + live Codex session `cwd` verification
   - Zero shell interpolation: prompts travel strictly via stdin or base64-framed Python payloads (`ssh -n` whenever no stdin is sent, preventing stdin hangs and backtick/quote injection).
4. **Dual Surface（人类控制台 + 主 Agent 插件双形态）**：
   - **Human Surface (`polyphonia ui`)**: Warm paper/charcoal local Web Console (`http://127.0.0.1:7842`) with host/GPU telemetry bars, CC-Switch voice toggles, read-only session peek, guarded dispatch / cross-model review composer, SQLite audit ledger, and one-click MCP config snippets.
   - **Agent Surface (`polyphonia mcp` & `/.well-known/agent-card.json`)**: Pure-stdlib MCP JSON-RPC 2.0 server (both newline-delimited and `Content-Length` framed) exposing 7 policy-checked tools + standard A2A discovery card.
5. **Near-Zero Dependencies（极简依赖）**：Python 3.11+ standard library + `PyYAML` only. No Node build step, no Docker, no cloud account.

---

## Quick Start / 快速上手

```zsh
# 1. Install editable or wheel (Python >= 3.11, only PyYAML required)
python3 -m pip install -e .

# 2. Launch the local humanist Web Console (loopback 127.0.0.1:7842)
polyphonia ui

# 3. Inspect adapters, hosts, GPUs, and live sessions from CLI
polyphonia adapters
polyphonia hosts --probe
polyphonia gpus
polyphonia sessions

# 4. Run a read-only cross-model review on a repository
polyphonia cross-review --host local --adapter codex --cwd /path/to/repo \
  --question "Check concurrency edge cases and missing tests."

# 5. Export ready-to-paste MCP config for your primary agent
polyphonia snippet antigravity
polyphonia snippet codex
polyphonia snippet claude

# 6. Inspect the A2A Agent Card
polyphonia card
```

With no config file present, Polyphonia starts zero-config with the `local` host and all 9 built-in voices. To add SSH GPU hosts, proxies, or repository allowlists, copy [polyphonia.example.yaml](polyphonia.example.yaml) to `~/.config/polyphonia/config.yaml` (or pass `--config` / `POLYPHONIA_CONFIG`).

---

## Supported Agent Voices / 支持的异构声部

| Voice | Driver | Discovery / Peek | Dispatch Channel | Built-in Spec |
| :--- | :--- | :--- | :--- | :--- |
| **Codex** | `codex` (Deep) | Read-only `state_5.sqlite` + `session_index.jsonl` + `rollout.jsonl` | Live `codex queue --resume` or ephemeral `codex exec` | Built-in |
| **Antigravity** | `antigravity` (Deep) | Local `ConversationService` Connect JSON RPC | `CreateConversation` (loopback-only, token redacted) | Built-in |
| **Claude Code** | `generic_cli` | — | `claude -p [--permission-mode plan]` | [claude-code.yaml](adapters/claude-code.yaml) |
| **Kimi Code** | `generic_cli` | — | `kimi --print [--plan]` | [kimi-code.yaml](adapters/kimi-code.yaml) |
| **QCoder** | `generic_cli` | — | `qcoder --approval-mode plan\|auto-edit` | [qcoder.yaml](adapters/qcoder.yaml) |
| **dsh** | `generic_cli` | — | `dsh --profile headless --permission-mode ...` | [dsh.yaml](adapters/dsh.yaml) |
| **Gemini CLI** | `generic_cli` | — | `gemini` | [gemini-cli.yaml](adapters/gemini-cli.yaml) |
| **Pi** | `generic_cli` | — | `pi` | [pi.yaml](adapters/pi.yaml) |
| **Hermes** | `generic_cli` | — | `hermes` | [hermes.yaml](adapters/hermes.yaml) |
| **Custom CLIs** | `generic_cli` | — | Add any headless CLI via UI or YAML | `~/.config/polyphonia/config.yaml` |

---

## MCP Tools & REST API / 协议与接口

- **MCP stdio server (`polyphonia mcp`)**:
  - Tools: `list_hosts_and_gpus`, `list_adapters`, `list_sessions`, `peek_session`, `dispatch_task`, `await_dispatch`, `cross_review`
  - Resources: `polyphonia://overview`, `polyphonia://hosts`, `polyphonia://adapters`, `polyphonia://agent-card`
- **Local Loopback REST API (`127.0.0.1:7842`)**:
  - `GET /api/health`, `GET /api/meta`, `GET /api/overview`
  - `GET/POST/DELETE /api/hosts`, `POST /api/hosts/{name}/probe`
  - `GET/POST /api/adapters`, `POST /api/adapters/{name}/toggle`
  - `GET /api/sessions`, `GET /api/sessions/{host}/{adapter}/{id}/peek`
  - `POST /api/dispatch`, `POST /api/cross-review`, `GET /api/dispatches`
  - `GET /api/snippets?client=antigravity|codex|claude`, `GET /.well-known/agent-card.json`

See [DESIGN.md](DESIGN.md) for the complete architecture contract and security invariants.

---

## Security Boundaries / 安全边界

- **Loopback & DNS-Rebinding Defense**: HTTP server binds to `127.0.0.1` by default and validates `Host` and `Origin` headers.
- **Credential Isolation**: Never reads `~/.codex/auth.json` contents (checks boolean existence only), strips `ANTIGRAVITY_CSRF_TOKEN` from child process environments, blocks redirects on Antigravity RPCs, and redacts tokens from returned JSON and error strings.
- **Path & Shell Safety**: Rejects SSH option injection, verifies `os.path.realpath` remotely against `allowed_repos` and `repo_scope`, and never interpolates untrusted prompt strings into shell commands.

---

## Offline Test Suite / 离线验证

```zsh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

All tests run 100% offline with zero external network or real SSH dependencies.

## License

MIT — see [LICENSE](LICENSE).
