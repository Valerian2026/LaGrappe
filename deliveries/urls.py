from django.urls import path
from . import views

app_name = "deliveries"  # indispensable si tu utilises namespace=“deliveries” dans config/urls.py

urlpatterns = [
    path("", views.delivery_dashboard, name="dashboard"),
    path("scan/", views.validate_qr, name="validate"),
]
