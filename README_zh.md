# Polyphonia

本地多机 Coding Agent 控制台与 MCP 工具。

[English](README.md) | 简体中文

---

Polyphonia 用来统一查看、切换和调度分布在本机与 SSH 服务器上的各类 Coding Agent（`Codex`、`Antigravity`、`Claude Code`、`Kimi Code`、`QCoder`、`dsh`、`Gemini CLI`、`Pi`、`Hermes` 或自定义 CLI）。远端服务器无需安装守护进程，也不开放端口。

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/console-dark.png">
  <img alt="Polyphonia 本地控制台" src="docs/assets/console-light.png">
</picture>

## 核心功能

- **复用标准 SSH**：通过 `ssh -o BatchMode=yes` 连接实验室或个人多卡服务器，远端零常驻服务、零端口暴露。
- **沿用现有工具**：不改写你的 Agent 工具链，直接复用各自的登录态、沙箱与原生会话文件（Codex 走只读 `?mode=ro` SQLite 与 `rollout.jsonl`；Antigravity 走本机 `ConversationService`；其余 CLI 走无头参数）。
- **派单前自动校验**：发往目标主机前检查权限模式（默认只读）、实时 `nvidia-smi` 空闲 GPU 数量（禁用 / 允许 / 需空闲卡）以及目录白名单（远端按 `realpath` 校验），每次放行与拦截都记录到本地 SQLite。
- **网页控制台 + MCP**：既可以在浏览器打开 `http://127.0.0.1:7842` 直接操作，也可以通过 `polyphonia mcp` 接入 Antigravity、Codex 或 Claude Code，由主 Agent 统一调用。
- **极简依赖**：仅需 Python 3.11+ 标准库与 `PyYAML`。

## 架构概览

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture.zh.dark.svg">
  <img alt="Polyphonia 系统架构" src="docs/assets/architecture.zh.light.svg">
</picture>

详细的模块结构、REST API、MCP 工具与安全边界见 [docs/architecture.md](docs/architecture.md)。

## 快速体验演示模式

不需要提前配置 SSH 或 GPU 服务器，直接用内置演示数据体验完整界面、4 卡显存监控、只读会话查看和 GPU 策略拦截（不读写你的真实配置）：

```sh
python3 -m pip install -e .
polyphonia ui --demo
```

在浏览器打开 `http://127.0.0.1:7842`。

## 日常使用

```sh
# 启动本地控制台（无配置文件时默认启用本机与 9 个内置适配器）
polyphonia ui

# 命令行环境诊断与查看主机、GPU（含进程归属）与会话
polyphonia doctor
polyphonia hosts --probe
polyphonia gpus
polyphonia sessions

# 派单前先做策略预检（不真正执行、不写记录）
polyphonia dispatch \
  --host gpu-lab \
  --adapter codex \
  --cwd /srv/projects/eval-suite \
  --gpu-policy require_free \
  --min-free-gpus 2 \
  --dry-run \
  "Run evaluation sweep"

# 发起只读代码复核（强制只读 + 禁用 GPU）
polyphonia cross-review \
  --host local \
  --adapter codex \
  --cwd /path/to/repo \
  --question "检查并发锁、路径边界和缺失的测试。"

# 导出主 Agent 的 MCP 配置片段
polyphonia snippet antigravity
polyphonia snippet codex
polyphonia snippet claude
```

如需配置 SSH 服务器、代理地址、远端 `PATH` 或目录白名单，复制 [polyphonia.example.yaml](polyphonia.example.yaml) 到 `~/.config/polyphonia/config.yaml` 修改即可（也可通过 `POLYPHONIA_CONFIG` 指定路径）。

## 支持的适配器

| 适配器 | 驱动 | 会话发现与查看 | 调度方式 | 配置 |
| :--- | :--- | :--- | :--- | :--- |
| **Codex** | `codex` | 只读 `state_5.sqlite` + `rollout.jsonl` | `codex queue --resume` / `codex exec` | 内置 |
| **Antigravity** | `antigravity` | 本机 `ConversationService` RPC | `CreateConversation` | 内置 |
| **Claude Code** | `generic_cli` | — | `claude -p [--permission-mode plan]` | [claude-code.yaml](adapters/claude-code.yaml) |
| **Kimi Code** | `generic_cli` | — | `kimi --print [--plan]` | [kimi-code.yaml](adapters/kimi-code.yaml) |
| **QCoder** | `generic_cli` | — | `qcoder --approval-mode plan\|auto-edit` | [qcoder.yaml](adapters/qcoder.yaml) |
| **dsh** | `generic_cli` | — | `dsh --profile headless --permission-mode ...` | [dsh.yaml](adapters/dsh.yaml) |
| **Gemini CLI** | `generic_cli` | — | `gemini` | [gemini-cli.yaml](adapters/gemini-cli.yaml) |
| **Pi** | `generic_cli` | — | `pi` | [pi.yaml](adapters/pi.yaml) |
| **Hermes** | `generic_cli` | — | `hermes` | [hermes.yaml](adapters/hermes.yaml) |
| **自定义 CLI** | `generic_cli` | — | 在界面或 YAML 中随时添加 | `~/.config/polyphonia/config.yaml` |

## MCP 工具

`polyphonia mcp` 通过标准 stdio JSON-RPC（兼容换行与 `Content-Length` 两种帧格式）暴露 7 个工具：

`list_hosts_and_gpus` · `list_adapters` · `list_sessions` · `peek_session` · `dispatch_task` · `await_dispatch` · `cross_review`

## 离线测试

```sh
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## 许可证

MIT — 见 [LICENSE](LICENSE)。
