from dataclasses import dataclass
from typing import Dict, Any
from django.conf import settings
from ..models import Payment

class UnknownProvider(Exception):
    pass

def get_client(key: str):
    key = (key or "").lower()
    if key == "mpesa":
        return MpesaProvider()
    if key == "airtel":
        return AirtelProvider()
    if key == "orange":
        return OrangeProvider()
    if key == "equity":
        return EquityProvider()
    if key == "rawbank":
        return RawbankProvider()
    raise UnknownProvider(key)

def parse_webhook(provider_key: str, request) -> Dict[str, Any]:
    """
    Normalise le webhook reçu en un dict commun:
    {
      "merchant_ref": "...",
      "provider_ref": "...",
      "status": "success|failed|pending",
      "raw": {payload complet}
    }
    """
    payload = _safe_json(request)
    provider_key = (provider_key or "").lower()

    # --- Exemple de normalisation (à adapter aux schémas réels) ---
    if provider_key == "mpesa":
        return {
            "merchant_ref": payload.get("merchant_reference") or payload.get("external_ref"),
            "provider_ref": payload.get("transaction_id"),
            "status": _normalize_status(payload.get("status")),
            "raw": payload,
        }
    if provider_key == "airtel":
        return {
            "merchant_ref": payload.get("reference") or payload.get("merchant_ref"),
            "provider_ref": payload.get("airtel_txn_id"),
            "status": _normalize_status(payload.get("status")),
            "raw": payload,
        }
    if provider_key == "orange":
        return {
            "merchant_ref": payload.get("order_id") or payload.get("merchant_ref"),
            "provider_ref": payload.get("om_txn"),
            "status": _normalize_status(payload.get("status")),
            "raw": payload,
        }
    if provider_key == "equity":
        return {
            "merchant_ref": payload.get("invoice") or payload.get("merchant_ref"),
            "provider_ref": payload.get("bank_ref"),
            "status": _normalize_status(payload.get("status")),
            "raw": payload,
        }
    if provider_key == "rawbank":
        return {
            "merchant_ref": payload.get("invoice") or payload.get("merchant_ref"),
            "provider_ref": payload.get("rbk_ref"),
            "status": _normalize_status(payload.get("status")),
            "raw": payload,
        }
    return {}

def _normalize_status(s: str) -> str:
    s = (s or "").lower()
    if s in ("success", "succeeded", "completed", "ok"):
        return "success"
    if s in ("pending", "processing", "initiated"):
        return "pending"
    return "failed"

def _safe_json(request):
    import json
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except Exception:
        return {}

# ============= Providers (stubs à relier au SDK/API réels) =============

@dataclass
class BaseProvider:
    def initiate(self, payment: Payment, callback_url: str) -> dict:
        """
        Retourne typiquement:
        {
          "provider_ref": "...",
          "redirect_url": "https://.../authorize/ABC"  (facultatif)
        }
        """
        raise NotImplementedError

class MpesaProvider(BaseProvider):
    def initiate(self, payment: Payment, callback_url: str) -> dict:
        # TODO: Auth M-Pesa (OAuth/Token), Lipa-na-M-PESA equivalent, STK Push ou USSD
        # Utiliser settings.MPESA_API_KEY / SECRET / SHORTCODE ...
        return {
            "provider_ref": f"MPESA-{payment.id}",
            # "redirect_url": ""  # le plus souvent push sur téléphone (STK/USSD)
        }

class AirtelProvider(BaseProvider):
    def initiate(self, payment: Payment, callback_url: str) -> dict:
        # TODO: OAuth Airtel, /merchant/v1/payments *exemple* selon doc
        return {
            "provider_ref": f"AIRTEL-{payment.id}",
            # "redirect_url": "https://airtel-money/authorize/..." si besoin
        }

class OrangeProvider(BaseProvider):
    def initiate(self, payment: Payment, callback_url: str) -> dict:
        # TODO: Orange Money Web Payment: init payment -> redirect_url
        return {
            "provider_ref": f"ORANGE-{payment.id}",
            "redirect_url": f"https://orange-money.example/checkout?ref={payment.id}"
        }

class EquityProvider(BaseProvider):
    def initiate(self, payment: Payment, callback_url: str) -> dict:
        # TODO: Equity (EazzyPay / Online Payment Gateway) — init + redirect
        return {
            "provider_ref": f"EQUITY-{payment.id}",
            "redirect_url": f"https://equity.example/pay?invoice={payment.id}"
        }

class RawbankProvider(BaseProvider):
    def initiate(self, payment: Payment, callback_url: str) -> dict:
        # TODO: Rawbank gateway — init + redirect
        return {
            "provider_ref": f"RAWBANK-{payment.id}",
            "redirect_url": f"https://rawbank.example/checkout?invoice={payment.id}"
        }
