# cart/forms.py
from django import forms

class UpdateItemForm(forms.Form):
    product_id = forms.UUIDField(widget=forms.HiddenInput)
    qty = forms.IntegerField(min_value=0, max_value=999)

class RemoveItemForm(forms.Form):
    product_id = forms.UUIDField(widget=forms.HiddenInput)

class CheckoutForm(forms.Form):
    """
    - methods peut contenir 'cash'/'flexpay' (codes) ou 'Cash'/'Flexpay' (labels).
    - Le formulaire normalise toujours les valeurs en codes: 'cash' | 'flexpay'.
    - msisdn est requis si payment_method == 'flexpay'.
    """
    payment_method = forms.ChoiceField(choices=(), widget=forms.RadioSelect, required=True)
    msisdn = forms.CharField(required=False)

    def __init__(self, *args, methods=None, **kwargs):
        super().__init__(*args, **kwargs)
        if methods is None:
            methods = ["cash", "flexpay"]

        normalized = []
        for m in methods:
            code = str(m).lower().strip()
            if code in ("cash", "flexpay"):
                label = "Cash" if code == "cash" else "Flexpay"
                normalized.append((code, label))
            else:
                # fallback: keep whatever came in
                normalized.append((code, str(m)))

        self.fields["payment_method"].choices = normalized

    def clean(self):
        data = super().clean()
        pm = (data.get("payment_method") or "").lower().strip()
        # normalize the cleaned value for downstream views
        if pm in ("cash", "flexpay"):
            data["payment_method"] = pm
        else:
            # force a validation error if something unexpected arrived
            self.add_error("payment_method", "Mode de paiement invalide.")

        # Flexpay => msisdn requis
        if data.get("payment_method") == "flexpay":
            msisdn = (data.get("msisdn") or "").strip()
            if not msisdn:
                self.add_error("msisdn", "Numéro Mobile Money requis pour Flexpay.")
            # (optionnel) petite validation format RDC (à adapter) :
            # import re
            # if not re.match(r"^(?:\+243|0)\d{9}$", msisdn):
            #     self.add_error("msisdn", "Numéro Mobile Money invalide (ex: 099xxxxxxx).")
            data["msisdn"] = msisdn
        return data
