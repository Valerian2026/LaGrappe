# employes/urls.py
from django.urls import path
from . import views

app_name = "employes"

urlpatterns = [
    path("sales/me/", views.sales_me, name="sales_me"),              # NOUVEAU
    path("sales/<int:seller_id>/", views.sales_by_seller, name="sales_by_seller"),
    path("sales/<int:pk>/validate/", views.validate_sale, name="validate_sale"),  # pk == param de la vue
    path("sales/<int:seller_id>/export/", views.sales_by_seller_export, name="sales_by_seller_export"),
]
