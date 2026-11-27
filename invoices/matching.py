from invoices.models import Invoice
from django.db import transaction
from decimal import Decimal
PRICE_TOLERANCE = Decimal("0.01")
def find_discrepancies():
    issues = []
    invoices = (
        Invoice.objects
        .select_related("supplier", "purchase_order")   # one each → select
        .prefetch_related("lines__po_line")             # many lines, each with its PO line → prefetch
    )

    for inv in invoices:
        if inv.purchase_order is None:
            issues.append((inv.invoice_number, "NO_PO", "Invoice has no purchase order"))
            continue

        for line in inv.lines.all():
            pl = line.po_line
            if pl is None:
                issues.append((inv.invoice_number, "NOT_ON_PO", f"{line.sku} isn't on the PO"))
                continue
            for code in check_line(pl.quantity, pl.unit_price, line.quantity, line.unit_price):
                if code == "PRICE":
                    detail = f"{line.sku}: billed {line.unit_price}, PO says {pl.unit_price}"
                else:
                    detail = f"{line.sku}: billed qty {line.quantity}, PO says {pl.quantity}"
                issues.append((inv.invoice_number, code, detail))
    return issues

def apply_statuses():
    # 1. Which invoices have at least one issue?
    flagged_numbers = {inv for inv, code, detail in find_discrepancies()}

    with transaction.atomic():
        # 2. Pending invoices WITH issues → flagged
        flagged = Invoice.objects.filter(
            status=Invoice.Status.PENDING, invoice_number__in=flagged_numbers
        ).update(status=Invoice.Status.FLAGGED)

        approved = Invoice.objects.filter(
            status=Invoice.Status.PENDING
        ).update(status=Invoice.Status.APPROVED)
    return flagged, approved

def check_line(po_qty, po_price, billed_qty, billed_price, tolerance=PRICE_TOLERANCE):
    codes = []
    if abs(billed_price - po_price) > po_price * tolerance:
        codes.append("PRICE")
    if billed_qty != po_qty:
        codes.append("QTY")
    return codes