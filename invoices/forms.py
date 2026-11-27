from decimal import Decimal
from django import forms


class LineCheckForm(forms.Form):
    po_quantity = forms.IntegerField(min_value=0, initial=10)
    po_unit_price = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0, initial=Decimal("8.50"))
    billed_quantity = forms.IntegerField(min_value=0, initial=10)
    billed_unit_price = forms.DecimalField(max_digits=10, decimal_places=2, min_value=0, initial=Decimal("8.51"))
    tolerance_percent = forms.DecimalField(max_digits=5, decimal_places=2, min_value=0, max_value=100,
                                           initial=Decimal("1.00"), required=False)