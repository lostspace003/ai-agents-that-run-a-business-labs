"""await call("overdue", client="Bayview Dental"): one MCP tool call from plain Python code.

Used where our own code (not the model) needs Harbor's records: the invoice checks, check.py.
"""
import asyncio, json
import httpx
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client
from common.settings import settings


async def call(name: str, **args):
    async with httpx.AsyncClient(headers={"X-Harbor-Key": settings.HARBOR_MCP_KEY}, timeout=30) as http:
        async with streamable_http_client(settings.MCP_URL, http_client=http) as (read, write, _):
            async with ClientSession(read, write) as s:
                await s.initialize()
                r = await s.call_tool(name, arguments=args)
                if r.isError:
                    raise RuntimeError(r.content[0].text if r.content else f"{name} failed")
                if r.structuredContent:                     # lists come wrapped in {"result": ...}
                    out = r.structuredContent
                    return out["result"] if set(out) == {"result"} else out
                return json.loads(r.content[0].text)        # dicts come as JSON text


def call_tool(name: str, **args):
    """The same, for code that is not async."""
    return asyncio.run(call(name, **args))
