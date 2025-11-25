# menu/forms.py
from django import forms
from decimal import Decimal, InvalidOperation
from .models import Category, Dish

class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["name", "order", "is_active"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Ex: Petit déjeuner"}),
            "order": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "is_active": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }

class DishForm(forms.ModelForm):
    class Meta:
        model = Dish
        fields = [
            "category", "name", "description", "price", "order",
            "is_available", "is_promo", "discount_percent", "image",
        ]
        localized_fields = ("price",)
        widgets = {
            "category": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Nom du plat"}),
            "description": forms.Textarea(attrs={"class": "form-control", "rows": 3, "placeholder": "Description (optionnel)"}),
            "price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0", "inputmode": "decimal", "placeholder": "0,00 ou 0.00"}),
            "order": forms.NumberInput(attrs={"class": "form-control", "min": 0}),
            "is_available": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "is_promo": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "discount_percent": forms.NumberInput(attrs={"class": "form-control", "min": 0, "max": 100, "step": 1, "placeholder": "Ex: 10 pour -10%"}),
            "image": forms.ClearableFileInput(attrs={"class": "form-control"}),
        }

    def clean_price(self):
        raw = self.data.get(self.add_prefix("price"), "")
        if raw is None:
            raise forms.ValidationError("Indiquez un prix.")
        raw_norm = raw.replace(",", ".").strip()
        try:
            value = Decimal(raw_norm)
        except (InvalidOperation, TypeError):
            raise forms.ValidationError("Prix invalide. Utilisez un nombre (ex: 12,34).")
        if value <= 0:
            raise forms.ValidationError("Le prix doit être strictement positif.")
        return value

    def clean(self):
        cleaned = super().clean()
        is_promo = cleaned.get("is_promo")
        discount = cleaned.get("discount_percent")

        if is_promo:
            if discount is None:
                self.add_error("discount_percent", "Indiquez le pourcentage de réduction.")
            else:
                try:
                    d = int(discount)
                except (TypeError, ValueError):
                    self.add_error("discount_percent", "La réduction doit être un entier entre 1 et 100.")
                else:
                    if not (1 <= d <= 100):
                        self.add_error("discount_percent", "La réduction doit être entre 1 et 100.")
        else:
            cleaned["discount_percent"] = 0

        return cleaned
