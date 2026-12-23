"""Run the Invoice agent on this week's supplier PDFs.

python -m agents.invoice.run_local --extract-only --limit 25   # PDFs -> data/out/invoices/*.json
python -m agents.invoice.run_local --limit 1 --file MIT-1072.pdf
python -m agents.invoice.run_local --limit 25 [--threshold 200]
"""
import argparse, asyncio, json, time
from agents.invoice import agent as invoice
from agents.invoice.extract import extract
from common import tracing
from common.costmeter import CostMeter
from common.settings import settings
from common.store import DATA, OUT

p = argparse.ArgumentParser()
p.add_argument("--limit", type=int, default=25)
p.add_argument("--file", help="one PDF from data/invoices, e.g. MIT-1072.pdf")
p.add_argument("--extract-only", action="store_true", help="read the PDFs, no checks, no rows")
p.add_argument("--threshold", type=float, default=settings.THRESHOLD)
args = p.parse_args()
pdfs = sorted((DATA / "invoices").glob("*.pdf"), key=lambda f: f.name)[:args.limit]     # A-Z first
pdfs = [invoice.pdf_path(args.file)] if args.file else pdfs


with CostMeter("invoice") as meter:
    invoice.METER, invoice.THRESHOLD = meter, args.threshold
    if args.extract_only:
        (OUT / "invoices").mkdir(exist_ok=True)
        for pdf in pdfs:
            inv = extract(pdf, meter)
            (OUT / "invoices" / f"{inv.invoice_number}.json").write_text(inv.model_dump_json(indent=2))
            print(f"{inv.invoice_number:<9} {inv.supplier:<28} {inv.total:>8.2f}  ok", flush=True)
        print(f"{len(pdfs)} written to data/out/invoices")
        print(meter.line(len(pdfs), 0))
    else:
        tracing.setup()                       # spans -> Application Insights (Build > Agents > Monitor)
        with tracing.invoke_agent("harbor-invoice"):
            rows = asyncio.run(invoice.run_all([p.name for p in pdfs], meter, fresh=not args.file))
        count = {s: sum(r["status"] == s for r in rows) for s in ("approved", "hold", "priya")}
        if not args.file:
            print(f"{count['approved']} approved · {count['hold']} on hold · {count['priya']} for Priya")
        print(meter.line(len(rows), count["hold"] + count["priya"]))
