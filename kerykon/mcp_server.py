import asyncio, json, sys
import httpx
from kerykon.core import DB, HOME, HUB, TOOLS, run_tool

def _send(obj):
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()

async def _exec(name, args):
    async with httpx.AsyncClient() as client:
        return await run_tool(name, args, DB, HOME, HUB, client)

def run_mcp():
    mcp_tools = [
        {"name": t["function"]["name"], "description": t["function"]["description"], "inputSchema": t["function"]["parameters"]}
        for t in TOOLS if t["function"]["name"] != "run_shell"
    ]
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except Exception as e:
            _send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}})
            continue
        rid, method = req.get("id"), req.get("method", "")
        if method == "initialize":
            _send({"jsonrpc": "2.0", "id": rid, "result": {"protocolVersion": "2024-11-05", "capabilities": {"tools": {}}, "serverInfo": {"name": "kerykon", "version": "1.0.0"}}})
        elif method == "tools/list":
            _send({"jsonrpc": "2.0", "id": rid, "result": {"tools": mcp_tools}})
        elif method == "tools/call":
            p = req["params"]
            if p["name"] == "run_shell":
                res = "run_shell is disabled in MCP mode."
            else:
                res = asyncio.run(_exec(p["name"], p.get("arguments", {})))
            _send({"jsonrpc": "2.0", "id": rid, "result": {"content": [{"type": "text", "text": json.dumps(res, ensure_ascii=False)}]}})
        elif rid is not None:
            _send({"jsonrpc": "2.0", "id": rid, "result": {}})
