# payments/views.py
import json
from decimal import Decimal

import requests
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse, HttpResponseBadRequest, HttpResponse
from django.shortcuts import get_object_or_404, render, redirect
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.conf import settings

from .models import Payment, FlexpayBooking
from .services.flexpay_client import FlexpayClient
from employes.models import Sale

User = get_user_model()


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────

def _system_user():
    try:
        return User.objects.get(username="system")
    except User.DoesNotExist:
        return None

def _get_env(name, default=""):
    val = getattr(settings, name, None)
    return val if val else default

def _flexpay_headers():
    token = _get_env("FLEXPAY_TOKEN", "")
    return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}


# ─────────────────────────────────────────────────────────────
# Vues succès / échec
# ─────────────────────────────────────────────────────────────

def payment_success(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    return render(request, "paiements/success.html", {"payment": payment})


def payment_failed(request, pk):
    payment = get_object_or_404(Payment, pk=pk)
    return render(request, "paiements/failed.html", {"payment": payment})


# ─────────────────────────────────────────────────────────────
# Flexpay : création réservation (booking) — EXISTANT
# ─────────────────────────────────────────────────────────────

@login_required
def flexpay_book(request):
    """
    POST /payments/flexpay/book/
    Champs requis: amount, msisdn, sale_id
    Optionnels: name (defaut 'Commande La Grappe'), deposit (0), days (30)
    """
    if request.method != "POST":
        return HttpResponseBadRequest("POST requis")

    try:
        amount = Decimal(request.POST.get("amount", "0"))
        msisdn = (request.POST.get("msisdn") or "").strip()
        name = (request.POST.get("name") or "Commande La Grappe").strip()
        deposit = Decimal(request.POST.get("deposit", "0"))
        days = int(request.POST.get("days", "30"))
        sale_id = request.POST.get("sale_id")
    except Exception:
        return HttpResponseBadRequest("Paramètres invalides")

    if amount <= 0 or deposit < 0 or not msisdn or not sale_id:
        return HttpResponseBadRequest("Paramètres invalides")

    sale_obj = get_object_or_404(Sale, pk=sale_id)

    payment = Payment.objects.create(
        user=request.user if request.user.is_authenticated else None,
        provider=Payment.Provider.FLEXPAY,
        msisdn=msisdn,
        amount=amount,
        status=Payment.Status.PENDING,
        sale=sale_obj,
        merchant_ref=str(sale_obj.pk),
    )

    client = FlexpayClient()
    resp = client.book(
        name=name,
        price=amount,
        msisdn=msisdn,
        deposit=deposit,
        days=days,
        email=getattr(request.user, "email", "") or "",
        first_name=getattr(request.user, "first_name", "") or "",
        last_name=getattr(request.user, "last_name", "") or "",
    )

    booking_ref = str(resp.get("booking_reference") or resp.get("bookingRef") or "")
    deadline = resp.get("deadline_date") or None

    FlexpayBooking.objects.create(
        payment=payment,
        booking_reference=booking_ref,
        product_name=name,
        product_price=amount,
        deposit=deposit,
        booking_days=days,
        deadline_date=deadline,
        status="pending",
    )

    return JsonResponse({
        "payment_id": str(payment.id),
        "booking_reference": booking_ref,
        "deadline_date": deadline,
        "raw": resp,
    })


# ─────────────────────────────────────────────────────────────
# Flexpay : validation online (OTP) — EXISTANT
# ─────────────────────────────────────────────────────────────

@login_required
def flexpay_validate_online(request):
    if request.method != "POST":
        return HttpResponseBadRequest("POST requis")

    receipt = (request.POST.get("receiptNumber") or "").strip()
    amount = (request.POST.get("checkoutAmount") or "").strip()
    if not receipt or not amount:
        return HttpResponseBadRequest("receiptNumber & checkoutAmount requis")

    client = FlexpayClient()
    init_resp = client.validate_online_init(receipt, amount)
    return JsonResponse({"step": "otp_requested", "raw": init_resp})


@login_required
def flexpay_validate_confirm(request):
    if request.method != "POST":
        return HttpResponseBadRequest("POST requis")

    receipt = (request.POST.get("receiptNumber") or "").strip()
    otp = (request.POST.get("otp") or "").strip()
    if not receipt or not otp:
        return HttpResponseBadRequest("receiptNumber & otp requis")

    client = FlexpayClient()
    ok_resp = client.validate_online_confirm(receipt, otp)
    return JsonResponse({"status": "validated", "raw": ok_resp})


# ─────────────────────────────────────────────────────────────
# Webhook Flexpay : complète la réservation — EXISTANT
# ─────────────────────────────────────────────────────────────

@csrf_exempt
def webhook_flexpay(request):
    if request.method != "POST":
        return HttpResponseBadRequest("POST requis")

    try:
        booking_ref = (request.POST.get("booking_code") or request.POST.get("booking_reference") or "").strip()
        total_paid = request.POST.get("totalPaidAmount", None)

        if not booking_ref:
            return HttpResponse(status=400)

        with transaction.atomic():
            fb = FlexpayBooking.objects.select_related("payment").select_for_update().get(
                booking_reference=booking_ref
            )

            if total_paid is not None:
                fb.available_amount = Decimal(total_paid)
            fb.status = "completed"
            fb.save(update_fields=["status", "available_amount", "updated_at"])

            pay = fb.payment
            pay.status = Payment.Status.SUCCESS
            pay.save(update_fields=["status", "updated_at"])

            sale = pay.sale
            if sale and sale.status != "VALIDATED":
                sale.status = "VALIDATED"
                who = getattr(sale, "seller", None) or _system_user()
                if hasattr(sale, "validated_by"):
                    sale.validated_by = who
                    sale.save(update_fields=["status", "validated_by", "updated_at"])
                else:
                    sale.save(update_fields=["status", "updated_at"])

    except FlexpayBooking.DoesNotExist:
        return HttpResponse(status=404)
    except Exception:
        return HttpResponse(status=400)

    return HttpResponse("OK")


# ─────────────────────────────────────────────────────────────
# NOUVEAU — PAYMENT SERVICE: MOBILE MONEY
# ─────────────────────────────────────────────────────────────

@require_POST
@login_required
def flexpay_mobile_pay(request):
    """
    POST fields: amount, msisdn, currency (USD|CDF, def=USD), reference (opt)
    Crée un Payment PENDING et lance le push Mobile Money.
    """
    try:
        amount = Decimal(request.POST.get("amount", "0"))
        msisdn = (request.POST.get("msisdn") or "").strip()
        currency = (request.POST.get("currency") or "USD").strip().upper()
        merchant_ref = (request.POST.get("reference") or f"LG-{request.user.pk}").strip()
    except Exception:
        return HttpResponseBadRequest("Paramètres invalides")

    if amount <= 0 or not msisdn:
        return HttpResponseBadRequest("Paramètres invalides")

    pay = Payment.objects.create(
        user=request.user if request.user.is_authenticated else None,
        provider=Payment.Provider.FLEXPAY,
        msisdn=msisdn,
        amount=amount,
        currency=currency,
        status=Payment.Status.PENDING,
        merchant_ref=merchant_ref,
    )

    base = _get_env("FLEXPAY_BASE_URL").rstrip("/")
    url = f"{base}/api/rest/v1/paymentService"
    callback_url = _get_env("FLEXPAY_CALLBACK_URL")  # /payments/flexpay/mobile/callback/
    merchant = _get_env("FLEXPAY_MERCHANT")

    payload = {
        "merchant": merchant,
        "type": "1",  # 1 = Mobile Money
        "reference": pay.merchant_ref,
        "phone": pay.msisdn.replace("+", ""),  # ex: 24389xxxxxxx
        "amount": str(pay.amount),
        "currency": pay.currency,
        "callbackUrl": callback_url,
    }

    try:
        r = requests.post(url, headers=_flexpay_headers(), data=json.dumps(payload), timeout=30)
        data = r.json() if r.headers.get("content-type","").startswith("application/json") else {}
    except Exception as e:
        pay.status = Payment.Status.FAILED
        pay.note = f"init error: {e}"
        pay.save(update_fields=["status", "note", "updated_at"])
        return JsonResponse({"ok": False, "error": "FlexPay indisponible"}, status=400)

    pay.raw_request = payload
    pay.raw_response = data
    pay.order_number = str(data.get("orderNumber") or "")
    pay.save(update_fields=["raw_request", "raw_response", "order_number", "updated_at"])

    if str(data.get("code")) == "0" and pay.order_number:
        return JsonResponse({"ok": True, "payment_id": str(pay.id), "orderNumber": pay.order_number})
    else:
        pay.status = Payment.Status.FAILED
        pay.note = f"init failed: {data}"
        pay.save(update_fields=["status", "note", "updated_at"])
        return JsonResponse({"ok": False, "error": data}, status=400)


@csrf_exempt
@require_POST
def flexpay_mobile_callback(request):
    """
    Callback JSON attendu: { code, reference, provider_reference, orderNumber }
    """
    try:
        data = json.loads(request.body.decode("utf-8"))
    except Exception:
        data = {k: v for k, v in request.POST.items()}

    code = str(data.get("code", ""))
    merchant_ref = str(data.get("reference", "")).strip()
    provider_ref = str(data.get("provider_reference", "")).strip()
    order_number = str(data.get("orderNumber", "")).strip()

    pay = None
    if order_number:
        pay = Payment.objects.filter(order_number=order_number).first()
    if not pay and merchant_ref:
        pay = Payment.objects.filter(merchant_ref=merchant_ref).first()
    if not pay:
        return HttpResponse(status=404)

    pay.provider_ref = provider_ref or pay.provider_ref
    pay.status = Payment.Status.SUCCESS if code == "0" else Payment.Status.FAILED
    pay.save(update_fields=["provider_ref", "status", "updated_at"])

    return HttpResponse("OK")


@login_required
def flexpay_mobile_check(request, order_number: str):
    """
    GET /payments/flexpay/mobile/check/<order_number>/
    Vérifie l'état côté FlexPay: /api/rest/v1/check/{orderNumber}
    """
    base = _get_env("FLEXPAY_BASE_URL").rstrip("/")
    url = f"{base}/api/rest/v1/check/{order_number}"
    try:
        r = requests.get(url, headers=_flexpay_headers(), timeout=30)
        data = r.json()
    except Exception as e:
        return JsonResponse({"ok": False, "error": f"check error: {e}"}, status=400)

    tx = (data or {}).get("transaction") or {}
    status_code = str(tx.get("status", ""))  # "0" success, "1" failed
    pay = Payment.objects.filter(order_number=order_number).first()
    if pay:
        if status_code == "0":
            pay.status = Payment.Status.SUCCESS
        elif status_code == "1":
            pay.status = Payment.Status.FAILED
        pay.save(update_fields=["status", "updated_at"])

    return JsonResponse({"ok": True, "raw": data})


# ─────────────────────────────────────────────────────────────
# NOUVEAU — PAYMENT SERVICE: CARD V2
# ─────────────────────────────────────────────────────────────

@require_POST
@login_required
def flexpay_card_pay(request):
    """
    POST: amount, currency (USD|CDF, def=USD), description (opt), reference (opt)
    Redirige l'utilisateur vers la page de paiement carte.
    """
    try:
        amount = Decimal(request.POST.get("amount", "0"))
        currency = (request.POST.get("currency") or "USD").strip().upper()
        description = (request.POST.get("description") or "Payment La Grappe").strip()
        merchant_ref = (request.POST.get("reference") or f"LG-CARD-{request.user.pk}").strip()
    except Exception:
        return HttpResponseBadRequest("Paramètres invalides")

    if amount <= 0:
        return HttpResponseBadRequest("Montant invalide")

    pay = Payment.objects.create(
        user=request.user if request.user.is_authenticated else None,
        provider=Payment.Provider.FLEXPAY,
        amount=amount,
        currency=currency,
        status=Payment.Status.PENDING,
        merchant_ref=merchant_ref,
    )

    base = _get_env("FLEXPAY_CARD_BASE_URL").rstrip("/")  # ex: https://cardpayment.xxx.cd
    url = f"{base}/v2/pay"
    merchant = _get_env("FLEXPAY_MERCHANT")
    token = _get_env("FLEXPAY_TOKEN")

    callback_url = _get_env("FLEXPAY_CARD_CALLBACK_URL") or _get_env("FLEXPAY_CALLBACK_URL")
    # Tu peux encoder l'ID Payment dans les URLs UI pour retours propres
    approve_url  = _get_env("FLEXPAY_CARD_APPROVE_URL", "").format(payment_id=str(pay.id))
    cancel_url   = _get_env("FLEXPAY_CARD_CANCEL_URL", "").format(payment_id=str(pay.id))
    decline_url  = _get_env("FLEXPAY_CARD_DECLINE_URL", "").format(payment_id=str(pay.id))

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
        r = requests.post(url, headers={"Content-Type": "application/json"}, data=json.dumps(payload), timeout=30)
        data = r.json()
    except Exception as e:
        pay.status = Payment.Status.FAILED
        pay.note = f"card init error: {e}"
        pay.save(update_fields=["status", "note", "updated_at"])
        return JsonResponse({"ok": False, "error": "Card gateway indisponible"}, status=400)

    pay.order_number = str(data.get("orderNumber") or "")
    redirect_url = str(data.get("url") or "")
    pay.raw_request = payload
    pay.raw_response = data
    pay.save(update_fields=["order_number", "raw_request", "raw_response", "updated_at"])

    if str(data.get("code")) == "0" and redirect_url:
        return redirect(redirect_url)
    else:
        pay.status = Payment.Status.FAILED
        pay.note = f"card init failed: {data}"
        pay.save(update_fields=["status", "note", "updated_at"])
        return JsonResponse({"ok": False, "error": data}, status=400)


@csrf_exempt
@require_POST
def flexpay_card_callback(request):
    """
    Callback JSON: { code, reference, provider_reference, orderNumber }
    """
    try:
        data = json.loads(request.body.decode("utf-8"))
    except Exception:
        data = {k: v for k, v in request.POST.items()}

    code = str(data.get("code", ""))
    merchant_ref = str(data.get("reference", "")).strip()
    provider_ref = str(data.get("provider_reference", "")).strip()
    order_number = str(data.get("orderNumber", "")).strip()

    pay = None
    if order_number:
        pay = Payment.objects.filter(order_number=order_number).first()
    if not pay and merchant_ref:
        pay = Payment.objects.filter(merchant_ref=merchant_ref).first()
    if not pay:
        return HttpResponse(status=404)

    pay.provider_ref = provider_ref or pay.provider_ref
    pay.status = Payment.Status.SUCCESS if code == "0" else Payment.Status.FAILED
    pay.save(update_fields=["provider_ref", "status", "updated_at"])

    return HttpResponse("OK")
