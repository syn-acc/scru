"""Optional text-only adapter using an operator-installed Codex app-server client."""
import argparse
import json
import re
import sys
import time
import tomllib
from pathlib import Path


def find_usage(obj):
    if isinstance(obj, dict):
        if any(k in obj for k in ("totalTokens", "inputTokens", "outputTokens")):
            return {k: v for k, v in obj.items() if isinstance(v, (int, float))}
        for v in obj.values():
            hit = find_usage(v)
            if hit:
                return hit
    return None


def run(args, request):
    sys.path.insert(0, str(args.client_root.resolve(strict=True)))
    from agent.transports.codex_app_server import CodexAppServerClient

    settings = tomllib.loads((args.home / "config.toml").read_text())
    overrides = {"default_permissions": "resident-text", "web_search": "disabled",
                 "project_doc_max_bytes": 0, "permissions.resident-text.network.enabled": False}
    for name in settings.get("mcp_servers", {}):
        if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
            raise ValueError("Unsupported MCP server name")
        overrides[f"mcp_servers.{name}.enabled"] = False
    for feature in ("apps", "plugins", "hooks", "multi_agent", "multi_agent_v2", "browser_use",
                    "in_app_browser", "computer_use", "image_generation", "view_image",
                    "code_mode_host", "skill_search", "workspace_dependencies"):
        overrides[f"features.{feature}"] = False
    overrides_args = ["-c", 'permissions.resident-text.filesystem={":minimal"="read"}']
    for key, value in overrides.items():
        overrides_args.extend(["-c", f"{key}={json.dumps(value)}"])
    with CodexAppServerClient(codex_bin=str(args.codex_bin),
                              codex_home=str(args.home), extra_args=overrides_args) as client:
        client.initialize(client_name="resident-engine", capabilities={"experimentalApi": True}, timeout=10)
        if request["action"] == "meter":
            primary = client.request("account/rateLimits/read", {}, timeout=15).get("rateLimits", {}).get("primary", {}) or {}
            return {"week": primary.get("usedPercent"), "resets_at": primary.get("resetsAt")}
        if request["action"] != "turn":
            raise ValueError("unknown adapter request")
        thread = client.request("thread/start", {
            "model": request["model"], "ephemeral": True, "cwd": request["cwd"], "approvalPolicy": "never",
            "permissions": "resident-text", "environments": [], "dynamicTools": [],
            "baseInstructions": request["instructions"]}, timeout=15)["thread"]["id"]
        client.request("turn/start", {"threadId": thread, "input": [{"type": "text", "text": request["prompt"]}],
                                      "effort": request["effort"], "environments": [], "outputSchema": request["schema"]},
                       timeout=15)
        deadline, outputs, usage = time.monotonic() + 150, {}, None
        while time.monotonic() < deadline:
            tool_call = client.take_server_request()
            if tool_call:
                client.respond_error(tool_call["id"], -32601, "Tools and approvals are disabled")
                raise RuntimeError("Unexpected model tool request")
            event = client.take_notification(timeout=0.2)
            if not event:
                continue
            params, method = event.get("params", {}), event.get("method", "")
            if params.get("threadId", thread) != thread:
                continue
            if "usage" in method.lower():
                usage = find_usage(params) or usage
            if method in ("item/started", "item/completed"):
                item = params.get("item", {})
                if item.get("type") not in ("userMessage", "agentMessage", "reasoning"):
                    raise RuntimeError("Unexpected non-text generation item")
                if method == "item/completed" and item.get("type") == "agentMessage":
                    outputs[item["id"]] = item.get("text", "")
            if method == "turn/completed":
                if params.get("turn", {}).get("status") != "completed":
                    raise RuntimeError("Generation did not complete")
                usage = find_usage(params) or usage
                return {"output": json.loads("\n".join(outputs.values())), "usage": usage}
    raise TimeoutError("model turn timed out")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--client-root", required=True, type=Path)
    parser.add_argument("--codex-bin", required=True, type=Path)
    parser.add_argument("--home", required=True, type=Path)
    print(json.dumps(run(parser.parse_args(), json.load(sys.stdin))))
