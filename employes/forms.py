from django import forms
from .models import Sale
from locations.models import Location

class ChooseLocationForm(forms.Form):
    location = forms.ModelChoiceField(
        queryset=Location.objects.filter(is_active=True),
        label="Point d’activité",
        required=True
    )

class SaleForm(forms.ModelForm):
    class Meta:
        model = Sale
        #fields = ["amount", "payment_method", "note"]
        #labels = {
        #    "amount": "Montant",
        #    "payment_method": "Mode de paiement",
        #    "note": "Note",
        #}
        #widgets = {
        #    "note": forms.TextInput(attrs={"placeholder": "Ex. commande #123, client, etc."})
        #}
        fields = ["product", "quantity", "payment_method", "note"]
        labels = {
            "product": "Article",
            "quantity": "Nombre de pièces",
            "payment_method": "Mode de paiement",
            "note": "Note",
        }
        widgets = {
            "quantity": forms.NumberInput(attrs={"min": 1, "value": 1}),
        }
