import asyncio, json, sys
from kerykon.core import TOOLS, SocialHub, exec_tool, setup

def _send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()

def run_mcp():
    db, hub = setup(), SocialHub()
    mcp_tools = [
        {"name": t["function"]["name"], "description": t["function"]["description"], "inputSchema": t["function"]["parameters"]}
        for t in TOOLS if t["function"]["name"] != "run_shell"
    ]
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        req = json.loads(line)
        rid, method = req.get("id"), req.get("method", "")
        if method == "initialize":
            _send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "kerykon", "version": "1.0.0"}}})
        elif method == "tools/list":
            _send({"jsonrpc": "2.0", "id": rid, "result": {"tools": mcp_tools}})
        elif method == "tools/call":
            p = req["params"]
            res = asyncio.run(exec_tool(db, hub, p["name"], p.get("arguments", {}), allow_shell=False))
            _send({"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}})
        elif rid is not None:
            _send({"jsonrpc": "2.0", "id": rid, "result": {}})
