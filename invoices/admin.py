from django.contrib import admin
from .models import Supplier, PurchaseOrder, POLine, Invoice, InvoiceLine


class POLineInline(admin.TabularInline):
    model = POLine
    extra = 0


@admin.register(PurchaseOrder)
class PurchaseOrderAdmin(admin.ModelAdmin):
    list_display = ("po_number", "supplier", "job_name", "status", "created_at")
    list_filter = ("status", "supplier")
    search_fields = ("po_number", "job_name")
    list_select_related = ("supplier",)
    inlines = [POLineInline]


class InvoiceLineInline(admin.TabularInline):
    model = InvoiceLine
    extra = 0


@admin.register(Invoice)
class InvoiceAdmin(admin.ModelAdmin):
    list_display = ("invoice_number", "supplier", "purchase_order", "invoice_date", "total","status")
    list_select_related = ("supplier", "purchase_order")
    list_filter=("status",)
    inlines = [InvoiceLineInline]


admin.site.register(Supplier)