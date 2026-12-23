"""Harbor MCP server: six tools over streamable HTTP at /mcp.

python -m mcp.server          # http://localhost:8000/mcp
"""
import asyncio, json, os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from mcp.server.fastmcp import FastMCP
from common import store           # loads data/*.json; overdue(), bucket(), OUT path
from common.settings import settings

mcp = FastMCP("harbor", stateless_http=True, host=os.getenv("HOST", "127.0.0.1"))   # HOST=0.0.0.0 in Azure
KEY = settings.HARBOR_MCP_KEY      # from .env; empty = no key check


@mcp.tool()
def list_invoices(kind: str = "client", status: str | None = None) -> list[dict]:
    """List Harbor invoices. kind: 'client' (money owed to Harbor) or 'supplier'.
    status: 'open', 'overdue', 'paid' (client or supplier), 'received' or 'processed' (supplier), or None for all."""
    return store.invoices(kind, status)


@mcp.tool()
def get_invoice(invoice_number: str) -> dict:
    """Return one invoice by number, e.g. INV-H-0987 (client) or MIT-1072 (supplier)."""
    return store.invoice(invoice_number)


@mcp.tool()
def list_clients() -> list[dict]:
    """The eight Harbor clients with contact name, terms (14 or 30 days), late history and open balance."""
    return store.clients()


@mcp.tool()
def overdue(min_days: int = 1, client: str | None = None, as_of: str | None = None) -> list[dict]:
    """Overdue client invoices with client, invoice_number, amount, days_late and bucket (1-7, 8-30, 31-60, 60+).
    client: one client's name, or None for all. as_of: a YYYY-MM-DD date, or None for this Monday."""
    client = None if client in ("", "None", "null", "all") else client     # models sometimes send "None"
    return store.overdue(min_days, client, as_of)


@mcp.tool()
def inbox_stats(days: int = 7) -> dict:
    """Daily inbox counts for the Monday report."""
    return store.inbox_stats(days)


# ---------------------------------------------------------------- the one tool that writes
# write_approval is the only tool that changes anything. It appends one row to
# data/out/approvals.jsonl, the file the Invoice agent and Priya's queue read.
# The agent's MCP tool sets require_approval={"always": {"tool_names": ["harbor___write_approval"]}, "never": ...reads},
# so a human approves every call before it runs (in a toolbox the tool is called harbor___write_approval).
# A toolbox can only say "always" or "never" for the whole server,
# so the per-tool rule lives on the agent, not here.
# Statuses: approved (pay as usual), priya (over the threshold), hold (a problem).


@mcp.tool()
def write_approval(invoice_number: str, supplier: str, total: float,
                   status: str, reasons: list[str], by: str) -> dict:
    """Append one approval row for a supplier invoice. A human must approve this call."""
    # reasons: the problems found, e.g. ["missing tax"]; empty when approved
    # by: who wrote the row, e.g. "harbor-invoice" or "Priya Nair"
    if status not in {"approved", "priya", "hold"}:
        raise ValueError(f"unknown status {status!r}")
    row = {"invoice_number": invoice_number, "supplier": supplier, "total": total,
           "status": status, "reasons": reasons, "by": by,
           "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    with (store.OUT / "approvals.jsonl").open("a") as f:
        f.write(json.dumps(row) + "\n")
    return row


# ---------------------------------------------------------------- the web app around it
@asynccontextmanager
async def lifespan(app: FastAPI):
    async with mcp.session_manager.run():
        yield

app = FastAPI(lifespan=lifespan)


@app.middleware("http")
async def check_key(request: Request, call_next):
    if KEY and request.url.path.startswith("/mcp") and request.headers.get("x-harbor-key") != KEY:
        return JSONResponse({"error": "missing or wrong X-Harbor-Key"}, status_code=401)
    return await call_next(request)


@app.get("/health")
def health(): return {"status": "ok", "tools": 6}


app.mount("/", mcp.streamable_http_app())          # serves /mcp

if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 8000))
    print(f"Harbor MCP server on http://localhost:{port}/mcp · {len(asyncio.run(mcp.list_tools()))} tools", flush=True)
    uvicorn.run(app, host="0.0.0.0", port=port)
