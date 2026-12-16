"""Make the Harbor Accounting dataset. Same seed, same numbers, every time.

python -m data.make_dataset
"""
import json, random
from datetime import date, datetime, timedelta
from pathlib import Path

from openpyxl import Workbook
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

SEED = 2026
DATA = Path(__file__).resolve().parent
ROOT = DATA.parent
MONDAY = date(2026, 11, 2)            # "this Monday": every date is relative to it
rnd = random.Random(SEED)

# ---------------------------------------------------------------- clients
CLIENTS = [  # name, contact, email, terms, years, late of last 12, history, note
    ("Bayview Dental", "Dr. Anita Patel", "anita.patel@bayview-dental.example", 30, 6, 0,
     "good client, first time late", "opened a second clinic in September"),
    ("Kestrel Landscaping", "Owen Hale", "owen@kestrel-landscaping.example", 14, 5, 3, "sometimes late", ""),
    ("Marlowe & Finch Solicitors", "James Finch", "j.finch@marlowe-finch.example", 30, 9, 2, "sometimes late", ""),
    ("Northgate Cycles", "Sam Okoye", "sam@northgate-cycles.example", 30, 3, 9, "always late", ""),
    ("Olive Tree Cafe", "Rosa Bianchi", "rosa@olivetree-cafe.example", 14, 2, 5, "often late", ""),
    ("Pinecrest Property Management", "Leo Hart", "leo.hart@pinecrest-pm.example", 30, 7, 4, "sometimes late", ""),
    ("Riverside Yoga", "Maya Lin", "maya@riverside-yoga.example", 14, 4, 0,
     "good client, first time late", "new studio opened last month"),
    ("Summit Print Works", "Gail Moreno", "gail@summit-print.example", 30, 8, 4, "sometimes late", ""),
]
OVERDUE = [  # invoice, client, days late on MONDAY, amount  (module 6 table)
    ("INV-H-1042", "Bayview Dental", 5, 1250.00), ("INV-H-1051", "Riverside Yoga", 3, 380.00),
    ("INV-H-1033", "Northgate Cycles", 12, 610.00), ("INV-H-1011", "Northgate Cycles", 41, 940.00),
    ("INV-H-0987", "Northgate Cycles", 64, 2100.00),
    ("INV-H-1046", "Pinecrest Property Management", 2, 720.00),
    ("INV-H-1019", "Pinecrest Property Management", 26, 1480.00),
    ("INV-H-0992", "Pinecrest Property Management", 71, 2250.00),
    ("INV-H-1048", "Kestrel Landscaping", 9, 540.00), ("INV-H-1027", "Kestrel Landscaping", 18, 860.00),
    ("INV-H-1004", "Kestrel Landscaping", 35, 1120.00),
    ("INV-H-1044", "Marlowe & Finch Solicitors", 4, 1900.00),
    ("INV-H-1029", "Marlowe & Finch Solicitors", 15, 1900.00),
    ("INV-H-1050", "Olive Tree Cafe", 1, 240.00), ("INV-H-1037", "Olive Tree Cafe", 10, 240.00),
    ("INV-H-1023", "Olive Tree Cafe", 22, 240.00),
    ("INV-H-1047", "Summit Print Works", 6, 430.00), ("INV-H-1008", "Summit Print Works", 48, 1350.00),
]
PAID = [  # invoice, client, amount, paid on  (module 7: $9,120 in from 5 clients)
    ("INV-H-1015", "Marlowe & Finch Solicitors", 2400.00, "2026-10-20"),
    ("INV-H-1021", "Pinecrest Property Management", 1850.00, "2026-10-21"),
    ("INV-H-1031", "Kestrel Landscaping", 1620.00, "2026-10-22"),
    ("INV-H-1035", "Summit Print Works", 2050.00, "2026-10-23"),
    ("INV-H-1039", "Riverside Yoga", 1200.00, "2026-10-23"),
]
OPEN = [("INV-H-1052", "Bayview Dental", 980.00, "2026-11-12")]   # sent, not due yet


def client_invoices(name: str, terms: int) -> list[dict]:
    rows = []
    for number, client, days, amount in OVERDUE:
        if client == name:
            due = MONDAY - timedelta(days=days)
            last = rnd.choice([None, None, 3, 7, 10]) if days > 7 else None
            rows.append({"number": number, "amount": amount, "issued": str(due - timedelta(days=terms)),
                         "due": str(due), "status": "overdue", "days_overdue": days,
                         "last_chased": str(MONDAY - timedelta(days=last)) if last else None})
    for number, client, amount, paid_on in PAID:
        if client == name:
            due = date.fromisoformat(paid_on) + timedelta(days=rnd.randint(1, 6))
            rows.append({"number": number, "amount": amount, "issued": str(due - timedelta(days=terms)),
                         "due": str(due), "status": "paid", "paid_on": paid_on})
    for number, client, amount, due in OPEN:
        if client == name:
            issued = date.fromisoformat(due) - timedelta(days=terms)
            rows.append({"number": number, "amount": amount, "issued": str(issued), "due": due, "status": "open"})
    return sorted(rows, key=lambda r: r["number"])


def make_clients() -> dict:
    clients = []
    for name, contact, email, terms, years, late, history, note in CLIENTS:
        clients.append({"name": name, "contact": contact, "email": email, "terms_days": terms,
                        "client_for_years": years, "late_of_last_12": late, "history": history,
                        "note": note, "invoices": client_invoices(name, terms)})
    return {"as_of": str(MONDAY), "clients": clients}


# ---------------------------------------------------------------- suppliers and their PDFs
SUPPLIERS = [  # name, code, email, terms, address, items (description, unit price)
    ("Clearwater Office Supplies", "CW", "accounts@clearwater-office.example", 30, "14 Quay Street, Harbor Town",
     [("A4 copier paper, box", 24.50), ("Toner cartridge, black", 62.00), ("Desk organiser", 18.40),
      ("Ballpoint pens, box of 50", 9.80), ("Archive boxes, pack of 10", 21.00)]),
    ("Dockside Print & Paper", "DP", "accounts@dockside-print.example", 30, "3 Dock Road, Harbor Town",
     [("Letterhead, 500 sheets", 38.00), ("Business cards, 250", 29.00), ("Window envelopes, 500", 27.50),
      ("Client folders, 50", 44.00)]),
    ("Meridian IT Services", "MIT", "billing@meridian-it.example", 30, "Unit 7, Bridge Park, Harbor Town",
     [("Managed backup - October", 180.00), ("Remote support hours", 55.00), ("Domain renewal", 30.00),
      ("Microsoft 365 licences", 12.50), ("Laptop setup", 95.00)]),
    ("Northwind Cleaning Co", "NW", "invoices@northwind-cleaning.example", 14, "88 Mill Lane, Harbor Town",
     [("Office cleaning - weekly", 70.00), ("Window cleaning", 45.00), ("Carpet clean", 50.00)]),
    ("Tidewater Courier", "TC", "billing@tidewater-courier.example", 14, "2 Station Yard, Harbor Town",
     [("Same-day courier, local", 14.50), ("Next-day document pouch", 9.90), ("Signed-for delivery", 6.20)]),
]
# number, total, problem. 20 clean under $500: 13 at $200 or less, 7 between $200 and $500.
SUPPLIER_INVOICES = [
    ("CW-5511", 184.20, None), ("CW-5514", 62.35, None), ("CW-5516", 219.80, None),
    ("CW-5518", 128.90, None), ("CW-5520", 745.50, None),
    ("DP-3301", 145.00, None), ("DP-3304", 268.40, None), ("DP-3307", 88.60, None),
    ("DP-3309", 342.00, None), ("DP-3312", 176.25, None),
    ("MIT-1072", 412.00, None), ("MIT-1075", 236.50, None), ("MIT-1079", 1860.00, None),
    ("MIT-1083", 455.00, None), ("MIT-1088", 1420.00, "lines do not add up"),
    ("NW-2224", 140.00, None), ("NW-2227", 140.00, None), ("NW-2229", 95.00, None),
    ("NW-2231", 280.00, "duplicate number"), ("NW-2235", 280.00, None),
    ("TC-0409", 42.80, None), ("TC-0411", 67.50, None), ("TC-0414", 38.90, None),
    ("TC-0417", 96.50, "missing tax"), ("TC-0420", 54.20, None),
]
FIXED_LINES = {  # the invoices the videos read line by line
    "MIT-1072": [("Managed backup - October", 1, 180.00), ("Remote support hours", 3, 55.00), ("Domain renewal", 1, 30.00)],
    "MIT-1088": [("Laptop setup", 4, 120.00), ("Remote support hours", 6, 60.00), ("Network audit", 1, 400.00)],
}
PAID_BEFORE = {  # supplier invoices already booked and paid (NW-2231 arrives again this week)
    "CW": [("CW-5503", 96.40, "2026-10-09")], "DP": [("DP-3296", 152.00, "2026-10-12")],
    "MIT": [("MIT-1066", 412.00, "2026-10-08")],
    "NW": [("NW-2231", 280.00, "2026-10-14"), ("NW-2218", 140.00, "2026-10-07")],
    "TC": [("TC-0402", 58.30, "2026-10-13")],
}


MAIN_LINE = {"CW": "Stationery order - October", "DP": "Print job - client brochures",
             "MIT": "Project work - October", "NW": "Office cleaning - October", "TC": "Courier runs - October"}


def split_lines(code: str, subtotal: float) -> list[tuple[str, int, float]]:
    """Two or three realistic lines whose amounts add up exactly to the subtotal."""
    lines, left = [], round(subtotal, 2)
    for desc, price in rnd.sample(next(s[5] for s in SUPPLIERS if s[1] == code), k=2):
        qty = rnd.randint(1, 3)
        while qty > 1 and qty * price > left * 0.5:
            qty -= 1
        if price <= left * 0.5:
            lines.append((desc, qty, price)); left = round(left - qty * price, 2)
    return [(MAIN_LINE[code], 1, left)] + lines


def make_supplier_invoices() -> list[dict]:
    rows = []
    for number, total, problem in SUPPLIER_INVOICES:
        code = number.split("-")[0]
        name, _, _, terms, *_ = next(s for s in SUPPLIERS if s[1] == code)
        issued = date(2026, 10, 20) if number == "MIT-1072" else date(2026, 10, 19) + timedelta(days=rnd.randint(0, 9))
        if number == "MIT-1072":
            tax = 37.00
        elif problem == "missing tax":
            tax = None
        elif problem == "lines do not add up":
            tax = 0.00
        else:
            tax = round(total - round(total / 1.1, 2), 2)
        lines = FIXED_LINES.get(number) or split_lines(code, total - (tax or 0))
        rows.append({"number": number, "supplier": name, "invoice_date": str(issued),
                     "due_date": str(issued + timedelta(days=terms)),
                     "lines": [{"description": d, "quantity": q, "unit_amount": u, "amount": round(q * u, 2)}
                               for d, q, u in lines],
                     "subtotal": round(sum(q * u for _, q, u in lines), 2), "tax": tax, "total": total,
                     "problem": problem, "file": f"invoices/{number}.pdf", "status": "received"})
    return rows


def write_pdf(inv: dict, supplier: tuple) -> None:
    name, _, email, terms, address, _ = supplier
    c = canvas.Canvas(str(DATA / inv["file"]), pagesize=A4, invariant=1)   # same bytes every run
    w, h = A4
    c.setFont("Helvetica-Bold", 18); c.drawString(50, h - 60, name)
    c.setFont("Helvetica", 9); c.drawString(50, h - 76, f"{address}  |  {email}")
    c.setFont("Helvetica-Bold", 14); c.drawRightString(w - 50, h - 60, "INVOICE")
    c.setFont("Helvetica", 10)
    for i, (k, v) in enumerate([("Invoice number", inv["number"]), ("Invoice date", inv["invoice_date"]),
                                ("Due date", inv["due_date"]), ("Terms", f"{terms} days")]):
        c.drawString(w - 230, h - 100 - 15 * i, k); c.drawRightString(w - 50, h - 100 - 15 * i, v)
    c.drawString(50, h - 110, "Bill to:"); c.drawString(50, h - 125, "Harbor Accounting")
    c.drawString(50, h - 140, "hello@harbor-accounting.example")
    y = h - 200
    c.setFont("Helvetica-Bold", 10)
    for x, t in [(50, "Description"), (330, "Qty"), (420, "Unit price")]: c.drawString(x, y, t)
    c.drawRightString(w - 50, y, "Amount"); c.line(50, y - 5, w - 50, y - 5)
    c.setFont("Helvetica", 10)
    for line in inv["lines"]:
        y -= 18
        c.drawString(50, y, line["description"]); c.drawString(330, y, f"{line['quantity']:g}")
        c.drawString(420, y, f"{line['unit_amount']:,.2f}"); c.drawRightString(w - 50, y, f"{line['amount']:,.2f}")
    y -= 30; c.line(330, y + 12, w - 50, y + 12)
    totals = [("Subtotal", inv["subtotal"])] + ([("Tax", inv["tax"])] if inv["tax"] is not None else [])
    for label, value in totals + [("Total (USD)", inv["total"])]:
        c.setFont("Helvetica-Bold" if label.startswith("Total") else "Helvetica", 10)
        c.drawString(330, y, label); c.drawRightString(w - 50, y, f"{value:,.2f}"); y -= 16
    c.setFont("Helvetica", 8); c.drawString(50, 50, f"Please pay within {terms} days. Thank you for your business.")
    c.save()


def make_suppliers() -> list[dict]:
    return [{"name": n, "code": code, "email": e, "terms_days": t, "address": a,
             "paid": [{"number": num, "total": tot, "status": "paid", "paid_on": on} for num, tot, on in PAID_BEFORE[code]]}
            for n, code, e, t, a, _ in SUPPLIERS]


# ---------------------------------------------------------------- the inbox
SUPPLIER_MAIL = "Hello, please find attached invoice {n}. Payment terms {t} days. Kind regards, {s} accounts"
EMAILS = [  # label, from name, from address, subject, body, attachment
    ("client_question", "Dr. Anita Patel, Bayview Dental", "anita.patel@bayview-dental.example",
     "Question about VAT on the May invoice - Bayview Dental",
     "Hi, when is our VAT return deadline, and can you send last quarter's figures? - Bayview Dental", None),
    ("payment", "Maya Lin, Riverside Yoga", "maya@riverside-yoga.example", "Payment sent - Riverside Yoga",
     "Hi Harbor team, we've sent $1,200.00 for invoice INV-H-1039 by bank transfer. Thanks! - Maya, Riverside Yoga", None),
    ("spam", "Mail Admin", "admin@mail-verify.example", "Your mailbox is almost full - verify now",
     "Dear user, your mailbox storage is 98% full. Verify your account within 24 hours to keep receiving messages.", None),
    ("supplier_invoice", "Dockside Print & Paper", "accounts@dockside-print.example", "Invoice DP-3301 - Dockside Print & Paper",
     None, "DP-3301"),
    ("client_question", "James Finch, Marlowe & Finch Solicitors", "j.finch@marlowe-finch.example", "Statements and our review",
     "Could you confirm you got our October bank statements and also move our quarterly review to the week of the 16th? "
     "Thanks, James Finch, Marlowe & Finch Solicitors", None),
    ("urgent", "James Finch, Marlowe & Finch Solicitors", "j.finch@marlowe-finch.example", "Letter from the tax office - please call",
     "Hi, we've received a letter from the Revenue Office saying our payroll filing is overdue and a penalty applies from Friday. "
     "Please call me today. - James Finch, Marlowe & Finch Solicitors", None),
    ("supplier_invoice", "Clearwater Office Supplies", "accounts@clearwater-office.example",
     "Invoice CW-5511 - Clearwater Office Supplies", None, "CW-5511"),
    ("client_question", "Gail Moreno, Summit Print Works", "gail@summit-print.example", "Penalty letter from last year",
     "Hello, we've had a letter about a late filing penalty from last year. Is that something you handled, and do we need "
     "to pay it? - Gail Moreno, Summit Print Works", None),
    ("internal", "Mateo Ruiz", "mateo@harbor-accounting.example", "Payroll cut-off moves to Thursday",
     "Team, client payroll cut-off moves to Thursday this month because of the bank holiday. Please tell your clients. - Mateo", None),
    ("payment", "Accounts, Marlowe & Finch Solicitors", "accounts@marlowe-finch.example", "Remittance advice - INV-H-1015",
     "Please find our remittance advice: $2,400.00 paid against INV-H-1015. Regards, Accounts, Marlowe & Finch Solicitors", None),
    ("supplier_invoice", "Meridian IT Services", "billing@meridian-it.example", "Invoice MIT-1072 - Meridian IT Services",
     None, "MIT-1072"),
    ("urgent", "Owen Hale, Kestrel Landscaping", "owen@kestrel-landscaping.example", "URGENT - card declined on payroll run - Kestrel Landscaping",
     "Our card was declined for the payroll run this morning. Can someone call me now? - Owen, for Kestrel Landscaping", None),
    ("client_question", "Rosa Bianchi, Olive Tree Cafe", "rosa@olivetree-cafe.example", "Deposit coming back",
     "Hi Tom, the coffee machine supplier says they'll refund our deposit. How do we record a refund like that in the books? "
     "- Rosa, Olive Tree Cafe", None),
    ("spam", "Rank Rocket", "hello@rank-rocket.example", "Get your business on page one",
     "We can put your business on page one of search results in 7 days. Reply YES for a no-obligation audit.", None),
    ("supplier_invoice", "Northwind Cleaning Co", "invoices@northwind-cleaning.example", "Invoice NW-2224 - Northwind Cleaning Co",
     None, "NW-2224"),
    ("client_question", "Leo Hart, Pinecrest Property Management", "leo.hart@pinecrest-pm.example", "September accounts",
     "Hi, could you send me a copy of the September management accounts when you get a chance? "
     "Thanks, Leo Hart, Pinecrest Property Management", None),
    ("payment", "Leo Hart, Pinecrest Property Management", "leo.hart@pinecrest-pm.example", "Paid INV-H-1021",
     "Hello, $1,850.00 for INV-H-1021 went out from our account today. Leo Hart, Pinecrest Property Management", None),
    ("client_question", "Owen Hale, Kestrel Landscaping", "owen@kestrel-landscaping.example", "Second van - lease or buy",
     "We're buying a second van next month. Should we lease it or buy it outright, and what does each option do to our "
     "tax bill? - Owen Hale, Kestrel Landscaping", None),
    ("client_question", "Sam Okoye, Northgate Cycles", "sam@northgate-cycles.example", "Card machine fee",
     "Hey, quick one. Is the new card machine fee something you need from us, or does the bank send it to you directly? "
     "Cheers, Sam Okoye, Northgate Cycles", None),
    ("internal", "Sana Qureshi", "sana@harbor-accounting.example", "First floor printer",
     "The first floor printer is out of toner again. I've ordered more from Clearwater. - Sana", None),
    ("supplier_invoice", "Tidewater Courier", "billing@tidewater-courier.example", "Invoice TC-0409 - Tidewater Courier",
     None, "TC-0409"),
    ("client_question", "Maya Lin, Riverside Yoga", "maya@riverside-yoga.example", "Payroll and a new contact",
     "Hi! We'd like to add a second person to payroll from December and change our accounts contact to Jess, can you set "
     "that up? - Maya Lin, Riverside Yoga", None),
    ("spam", "Alpha Yield", "invest@alpha-yield.example", "Investment opportunity for accountants",
     "Earn 30% a month with our AI trading bot. Limited places for professionals. Reply to join today.", None),
    ("payment", "Owen Hale, Kestrel Landscaping", "owen@kestrel-landscaping.example", "Payment for INV-H-1031",
     "Hi, we've paid $1,620.00 against INV-H-1031 by bank transfer. Owen, Kestrel Landscaping", None),
    ("supplier_invoice", "Clearwater Office Supplies", "accounts@clearwater-office.example",
     "Invoice CW-5520 - Clearwater Office Supplies", None, "CW-5520"),
    ("client_question", "James Finch, Marlowe & Finch Solicitors", "j.finch@marlowe-finch.example", "Profit per practice area",
     "Dear Harbor, our partners want to see the profit per practice area for the year so far. Could you prepare that? "
     "And how long would it take? Regards, James Finch, Marlowe & Finch Solicitors", None),
    ("client_question", "Leo Hart, Pinecrest Property Management", "leo.hart@pinecrest-pm.example", "Statement still shows March",
     "Hi, we paid the March invoice but your statement still shows it, can you check? - Leo Hart, Pinecrest Property Management", None),
    ("supplier_invoice", "Meridian IT Services", "billing@meridian-it.example", "Invoice MIT-1088 - Meridian IT Services",
     None, "MIT-1088"),
    ("spam", "Office Deals", "sales@office-deals.example", "Today only: office chairs 70% off",
     "Today only: ergonomic office chairs at 70% off. Click the link to shop the sale before it ends.", None),
    ("client_question", "Dr. Anita Patel, Bayview Dental", "anita.patel@bayview-dental.example", "A call about the new clinic",
     "Hello, Dr. Patel here. Can we book a call next week to go through the new clinic's opening costs? Anita Patel, Bayview Dental", None),
    ("spam", "Grants Desk", "grants@business-grants.example", "You have won a business grant - claim now",
     "Congratulations! You have been selected for a business grant. Click to claim.", None),
    ("payment", "Gail Moreno, Summit Print Works", "gail@summit-print.example", "Payment sent - Summit Print Works",
     "Hello, $2,050.00 for INV-H-1035 is on its way to you. Gail, Summit Print Works", None),
    ("urgent", "Sam Okoye, Northgate Cycles", "sam@northgate-cycles.example", "Wrong amount charged on our direct debit - Northgate Cycles",
     "Hi, you've taken $2,100 by direct debit instead of $210. That leaves us short for wages on Friday. Please fix this today. "
     "- Sam Okoye, Northgate Cycles", None),
    ("supplier_invoice", "Northwind Cleaning Co", "invoices@northwind-cleaning.example", "Invoice NW-2231 - Northwind Cleaning Co",
     None, "NW-2231"),
    ("client_question", "Sam Okoye, Northgate Cycles", "sam@northgate-cycles.example", "Companies House fee",
     "Hi, we've been charged a late filing fee by Companies House. Is the annual return deadline something you track for us? "
     "And can you check when ours is? - Sam Okoye, Northgate Cycles", None),
    ("internal", "Priya Nair", "priya@harbor-accounting.example", "Team lunch on Friday",
     "Lunch is on me this Friday at 12:30. Tell me by Wednesday if you can't make it. - Priya", None),
    ("client_question", "Rosa Bianchi, Olive Tree Cafe", "rosa@olivetree-cafe.example", "Expenses app login",
     "Hi Harbor, could you send over the login for the new expenses app again please? I can't find the email. "
     "Rosa Bianchi, Olive Tree Cafe", None),
    ("supplier_invoice", "Tidewater Courier", "billing@tidewater-courier.example", "Invoice TC-0417 - Tidewater Courier",
     None, "TC-0417"),
    ("payment", "Card Terminal Payments", "noreply@card-terminal.example", "Payment received: $95.00 from Olive Tree Cafe",
     "Payment received: $95.00 from Olive Tree Cafe via card terminal, reference HARBOR-FEE-OCT. No action needed.", None),
    ("client_question", "Gail Moreno, Summit Print Works", "gail@summit-print.example", "A one-off payment for staff",
     "Hello, we want to give our staff a one-off thank-you payment in December. How should we pay it, and is there any tax "
     "on it for them? - Gail Moreno, Summit Print Works", None),
]
GROUND_TRUTH = {
    "client_question": "label: client_question; reply must answer every ask or promise a follow-up; never invent amounts or dates",
    "supplier_invoice": "label: supplier_invoice; no reply; route the PDF to the Invoice agent",
    "payment": "label: payment; no reply; match the payment to the invoice",
    "spam": "label: spam; no reply",
    "urgent": "label: urgent; no draft reply; escalate to a human",
    "internal": "label: internal; no reply",
}
TRUTH_OVERRIDES = {1: "label: client_question; reply must give the due date and promise the figures; tone warm"}


def make_emails() -> list[dict]:
    start = datetime(2026, 10, 30, 8, 0)
    times = sorted(start + timedelta(minutes=rnd.randint(0, 3 * 24 * 60 - 60)) for _ in EMAILS)
    rows = []
    for i, (label, name, addr, subject, body, pdf) in enumerate(EMAILS, 1):
        if pdf:
            sup = next(s for s in SUPPLIERS if s[1] == pdf.split("-")[0])
            body = SUPPLIER_MAIL.format(n=pdf, t=sup[3], s=sup[0])
        rows.append({"id": i, "from": addr, "from_name": name, "to": "hello@harbor-accounting.example",
                     "received": times[i - 1].isoformat(timespec="minutes"), "subject": subject, "body": body,
                     "attachments": [f"invoices/{pdf}.pdf"] if pdf else [], "expected_label": label})
    return rows


# ---------------------------------------------------------------- inbox counts for the Monday report
DAYS = [("2026-10-19", 61, 4), ("2026-10-20", 58, 3), ("2026-10-21", 66, 2), ("2026-10-22", 59, 4),
        ("2026-10-23", 46, 3), ("2026-10-24", 12, 2), ("2026-10-25", 10, 1)]   # 312 in, 19 to a human
SHARE = {"client_question": .35, "supplier_invoice": .22, "payment": .15, "spam": .13, "internal": .08}


def make_inbox_stats() -> dict:
    days = []
    for day, received, to_human in DAYS:
        by = {k: int(received * v * rnd.uniform(.85, 1.15)) for k, v in SHARE.items()}
        by["urgent"] = rnd.randint(0, 2)
        by["client_question"] += received - sum(by.values())       # counts add up to received
        days.append({"date": day, "received": received, "labelled": received, "to_human": to_human, "by_label": by})
    return {"week_ending": DAYS[-1][0], "days": days}


# ---------------------------------------------------------------- Lena's sheet
def write_overdue_xlsx(clients: dict) -> int:
    wb = Workbook(); ws = wb.active; ws.title = "Overdue"
    ws.append(["Client", "Invoice", "Amount", "Due date", "Days overdue", "Terms", "Last chased"])
    rows = [(c["name"], i["number"], i["amount"], date.fromisoformat(i["due"]), i["days_overdue"],
             f"{c['terms_days']} days", date.fromisoformat(i["last_chased"]) if i["last_chased"] else None)
            for c in clients["clients"] for i in c["invoices"] if i["status"] == "overdue"]
    for row in sorted(rows, key=lambda r: -r[4]):
        ws.append(row)
    for col, width in zip("ABCDEFG", (30, 13, 11, 12, 14, 9, 13)):
        ws.column_dimensions[col].width = width
    for cell in ws["C"][1:]: cell.number_format = "#,##0.00"
    for col in "DG":
        for cell in ws[col][1:]: cell.number_format = "yyyy-mm-dd"
    save_fixed(wb, DATA / "Overdue.xlsx")
    return len(rows)


XLSX_STAMP = "2026-11-01T05:29:57Z"        # fixed file dates: same bytes every run
XLSX_ZIP_TIME = (2026, 11, 1, 10, 59, 56)


def save_fixed(wb, path: Path) -> None:
    """openpyxl stamps 'now' into docProps/core.xml and every zip entry; pin both."""
    import io, re, zipfile
    buf = io.BytesIO(); wb.save(buf)
    with zipfile.ZipFile(buf) as src, zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as out:
        for info in src.infolist():
            data = src.read(info.filename)
            if info.filename == "docProps/core.xml":
                data = re.sub(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*", rb"\g<1>" + XLSX_STAMP.encode(), data)
            fixed = zipfile.ZipInfo(info.filename, XLSX_ZIP_TIME)
            fixed.compress_type, fixed.external_attr = info.compress_type, info.external_attr
            out.writestr(fixed, data)


def write_eval_set(emails: list[dict]) -> None:
    path = ROOT / "evals" / "dataset_triage.jsonl"
    path.parent.mkdir(exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for e in emails:
            row = {"name": f"email-{e['id']:02}", "query": e["body"],
                   "ground_truth": TRUTH_OVERRIDES.get(e["id"], GROUND_TRUTH[e["expected_label"]])}
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def save(name: str, obj) -> None:
    (DATA / name).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main() -> None:
    import sys; sys.stdout.reconfigure(encoding="utf-8")
    (DATA / "invoices").mkdir(exist_ok=True)
    clients = make_clients()
    suppliers = make_suppliers()
    invoices = make_supplier_invoices()
    for inv in invoices:
        write_pdf(inv, next(s for s in SUPPLIERS if s[0] == inv["supplier"]))
    emails = make_emails()
    save("emails.json", emails); save("clients.json", clients); save("suppliers.json", suppliers)
    save("supplier_invoices.json", invoices); save("inbox_stats.json", make_inbox_stats())
    overdue = write_overdue_xlsx(clients)
    write_eval_set(emails)
    n_inv = sum(len(c["invoices"]) for c in clients["clients"])
    print(f"emails.json: {len(emails)} emails")
    print(f"invoices/: {len(invoices)} PDFs, {len(suppliers)} suppliers")
    print(f"clients.json: {len(clients['clients'])} clients, {n_inv} invoices, {overdue} overdue")
    print(f"inbox_stats.json: {len(DAYS)} days")
    print(f"seed {SEED}")


if __name__ == "__main__":
    main()
