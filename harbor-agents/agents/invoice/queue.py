"""Priya's approval queue for supplier invoices over the threshold.

python -m agents.invoice.queue --for priya
"""
import argparse, json
from datetime import datetime, timezone
from common.store import OUT

APPROVALS = OUT / "approvals.jsonl"


def waiting() -> list[dict]:
    """Latest row per invoice; the ones still with status priya are waiting for her."""
    rows = [json.loads(l) for l in APPROVALS.read_text().splitlines() if l.strip()] if APPROVALS.exists() else []
    latest = {r["invoice_number"]: r for r in rows}
    return [r for r in latest.values() if r["status"] == "priya"]


def decide(rows: list[dict], answer: str) -> int:
    """'approve 1,2' or 'reject 2'; appends one row per invoice, signed by Priya."""
    verb, _, picks = answer.strip().partition(" ")
    status = {"approve": "approved", "reject": "rejected"}.get(verb)
    if not status:
        return 0
    chosen = [rows[int(n) - 1] for n in picks.replace(" ", "").split(",") if n]
    with APPROVALS.open("a") as f:
        for r in chosen:
            f.write(json.dumps({"invoice_number": r["invoice_number"], "status": status, "by": "Priya Nair",
                                "at": datetime.now(timezone.utc).isoformat(timespec="seconds")}) + "\n")
    return len(chosen)


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("--for", dest="who", default="priya")
    p.add_argument("--answer", help="answer without the prompt, e.g. 'approve 1,2'")
    rows = waiting()
    if not rows:
        print("nothing waiting for Priya"); raise SystemExit
    print(f"{'#':<3}{'invoice':<10}{'supplier':<28}{'total':>8}   reason")
    for i, r in enumerate(rows, 1):
        print(f"{i:<3}{r['invoice_number']:<10}{r['supplier']:<28}{r['total']:>8.2f}   {', '.join(r['reasons'])}")
    answer = a if (a := p.parse_args().answer) else input("approve 1,2 / reject n / skip: ")
    if p.parse_args().answer:
        print(f"approve 1,2 / reject n / skip: {answer}")
    n = decide(rows, answer)
    print(f"{n} rows {'approved' if answer.startswith('approve') else 'rejected'} by Priya -> data/out/approvals.jsonl" if n else "skipped")
