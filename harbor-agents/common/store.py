"""Harbor's records for the MCP server: reads data/*.json, answers the six tools."""
import json
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
OUT = DATA / "out"
OUT.mkdir(exist_ok=True)
BUCKETS = [(1, 7, "1-7"), (8, 30, "8-30"), (31, 60, "31-60"), (61, 10_000, "60+")]


def _load(name: str):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def bucket(days: int) -> str:
    return next(label for lo, hi, label in BUCKETS if lo <= days <= hi)


def _client_rows(as_of: date | None = None) -> list[dict]:
    data = _load("clients.json")
    as_of = as_of or date.fromisoformat(data["as_of"])
    rows = []
    for c in data["clients"]:
        for inv in c["invoices"]:
            due = date.fromisoformat(inv["due"])
            paid = inv.get("paid_on") and date.fromisoformat(inv["paid_on"]) <= as_of
            late = (as_of - due).days
            status = "paid" if paid else "overdue" if late > 0 else "open"
            if date.fromisoformat(inv["issued"]) > as_of:
                continue                                    # not sent yet on that day
            rows.append({"kind": "client", "client": c["name"], "invoice_number": inv["number"],
                         "amount": inv["amount"], "issued": inv["issued"], "due_date": inv["due"],
                         "status": status, "days_late": max(late, 0) if status == "overdue" else 0,
                         "terms_days": c["terms_days"], **({"paid_on": inv["paid_on"]} if paid else {})})
    return rows


def _approved() -> dict[str, dict]:
    path = OUT / "approvals.jsonl"
    rows = [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()] if path.exists() else []
    return {r["invoice_number"]: r for r in rows}


def _supplier_rows() -> list[dict]:
    approvals = _approved()
    rows = [{"kind": "supplier", "supplier": s["name"], "invoice_number": p["number"], "total": p["total"],
             "status": "paid", "paid_on": p["paid_on"]} for s in _load("suppliers.json") for p in s["paid"]]
    for inv in _load("supplier_invoices.json"):
        a = approvals.get(inv["number"])
        rows.append({"kind": "supplier", "supplier": inv["supplier"], "invoice_number": inv["number"],
                     "invoice_date": inv["invoice_date"], "due_date": inv["due_date"], "total": inv["total"],
                     "file": inv["file"], "status": "processed" if a else "received",
                     **({"decision": a["status"]} if a else {})})
    return rows


def invoices(kind: str = "client", status: str | None = None) -> list[dict]:
    rows = _client_rows() if kind == "client" else _supplier_rows()
    if status == "open" and kind == "client":
        return [r for r in rows if r["status"] in ("open", "overdue")]
    return [r for r in rows if status is None or r["status"] == status]


def invoice(number: str) -> dict:
    found = [r for r in _client_rows() + _supplier_rows() if r["invoice_number"] == number]
    if not found:
        raise ValueError(f"no invoice {number!r}")
    r = found[-1]                                           # this week's copy wins over an old paid one
    if r["kind"] == "supplier" and r["status"] != "paid":
        inv = next(i for i in _load("supplier_invoices.json") if i["number"] == number)
        r = {**r, "lines": inv["lines"], "tax": inv["tax"]}
        if len(found) > 1:
            r["already_paid_on"] = found[0]["paid_on"]      # NW-2231: a duplicate
    return r


def clients() -> list[dict]:
    rows = _client_rows()
    return [{"name": c["name"], "contact": c["contact"], "email": c["email"], "terms_days": c["terms_days"],
             "client_for_years": c["client_for_years"], "late_of_last_12": c["late_of_last_12"],
             "history": c["history"], "note": c["note"],
             "open_balance": round(sum(r["amount"] for r in rows if r["client"] == c["name"]
                                       and r["status"] in ("open", "overdue")), 2)}
            for c in _load("clients.json")["clients"]]


def overdue(min_days: int = 1, client: str | None = None, as_of: str | None = None) -> list[dict]:
    rows = [r for r in _client_rows(date.fromisoformat(as_of) if as_of else None)
            if r["status"] == "overdue" and r["days_late"] >= min_days and (client is None or r["client"] == client)]
    return [{"client": r["client"], "invoice_number": r["invoice_number"], "amount": r["amount"],
             "due_date": r["due_date"], "days_late": r["days_late"], "bucket": bucket(r["days_late"]),
             "terms_days": r["terms_days"]} for r in sorted(rows, key=lambda r: -r["days_late"])]


def inbox_stats(days: int = 7) -> dict:
    stats = _load("inbox_stats.json")
    rows = stats["days"][-days:]
    return {"week_ending": stats["week_ending"], "days": rows,
            "received": sum(d["received"] for d in rows), "to_human": sum(d["to_human"] for d in rows)}
