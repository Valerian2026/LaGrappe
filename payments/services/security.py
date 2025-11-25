import hmac, hashlib
from django.conf import settings

def _get_secret_for(provider_key: str) -> str:
    provider_key = (provider_key or "").lower()
    # Lis la bonne clé secrète depuis tes variables d’environnement
    mapping = {
        "mpesa": getattr(settings, "MPESA_WEBHOOK_SECRET", ""),
        "airtel": getattr(settings, "AIRTEL_WEBHOOK_SECRET", ""),
        "orange": getattr(settings, "ORANGE_WEBHOOK_SECRET", ""),
        "equity": getattr(settings, "EQUITY_WEBHOOK_SECRET", ""),
        "rawbank": getattr(settings, "RAWBANK_WEBHOOK_SECRET", ""),
    }
    return mapping.get(provider_key, "")

def is_valid_signature(request, provider_key: str) -> bool:
    # Exemple générique: header 'X-Signature' = HMAC_SHA256(body, secret)
    provided_sig = request.headers.get("X-Signature", "")
    secret = _get_secret_for(provider_key)
    if not secret:
        # Si l’opérateur n’envoie pas de signature, tu peux relâcher à True
        # mais c’est moins sécurisé. Préfère True seulement en sandbox.
        return True

    computed = hmac.new(
        key=secret.encode("utf-8"),
        msg=request.body,
        digestmod=hashlib.sha256
    ).hexdigest()
    # Compare timing-safe
    return hmac.compare_digest(provided_sig, computed)
