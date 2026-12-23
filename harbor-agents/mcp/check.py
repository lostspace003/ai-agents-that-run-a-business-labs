"""MCP client check: lists the tools and calls one.

python -m mcp.check [--url https://.../mcp]
"""
import argparse, asyncio
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from common.settings import settings


async def main(url: str):
    headers = {"X-Harbor-Key": settings.HARBOR_MCP_KEY}
    async with httpx.AsyncClient(headers=headers, timeout=30) as http:
        if (r := await http.post(url, json={})).status_code == 401:     # probe: clear message for a wrong key
            print(f"401 {r.json()['error']}"); return
        async with streamable_http_client(url, http_client=http) as (read, write, _):
            async with ClientSession(read, write) as s:
                await s.initialize()
                tools = (await s.list_tools()).tools
                print(f"Tools found: {len(tools)}")
                for t in tools: print(f"  - {t.name}: {(t.description or '')[:60]}")
                r = await s.call_tool("overdue", arguments={"min_days": 1})
                rows = r.structuredContent["result"]
                print(f"overdue -> {len(rows)} invoices, ${sum(x['amount'] for x in rows):,.0f}")

if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--url", default="http://127.0.0.1:8000/mcp")
    asyncio.run(main(p.parse_args().url))
