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

            difference = line.unit_price - pl.unit_price
            size = abs(difference)
            allowed = pl.unit_price * PRICE_TOLERANCE

            if size > allowed:
                issues.append((inv.invoice_number, "PRICE",
                               f"{line.sku}: billed {line.unit_price}, PO says {pl.unit_price}"))
            if line.quantity != pl.quantity:
                issues.append((inv.invoice_number, "QTY",
                               f"{line.sku}: billed {line.quantity}, PO says {pl.quantity}"))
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