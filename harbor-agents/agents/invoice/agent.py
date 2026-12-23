import json
from datetime import datetime
from agent_framework import Agent, Message, tool
from agent_framework.foundry import FoundryChatClient

from agents.invoice.extract import extract
from agents.invoice import rules
from common.settings import settings, credential
from common.store import DATA, OUT
from agents.mcp_call import call

THRESHOLD = settings.THRESHOLD          # run_local --threshold changes this


def pdf_path(name: str):
    """data/invoices/<name>: this week's supplier PDFs."""
    return DATA / "invoices" / name


async def check_invoice(path: str) -> dict:
    """Extract one supplier invoice PDF and run Harbor's checks."""
    inv = extract(pdf_path(path), METER)
    suppliers = json.loads((DATA / "suppliers.json").read_text())
    paid = await booked_numbers()             # MCP list_invoices(kind="supplier", status="paid")
    problems = rules.check(inv, suppliers, set(paid))
    status = rules.decide(inv, problems, THRESHOLD)
    return {"invoice_number": inv.invoice_number, "supplier": inv.supplier,
            "total": inv.total, "status": status,
            "reasons": rules.reasons(inv, problems, status, paid, THRESHOLD)}


@tool(approval_mode="always_require")      # a human approves every row before it is written
async def write_approval(invoice_number: str, supplier: str, total: float,
                         status: str, reasons: list[str], by: str) -> dict:
    """Append one approval row for a supplier invoice (Harbor MCP tool write_approval)."""
    return await call("write_approval", invoice_number=invoice_number, supplier=supplier,
                      total=total, status=status, reasons=reasons, by=by)


cred = credential()                     # your az login (see common/settings.py)
agent = Agent(
    client=FoundryChatClient(project_endpoint=settings.FOUNDRY_PROJECT_ENDPOINT,
                             model=settings.FOUNDRY_MODEL, credential=cred),
    name="harbor-invoice",
    instructions=("For each invoice path, call check_invoice. Then call write_approval "
                  "with exactly the status and reasons returned, and by='harbor-invoice'. "
                  "Do not change a status."),
    tools=[check_invoice, write_approval],
)
METER = None                            # run_local sets its CostMeter here


async def booked_numbers() -> dict[str, str]:
    """Supplier invoices Harbor already paid: {number: paid_on}, from the MCP server."""
    rows = await call("list_invoices", kind="supplier", status="paid")
    return {r["invoice_number"]: r["paid_on"] for r in rows}


# ---------------------------------------------------------------- one agent run per invoice
async def run_one(name: str, meter) -> dict:
    """Agent run for one PDF; prints the tool calls; returns the approval row it wrote."""
    session = agent.create_session()
    r = await agent.run(f"Invoice path: {name}", session=session)
    while True:
        meter.add(r.usage_details, settings.FOUNDRY_MODEL)
        show_tools(r)
        if not r.user_input_requests:
            break
        print("approval: write_approval auto-approved (local)")   # in production: a person or a policy
        answers = [req.to_function_approval_response(True) for req in r.user_input_requests]
        r = await agent.run(Message("user", answers), session=session)
    rows = (OUT / "approvals.jsonl").read_text().splitlines()
    row = json.loads(rows[-1])
    print(f"tool: write_approval({row['invoice_number']}, {row['status']}) -> row {len(rows)}")
    return row


def show_tools(r) -> None:
    """tool: check_invoice(MIT-1072.pdf) -> approved []"""
    contents = [c for m in r.messages for c in m.contents]
    paths = {c.call_id: c.parse_arguments().get("path") for c in contents
             if c.type == "function_call" and c.name == "check_invoice"}
    for c in contents:
        if c.type == "function_result" and c.call_id in paths:
            res = json.loads(c.result)
            print(f"tool: check_invoice({paths[c.call_id]}) -> {res['status']} {res['reasons']}")


async def run_all(names: list[str], meter, fresh: bool) -> list[dict]:
    path = OUT / "approvals.jsonl"
    if fresh and path.exists():                # a full run starts this week's file; the old one is kept
        path.rename(OUT / f"approvals-{datetime.now():%Y%m%d-%H%M%S}.jsonl")
    rows = []
    for name in names:
        row = await run_one(name, meter)
        reason = ", ".join(row["reasons"])
        print(f"{row['invoice_number']:<9} {row['supplier']:<28} {row['total']:>8.2f}  {row['status']:<8}  {reason}".rstrip(), flush=True)
        rows.append(row)
    return rows
