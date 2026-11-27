from datetime import date
from decimal import Decimal
from invoices.matching import apply_statuses, check_line, find_discrepancies
from invoices.models import Invoice, InvoiceLine, POLine, PurchaseOrder, Supplier
from django.test import SimpleTestCase, TestCase

class MatchingTests(TestCase):
    def setUp(self):
        self.supplier = Supplier.objects.create(name="Wesco")
        self.po = PurchaseOrder.objects.create(
            po_number="PO-1", supplier=self.supplier,
            job_name="Test Job", created_at=date(2026, 11, 1))
        self.po_line = POLine.objects.create(
            purchase_order=self.po, sku="EMT-075", description="3/4in EMT",
            quantity=10, unit_price=Decimal("8.50"))

    def make_invoice(self, qty=10, price=Decimal("8.50"), with_po=True):
        inv = Invoice.objects.create(
            invoice_number="INV-1", supplier=self.supplier,
            purchase_order=self.po if with_po else None,
            invoice_date=date(2026, 11, 5), total=qty * price)
        if with_po:
            InvoiceLine.objects.create(
                invoice=inv, po_line=self.po_line, sku="EMT-075",
                description="3/4in EMT", quantity=qty, unit_price=price)
        return inv

    def codes(self):
        return [code for _, code, _ in find_discrepancies()]

    def test_matching_invoice_has_no_issues(self):
        self.make_invoice()
        self.assertEqual(self.codes(), [])

    def test_price_mismatch_is_flagged(self):
        self.make_invoice(price=Decimal("9.35"))
        self.assertEqual(self.codes(), ["PRICE"])

    def test_quantity_mismatch_is_flagged(self):
        self.make_invoice(qty=12)
        self.assertEqual(self.codes(), ["QTY"])

    def test_line_not_on_po_is_flagged(self):
        inv = self.make_invoice()
        InvoiceLine.objects.create(
            invoice=inv, po_line=None, sku="FREIGHT", description="Freight",
            quantity=1, unit_price=Decimal("75.00"))
        self.assertEqual(self.codes(), ["NOT_ON_PO"])

    def test_invoice_without_po_is_flagged(self):
        self.make_invoice(with_po=False)
        self.assertEqual(self.codes(), ["NO_PO"])

    def test_query_count_stays_constant(self):
        for _ in range(10):
            self.make_invoice()
        with self.assertNumQueries(3):
            find_discrepancies()

    def test_new_invoice_defaults_to_pending(self):
        inv = self.make_invoice()
        self.assertEqual(inv.status, Invoice.Status.PENDING)

    def test_clean_invoice_becomes_approved(self):
        inv=self.make_invoice()
        apply_statuses()
        inv.refresh_from_db() 
        self.assertEqual(inv.status, Invoice.Status.APPROVED)

    def test_bad_invoice_becomes_flagged(self):
        inv=self.make_invoice(price=5.00)
        apply_statuses()
        inv.refresh_from_db()
        self.assertEqual(self.codes(), ["PRICE"])

    def test_manual_approval_is_not_written(self):
        inv=self.make_invoice(price=5.00,with_po=False)
        inv.status=Invoice.Status.APPROVED
        inv.save()
        apply_statuses()
        inv.refresh_from_db()
        self.assertEqual(inv.status,Invoice.Status.APPROVED)

    def test_price_within_tolerance_not_flagged(self):
        inv=self.make_invoice(price=Decimal("8.51"))
        self.assertEqual(self.codes(),[])

    def test_price_just_over_tolerance_flagged(self):
        inv=self.make_invoice(price=Decimal("8.60"))
        self.assertEqual(self.codes(),["PRICE"])

    def test_price_exactly_at_tolerance_not_flagged(self):
        self.po_line.unit_price=Decimal("10.00")
        self.po_line.save()
        inv=self.make_invoice(price=Decimal("10.10"))
        inv.save()
        self.assertEqual(inv.status, Invoice.Status.PENDING)

    def test_try_page_flags_price(self):
        resp = self.client.post("/", {
            "po_quantity": 10, "po_unit_price": "8.50",
            "billed_quantity": 10, "billed_unit_price": "9.35", "tolerance_percent": "1",
        })
        self.assertContains(resp, "Flagged")

class CheckLineTests(SimpleTestCase):
    def test_within_tolerance_passes(self):
            self.assertEqual(check_line(10, Decimal("8.50"), 10, Decimal("8.51")), [])