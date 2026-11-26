from django.http import JsonResponse

from invoices.matching import find_discrepancies


def discrepancies(request):
    issues = [
        {"invoice": inv, "type": code, "detail": detail}
        for inv, code, detail in find_discrepancies()
    ]
    return JsonResponse({"count": len(issues), "issues": issues})
