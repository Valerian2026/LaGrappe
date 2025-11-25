# payments/api/serializers.py
from rest_framework import serializers
from payments.models import Payment, FlexpayBooking


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = [
            "id",
            "user",
            "provider",
            "msisdn",
            "amount",
            "currency",
            "status",
            "note",
            "sale",
            "provider_ref",
            "merchant_ref",
            "order_number",
            "raw_request",
            "raw_response",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "user",
            "provider",
            "status",
            "provider_ref",
            "merchant_ref",
            "order_number",
            "raw_request",
            "raw_response",
            "created_at",
            "updated_at",
        ]


class FlexpayBookingSerializer(serializers.ModelSerializer):
    payment = PaymentSerializer(read_only=True)

    class Meta:
        model = FlexpayBooking
        fields = [
            "id",
            "payment",
            "booking_reference",
            "product_name",
            "product_price",
            "deposit",
            "booking_days",
            "deadline_date",
            "available_amount",
            "status",
            "created_at",
            "updated_at",
        ]
        read_only_fields = [
            "id",
            "booking_reference",
            "available_amount",
            "status",
            "created_at",
            "updated_at",
        ]


# ==========================
# Serializers de requêtes
# ==========================

class MobilePaymentCreateSerializer(serializers.Serializer):
    """
    Pour initier un paiement Mobile Money (Payment Service Flexpay).
    """
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    msisdn = serializers.CharField(max_length=20)
    currency = serializers.ChoiceField(choices=("USD", "CDF"), default="USD")
    reference = serializers.CharField(
        max_length=64, required=False, allow_blank=True
    )  # merchant_ref
    sale_id = serializers.IntegerField(required=False)
    note = serializers.CharField(
        max_length=255, required=False, allow_blank=True
    )


class CardPaymentCreateSerializer(serializers.Serializer):
    """
    Pour initier un paiement Carte (Payment Service V2).
    """
    amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    currency = serializers.ChoiceField(choices=("USD", "CDF"), default="USD")
    description = serializers.CharField(
        max_length=255, required=False, allow_blank=True
    )
    reference = serializers.CharField(
        max_length=64, required=False, allow_blank=True
    )
    note = serializers.CharField(
        max_length=255, required=False, allow_blank=True
    )
