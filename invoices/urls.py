from django.urls import path

from invoices import views

urlpatterns = [
    path("discrepancies/", views.discrepancies, name="discrepancies"),
]