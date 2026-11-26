import random
from datetime import date, timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction

from invoices.models import Supplier, PurchaseOrder, POLine, Invoice, InvoiceLine

CATALOG = [
    ("EMT-075", "3/4in EMT conduit 10ft", Decimal("8.50")),
    ("EMT-CONN-050", "1/2in EMT set screw connector", Decimal("0.65")),
    ("THHN-12-BLK", "12 AWG THHN black 500ft", Decimal("89.00")),
    ("BOX-4SQ", "4in square box 2-1/8 deep", Decimal("3.20")),
    ("PVC-100", "1in PVC sch 40 10ft", Decimal("6.75")),
    ("STRUT-158", "1-5/8 strut channel 10ft", Decimal("24.00")),
]


class Command(BaseCommand):
    help = "Seed suppliers, POs and invoices, some with deliberate errors"

    @transaction.atomic
    def handle(self, *args, **options):
        random.seed(42)
        InvoiceLine.objects.all().delete()
        Invoice.objects.all().delete()
        POLine.objects.all().delete()
        PurchaseOrder.objects.all().delete()
        Supplier.objects.all().delete()

        suppliers = [Supplier.objects.create(name=n)
                     for n in ["Wesco", "Graybar", "CED", "Anixter", "Gescan"]]
        errors = {"price": 0, "qty": 0, "extra_line": 0, "no_po": 0}

        for i in range(1, 21):
            po = PurchaseOrder.objects.create(
                po_number=f"PO-{1000 + i}",
                supplier=random.choice(suppliers),
                job_name=random.choice(["Hospital Wing B", "Tower 3 Retrofit", "School Gym"]),
                created_at=date(2026, 10, 1) + timedelta(days=i),
            )
            lines = [
                POLine.objects.create(purchase_order=po, sku=sku, description=desc,
                                      quantity=random.randint(5, 200), unit_price=price)
                for sku, desc, price in random.sample(CATALOG, k=random.randint(2, 4))
            ]

            invoice = Invoice.objects.create(
                invoice_number=f"INV-{5000 + i}", supplier=po.supplier, purchase_order=po,
                invoice_date=po.created_at + timedelta(days=7), total=Decimal("0"),
            )
            mistake = random.choice([None, None, "price", "qty", "extra_line"])
            total = Decimal("0")

            for n, pl in enumerate(lines):
                qty, price = pl.quantity, pl.unit_price
                if n == 0 and mistake == "price":
                    price = (price * Decimal("1.10")).quantize(Decimal("0.01"))
                    errors["price"] += 1
                if n == 0 and mistake == "qty":
                    qty += 10
                    errors["qty"] += 1
                InvoiceLine.objects.create(invoice=invoice, po_line=pl, sku=pl.sku,
                                           description=pl.description,
                                           quantity=qty, unit_price=price)
                total += qty * price

            if mistake == "extra_line":
                InvoiceLine.objects.create(invoice=invoice, po_line=None, sku="FREIGHT",
                                           description="Freight charge",
                                           quantity=1, unit_price=Decimal("75.00"))
                total += Decimal("75.00")
                errors["extra_line"] += 1

            invoice.total = total
            invoice.save()

        Invoice.objects.create(invoice_number="INV-9999", supplier=suppliers[0],
                               purchase_order=None, invoice_date=date(2026, 11, 1),
                               total=Decimal("412.00"))
        errors["no_po"] += 1

        self.stdout.write(self.style.SUCCESS(
            f"Seeded 20 POs and 21 invoices. Planted errors: {errors}"))