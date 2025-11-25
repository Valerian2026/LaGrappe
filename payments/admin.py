from django.contrib import admin
from .models import Payment, FlexpayBooking


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("id", "provider", "msisdn", "amount", "currency", "status", "created_at")
    list_filter = ("status", "currency", "created_at")
    search_fields = ("id", "msisdn", "provider_ref", "merchant_ref")


@admin.register(FlexpayBooking)
class FlexpayBookingAdmin(admin.ModelAdmin):
    list_display = (
        "booking_reference",
        "status",
        "product_name",
        "product_price",
        "available_amount",
        "deadline_date",
        "payment",
        "created_at",
    )
    list_filter = ("status", "deadline_date", "created_at")
    search_fields = ("booking_reference", "product_name")
