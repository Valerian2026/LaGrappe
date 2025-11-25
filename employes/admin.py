# employes/admin.py
from django.contrib import admin
from .models import Sale

@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ("created_at", "seller", "article", "quantity", "amount", "payment_method", "status", "validated_by")
    list_filter = ("payment_method", "status", "created_at")
    search_fields = ("article", "catalogue", "seller__username", "seller__first_name", "seller__last_name")
