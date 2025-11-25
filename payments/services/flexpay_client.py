import requests
from decimal import Decimal
from django.conf import settings


class FlexpayClient:
    """
    Client minimal Flexpay (Kenya) — endpoints principaux (C2B/SNBL).
    Flexpay attend des payloads multipart/form-data (files=...).
    """

    def __init__(self):
        base = getattr(settings, "FLEXPAY_BASE_URL", "https://staging.flexpay.co.ke")
        self.book_url = f"{base}/3Api/api/v1/book/flexpay/endpoint"
        self.validate_pos_url = f"{base}/3Api/api/v1/booking/validation"
        self.validate_online_url = f"{base}/3Api/api/v1/booking/validation/online"
        self.validate_otp_url = f"{base}/3Api/api/v1/booking/validation/otp"
        self.ipn_url = f"{base}/3Api/api/v1/booking/validation/ipn"

        self.api_key = settings.FLEXPAY_API_KEY
        self.api_secret = settings.FLEXPAY_API_SECRET

    @staticmethod
    def _as_form(data: dict):
        return {k: (None, str(v)) for k, v in data.items() if v is not None}

    def _post_form(self, url: str, data: dict, timeout=30):
        r = requests.post(url, files=self._as_form(data), timeout=timeout)
        r.raise_for_status()
        return r.json()

    def book(self, *, name, price, msisdn, deposit, days, email="", first_name="", last_name=""):
        payload = {
            "apiKey": self.api_key,
            "apiSecret": self.api_secret,
            "productName": name,
            "productPrice": Decimal(price),
            "phoneNumber": msisdn,
            "productDeposit": Decimal(deposit),
            "bookingDays": int(days),
            "paymentType": "MPESA",
            "email": email,
            "firstName": first_name,
            "lastName": last_name,
        }
        return self._post_form(self.book_url, payload)

    def validate_online_init(self, receipt_number, checkout_amount):
        payload = {
            "apiKey": self.api_key, "apiSecret": self.api_secret,
            "receiptNumber": receipt_number, "checkoutAmount": Decimal(checkout_amount),
        }
        return self._post_form(self.validate_online_url, payload)

    def validate_online_confirm(self, receipt_number, otp):
        payload = {
            "apiKey": self.api_key, "apiSecret": self.api_secret,
            "receiptNumber": receipt_number, "otp": otp,
        }
        return self._post_form(self.validate_otp_url, payload)
