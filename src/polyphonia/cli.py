"""命令行入口 / Command line entry point."""

import argparse
import json
import sys
from pathlib import Path

import yaml

from .a2a import build_agent_card
from .demo import create_demo_hub
from .hub import PolyphoniaHub
from .mcp_server import McpStdioServer
from .server import create_server


def _policy_options(parser):
    parser.add_argument("--mode", choices=("read_only", "write"))
    parser.add_argument("--gpu-policy", choices=("forbid", "allow", "require_free"))
    parser.add_argument("--min-free-gpus", type=int)
    parser.add_argument("--repo-scope", action="append")
    parser.add_argument("--timeout-sec", type=int)


def _parser():
    # 共享全局参数，允许放在子命令之前或之后 / Share global flags before and after subcommands.
    common = argparse.ArgumentParser(add_help=False, argument_default=argparse.SUPPRESS)
    common.add_argument("--config", help="Path to a YAML config file")
    common.add_argument("--json", action="store_true", help="Emit JSON")
    parser = argparse.ArgumentParser(prog="polyphonia", parents=[common])
    commands = parser.add_subparsers(dest="command", required=True)

    commands.add_parser("doctor", parents=[common], help="Check host, ledger, and MCP setup")
    hosts = commands.add_parser("hosts", parents=[common], help="List configured hosts")
    hosts.add_argument("--probe", action="store_true")
    gpus = commands.add_parser("gpus", parents=[common], help="Check GPU availability")
    gpus.add_argument("--host")
    commands.add_parser("adapters", parents=[common], help="List adapters")
    sessions = commands.add_parser("sessions", parents=[common], help="List recent sessions")
    sessions.add_argument("--host")
    sessions.add_argument("--adapter")
    sessions.add_argument("--limit", type=int, default=25)
    peek = commands.add_parser("peek", parents=[common], help="Read a session's recent turns")
    peek.add_argument("host")
    peek.add_argument("adapter")
    peek.add_argument("session_id")
    peek.add_argument("--tail", type=int, default=6)
    for name in ("dispatch", "cross-review"):
        task = commands.add_parser(name, parents=[common])
        task.add_argument("--host", default="local")
        task.add_argument("--adapter", default="codex")
        task.add_argument("--cwd", default=str(Path.cwd()))
        task.add_argument("--target-session")
        task.add_argument("--dry-run", action="store_true", help="Check policy without dispatching")
        task.add_argument("--wait", action="store_true")
        _policy_options(task)
        if name == "dispatch":
            task.add_argument("prompt", nargs="?", help="Prompt, or stdin when omitted")
        else:
            task.add_argument("--diff", default="", help="Diff text, or - to read stdin")
            task.add_argument("--question", default="")
    records = commands.add_parser("dispatches", parents=[common], help="Read the dispatch ledger")
    records.add_argument("dispatch_id", nargs="?")
    records.add_argument("--limit", type=int, default=50)
    commands.add_parser("mcp", parents=[common], help="Run the MCP stdio server")
    ui = commands.add_parser("ui", parents=[common], help="Run the local web console")
    ui.add_argument("--demo", action="store_true", help="Explore simulated hosts with a temporary ledger")
    ui.add_argument("--host", default="127.0.0.1")
    ui.add_argument("--port", type=int, default=7842)
    snippet = commands.add_parser("snippet", parents=[common], help="Print an MCP client config")
    snippet.add_argument("client", choices=("antigravity", "codex", "claude"))
    card = commands.add_parser("card", parents=[common], help="Print the A2A Agent Card")
    card.add_argument("--base-url", default="http://127.0.0.1:7842")
    return parser


def _run(hub, args):
    command = args.command
    if command == "doctor":
        return hub.doctor()
    if command == "hosts":
        return hub.list_hosts(probe=args.probe)
    if command == "gpus":
        hosts = [hub.probe_host(args.host)] if args.host else hub.list_hosts(probe=True)
        return [{key: host[key] for key in ("name", "reachable", "detail", "gpus")} for host in hosts]
    if command == "adapters":
        return hub.list_adapters()
    if command == "sessions":
        return hub.list_sessions(args.host, args.adapter, args.limit)
    if command == "peek":
        return hub.peek_session(args.host, args.adapter, args.session_id, args.tail)
    if command in ("dispatch", "cross-review"):
        policy = {key: getattr(args, key) for key in (
            "mode", "gpu_policy", "min_free_gpus", "repo_scope", "timeout_sec",
        ) if getattr(args, key) is not None}
        options = {
            "host": args.host, "adapter": args.adapter, "cwd": args.cwd, "policy": policy,
            "target_session": args.target_session, "wait": args.wait, "dry_run": args.dry_run,
        }
        if command == "dispatch":
            return hub.dispatch_task(**options, prompt=args.prompt if args.prompt is not None else sys.stdin.read())
        return hub.cross_review(**options, diff=sys.stdin.read() if args.diff == "-" else args.diff, question=args.question)
    if command == "dispatches":
        return hub.get_dispatch(args.dispatch_id) if args.dispatch_id else hub.list_dispatches(args.limit)
    if command == "snippet":
        return hub.render_mcp_snippet(args.client)
    if command == "card":
        return build_agent_card(hub, args.base_url)
    if command == "mcp":
        McpStdioServer(hub).run()
    if command == "ui":
        with create_server(hub, args.host, args.port) as server:
            if args.demo:
                print(f"Polyphonia demo console is listening at {server.base_url} (simulated hosts & GPUs, no real SSH calls)", file=sys.stderr)
            else:
                print(f"Polyphonia is listening at {server.base_url}", file=sys.stderr)
            server.serve_forever()
    return None


def main(argv=None):
    args = _parser().parse_args(argv)
    try:
        if args.command == "ui" and args.demo:
            with create_demo_hub() as hub:
                output = _run(hub, args)
        else:
            output = _run(PolyphoniaHub(getattr(args, "config", None)), args)
    except KeyboardInterrupt:
        return 130
    except (KeyError, TypeError, ValueError, RuntimeError, OSError, yaml.YAMLError) as exc:
        print(f"polyphonia: {exc}", file=sys.stderr)
        return 1
    if output is not None:
        if args.command == "doctor" and not getattr(args, "json", False):
            print("Polyphonia doctor —", "OK" if output["ok"] else "attention required")
            print("Python", output["python"]["version"])
            config = output["config"]
            print("Config", config["path"], "(loaded)" if config["exists"] else "(defaults)",
                  f"— {config['host_count']} hosts, {config['enabled_adapters']} enabled adapters")
            print("Ledger", output["ledger"]["path"], "writable" if output["ledger"]["writable"] else "unwritable")
            for host in output["hosts"]:
                available = [name for name, probe in host["adapters"].items() if probe.get("available")]
                print(f"{host['name']} ({host['kind']}): {host['detail']}, Python {host['python_version'] or 'unknown'}, "
                      f"{host['free_gpu_count']}/{host['gpu_count']} GPUs free")
                if host["reachable"]:
                    print("  Available adapters:", ", ".join(available) or "none")
            for client, state in output["mcp_clients"].items():
                print(f"MCP {client}: {'registered' if state['registered'] else 'missing'}")
        elif isinstance(output, str) and not getattr(args, "json", False):
            print(output)
        else:
            print(json.dumps(output, ensure_ascii=False, indent=2))
    return int(isinstance(output, dict) and (output.get("ok") is False or output.get("allowed") is False
                                              or output.get("status") in ("failed", "rejected", "aborted")))


if __name__ == "__main__":
    raise SystemExit(main())
