"""发布可发现的 A2A 能力描述 / Publish discoverable A2A capability metadata."""

from . import __version__


def build_agent_card(hub, base_url="http://127.0.0.1:7842") -> dict:
    hosts = [host["name"] for host in hub.list_hosts() if host["enabled"]]
    adapters = [adapter for adapter in hub.list_adapters() if adapter["enabled"]]
    skills = [
        {
            "id": adapter["name"],
            "name": adapter["label"],
            "description": adapter["description"] or f"Dispatch tasks to {adapter['label']}",
            "tags": [adapter["category"], "dispatch"],
            "inputModes": ["text/plain"],
            "outputModes": ["application/json"],
        }
        for adapter in adapters
    ]
    return {
        "protocolVersion": "0.3.0",
        "name": "Polyphonia",
        "description": "Coordinate guarded coding-agent work across local and SSH hosts.",
        "url": base_url.rstrip("/"),
        "version": __version__,
        "capabilities": {"streaming": False, "pushNotifications": False, "stateTransitionHistory": False},
        "defaultInputModes": ["text/plain", "application/json"],
        "defaultOutputModes": ["application/json"],
        "skills": skills,
        "metadata": {
            "hosts": hosts, "adapters": [adapter["name"] for adapter in adapters],
            "dispatchEndpoint": "/api/dispatch", "mcpCommand": ["polyphonia", "mcp"],
        },
    }
