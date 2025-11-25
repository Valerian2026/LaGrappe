# payments/api/views.py
import json
from decimal import Decimal

import requests
from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404

from rest_framework import generics, status
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from payments.models import Payment, FlexpayBooking
from employes.models import Sale
from .serializers import (
    PaymentSerializer,
    FlexpayBookingSerializer,
    MobilePaymentCreateSerializer,
    CardPaymentCreateSerializer,
)


# ==========================
# Helpers
# ==========================

def _get_env(name, default=""):
    val = getattr(settings, name, None)
    return val if val else default


def _flexpay_headers():
    token = _get_env("FLEXPAY_TOKEN", "")
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


# ==========================
# API générique Payment
# ==========================

class MyPaymentsListView(generics.ListAPIView):
    """
    GET /api/payments/mine/
    -> Liste des paiements de l'utilisateur connecté.
    """
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user).order_by("-created_at")


class PaymentDetailView(generics.RetrieveAPIView):
    """
    GET /api/payments/<uuid:pk>/
    -> Détail d'un paiement (propriétaire seulement).
    """
    serializer_class = PaymentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Payment.objects.filter(user=self.request.user)


# ==========================
# API Flexpay Mobile Money
# ==========================

class FlexpayMobileInitView(APIView):
    """
    POST /api/payments/flexpay/mobile/
    Body JSON:
    {
      "amount": "15000",
      "msisdn": "089xxxxxxx",
      "currency": "CDF",
      "reference": "CMD-123",   # optionnel
      "sale_id": 1,             # optionnel
      "note": "Commande #123"   # optionnel
    }

    -> crée un Payment PENDING + appelle /api/rest/v1/paymentService
    -> renvoie le Payment + orderNumber
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = MobilePaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        amount: Decimal = data["amount"]
        if amount <= 0:
            return Response(
                {"ok": False, "error": "Montant invalide"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        msisdn_raw: str = data["msisdn"]
        msisdn = (msisdn_raw or "").strip()
        if not msisdn:
            return Response(
                {"ok": False, "error": "Numéro (msisdn) requis"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        currency = data.get("currency", "USD").upper()
        merchant_ref = (
            data.get("reference") or f"LG-{request.user.pk}"
        ).strip()

        sale_obj = None
        sale_id = data.get("sale_id")
        if sale_id:
            sale_obj = get_object_or_404(Sale, pk=sale_id)

        # Vérification de la config Flexpay
        base = _get_env("FLEXPAY_BASE_URL").rstrip("/")
        merchant = _get_env("FLEXPAY_MERCHANT")
        if not base or not merchant:
            return Response(
                {
                    "ok": False,
                    "error": "Configuration FlexPay incomplète : "
                             "FLEXPAY_BASE_URL ou FLEXPAY_MERCHANT manquant."
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        with transaction.atomic():
            pay = Payment.objects.create(
                user=request.user if request.user.is_authenticated else None,
                provider=Payment.Provider.FLEXPAY,
                msisdn=msisdn,
                amount=amount,
                currency=currency,
                status=Payment.Status.PENDING,
                merchant_ref=merchant_ref,
                note=data.get("note", ""),
                sale=sale_obj,
            )

        url = f"{base}/api/rest/v1/paymentService"
        callback_url = _get_env("FLEXPAY_CALLBACK_URL")  # /payments/flexpay/mobile/callback/

        payload = {
            "merchant": merchant,
            "type": "1",  # 1 = Mobile Money
            "reference": pay.merchant_ref,
            "phone": pay.msisdn.replace("+", ""),  # ex: 24389xxxxxxx
            "amount": str(pay.amount),
            "currency": pay.currency,
            "callbackUrl": callback_url,
        }

        # --- Appel Flexpay + gestion d'erreur plus verbeuse ---
        try:
            r = requests.post(
                url,
                headers=_flexpay_headers(),
                data=json.dumps(payload),
                timeout=30,
            )
        except Exception as e:
            pay.status = Payment.Status.FAILED
            pay.note = f"init error: {e}"
            pay.save(update_fields=["status", "note", "updated_at"])
            return Response(
                {"ok": False, "error": f"FlexPay indisponible: {e}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        content_type = r.headers.get("content-type", "")
        try:
            if content_type.startswith("application/json"):
                data_resp = r.json()
            else:
                data_resp = {
                    "status_code": r.status_code,
                    "raw": r.text[:500],
                    "message": "Réponse non-JSON renvoyée par FlexPay",
                }
        except Exception as e:
            data_resp = {
                "status_code": r.status_code,
                "raw": r.text[:500],
                "parse_error": str(e),
            }

        pay.raw_request = payload
        pay.raw_response = data_resp
        pay.order_number = str(data_resp.get("orderNumber") or "")
        pay.save(
            update_fields=["raw_request", "raw_response", "order_number", "updated_at"]
        )

        if str(data_resp.get("code")) == "0" and pay.order_number:
            return Response(
                {
                    "ok": True,
                    "payment": PaymentSerializer(pay, context={"request": request}).data,
                    "orderNumber": pay.order_number,
                },
                status=status.HTTP_201_CREATED,
            )
        else:
            pay.status = Payment.Status.FAILED
            pay.note = f"init failed: {data_resp}"
            pay.save(update_fields=["status", "note", "updated_at"])
            return Response(
                {"ok": False, "error": data_resp},
                status=status.HTTP_400_BAD_REQUEST,
            )


class FlexpayMobileCheckView(APIView):
    """
    GET /api/payments/flexpay/mobile/<order_number>/
    -> Vérifie l'état côté FlexPay (Payment Service /check)
       + synchronise le Payment local.
    """
    permission_classes = [IsAuthenticated]

    def get(self, request, order_number: str, *args, **kwargs):
        base = _get_env("FLEXPAY_BASE_URL").rstrip("/")
        if not base:
            return Response(
                {
                    "ok": False,
                    "error": "Configuration FlexPay incomplète : FLEXPAY_BASE_URL manquant."
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        url = f"{base}/api/rest/v1/check/{order_number}"

        try:
            r = requests.get(url, headers=_flexpay_headers(), timeout=30)
            data = r.json()
        except Exception as e:
            return Response(
                {"ok": False, "error": f"check error: {e}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        tx = (data or {}).get("transaction") or {}
        status_code = str(tx.get("status", ""))  # "0" success, "1" failed

        pay = Payment.objects.filter(order_number=order_number).first()
        if pay:
            if status_code == "0":
                pay.status = Payment.Status.SUCCESS
            elif status_code == "1":
                pay.status = Payment.Status.FAILED
            pay.raw_response = data
            pay.save(update_fields=["status", "raw_response", "updated_at"])

        return Response(
            {
                "ok": True,
                "remote": data,
                "payment": PaymentSerializer(pay).data if pay else None,
            }
        )


# ==========================
# API Flexpay Card (V2)
# ==========================

class FlexpayCardInitView(APIView):
    """
    POST /api/payments/flexpay/card/
    Body JSON:
    {
      "amount": "30",
      "currency": "USD",
      "description": "Paiement La Grappe",
      "reference": "CMD-123",
      "note": "optionnel"
    }

    -> Crée un Payment PENDING + appelle /v2/pay
       et renvoie l'URL de redirection carte.
    """
    permission_classes = [IsAuthenticated]

    def post(self, request, *args, **kwargs):
        serializer = CardPaymentCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        amount: Decimal = data["amount"]
        if amount <= 0:
            return Response(
                {"ok": False, "error": "Montant invalide"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        currency = data.get("currency", "USD").upper()
        description = (data.get("description") or "Payment La Grappe").strip()
        merchant_ref = (
            data.get("reference") or f"LG-CARD-{request.user.pk}"
        ).strip()

        # Vérification de config Flexpay côté carte
        base_card = _get_env("FLEXPAY_CARD_BASE_URL") or _get_env("FLEXPAY_BASE_URL")
        merchant = _get_env("FLEXPAY_MERCHANT")
        token = _get_env("FLEXPAY_TOKEN")
        if not base_card or not merchant or not token:
            return Response(
                {
                    "ok": False,
                    "error": "Configuration FlexPay carte incomplète : "
                             "FLEXPAY_CARD_BASE_URL/FLEXPAY_BASE_URL, FLEXPAY_MERCHANT ou FLEXPAY_TOKEN manquant."
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

        base_card = base_card.rstrip("/")

        with transaction.atomic():
            pay = Payment.objects.create(
                user=request.user if request.user.is_authenticated else None,
                provider=Payment.Provider.FLEXPAY,
                amount=amount,
                currency=currency,
                status=Payment.Status.PENDING,
                merchant_ref=merchant_ref,
                note=data.get("note", ""),
            )

        url = f"{base_card}/v2/pay"

        callback_url = (
            _get_env("FLEXPAY_CARD_CALLBACK_URL") or _get_env("FLEXPAY_CALLBACK_URL")
        )
        approve_url = _get_env(
            "FLEXPAY_CARD_APPROVE_URL", ""
        ).format(payment_id=str(pay.id))
        cancel_url = _get_env(
            "FLEXPAY_CARD_CANCEL_URL", ""
        ).format(payment_id=str(pay.id))
        decline_url = _get_env(
            "FLEXPAY_CARD_DECLINE_URL", ""
        ).format(payment_id=str(pay.id))

        payload = {
            "authorization": f"Bearer {token}",
            "merchant": merchant,
            "reference": pay.merchant_ref,
            "amount": str(pay.amount),
            "currency": pay.currency,
            "description": description,
            "callback_url": callback_url,
            "approve_url": approve_url,
            "cancel_url": cancel_url,
            "decline_url": decline_url,
        }

        try:
            r = requests.post(
                url,
                headers={"Content-Type": "application/json"},
                data=json.dumps(payload),
                timeout=30,
            )
        except Exception as e:
            pay.status = Payment.Status.FAILED
            pay.note = f"card init error: {e}"
            pay.save(update_fields=["status", "note", "updated_at"])
            return Response(
                {"ok": False, "error": f"Card gateway indisponible: {e}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        content_type = r.headers.get("content-type", "")
        try:
            if content_type.startswith("application/json"):
                data_resp = r.json()
            else:
                data_resp = {
                    "status_code": r.status_code,
                    "raw": r.text[:500],
                    "message": "Réponse non-JSON renvoyée par FlexPay (carte)",
                }
        except Exception as e:
            data_resp = {
                "status_code": r.status_code,
                "raw": r.text[:500],
                "parse_error": str(e),
            }

        pay.order_number = str(data_resp.get("orderNumber") or "")
        pay.raw_request = payload
        pay.raw_response = data_resp
        pay.save(
            update_fields=["order_number", "raw_request", "raw_response", "updated_at"]
        )

        if str(data_resp.get("code")) == "0":
            redirect_url = data_resp.get("url")
            return Response(
                {
                    "ok": True,
                    "payment": PaymentSerializer(
                        pay, context={"request": request}
                    ).data,
                    "redirect_url": redirect_url,
                    "orderNumber": pay.order_number,
                },
                status=status.HTTP_201_CREATED,
            )
        else:
            pay.status = Payment.Status.FAILED
            pay.note = f"card init failed: {data_resp}"
            pay.save(update_fields=["status", "note", "updated_at"])
            return Response(
                {"ok": False, "error": data_resp},
                status=status.HTTP_400_BAD_REQUEST,
            )
