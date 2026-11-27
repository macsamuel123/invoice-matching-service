from django.http import JsonResponse

from invoices.matching import find_discrepancies,PRICE_TOLERANCE, check_line
from django.shortcuts import render
from invoices.forms import LineCheckForm



def try_matcher(request):
    form = LineCheckForm(request.POST or None)
    result = None
    if request.method == "POST" and form.is_valid():
        d = form.cleaned_data
        pct = d["tolerance_percent"]
        tolerance = pct / 100 if pct is not None else PRICE_TOLERANCE
        codes = check_line(d["po_quantity"], d["po_unit_price"],
                           d["billed_quantity"], d["billed_unit_price"], tolerance)
        result = {"status": "Flagged" if codes else "Approved", "codes": codes}
    return render(request, "invoices/try.html", {"form": form, "result": result})

def discrepancies(request):
    issues = [
        {"invoice": inv, "type": code, "detail": detail}
        for inv, code, detail in find_discrepancies()
    ]
    return JsonResponse({"count": len(issues), "issues": issues})
