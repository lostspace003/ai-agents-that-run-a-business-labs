"""Harbor's invoice rules: plain Python, no model. Change THRESHOLD for another client."""
from agents.invoice.extract import Invoice


THRESHOLD = 500.00                      # over this, Priya signs


def check(inv: Invoice, suppliers: list[dict], seen: set[str]) -> list[str]:
    problems: list[str] = []
    if inv.supplier not in {s["name"] for s in suppliers}:
        problems.append("unknown supplier")
    if inv.invoice_number in seen:
        problems.append("duplicate number")
    if inv.tax is None:
        problems.append("missing tax")
    if abs(sum(l.amount for l in inv.lines) + (inv.tax or 0) - inv.total) > 0.01:
        problems.append("lines do not add up")
    # empty list = clean
    return problems


# Order matters: a problem beats the threshold, so Priya only sees clean invoices.

def decide(inv: Invoice, problems: list[str], threshold: float = THRESHOLD) -> str:
    if problems:
        return "hold"
    if inv.total > threshold:
        return "priya"
    return "approved"


def reasons(inv: Invoice, problems: list[str], status: str, paid: dict[str, str],
            threshold: float = THRESHOLD) -> list[str]:
    """The words written to the approval row, with the detail a human needs."""
    detail = {"duplicate number": f"duplicate number (paid {paid.get(inv.invoice_number)})",
              "lines do not add up": f"lines do not add up ({sum(l.amount for l in inv.lines):.2f})"}
    out = [detail.get(p, p) for p in problems]
    return out + [f"over {threshold:.0f}"] if status == "priya" else out
