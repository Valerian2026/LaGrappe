# employes/models.py
from django.db import models
from django.conf import settings

User = settings.AUTH_USER_MODEL

class Sale(models.Model):
    PM_CHOICES = [
        ("CASH", "Espèces"),
        ("MOBILE", "Mobile Money"),
        ("CARD", "Carte"),
    ]
    STATUS_CHOICES = [
        ("PENDING", "En attente"),
        ("VALIDATED", "Validée"),
        ("REJECTED", "Rejetée"),
    ]

    # Qui a vendu (le vendeur)
    seller = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name="sales")

    # Détail article (snapshoot au moment de la vente)
    catalogue = models.CharField(max_length=120, blank=True, default="")
    article   = models.CharField(max_length=180, blank=True, default="")
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    quantity   = models.PositiveIntegerField(default=1)
    amount     = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    # Meta vente
    payment_method = models.CharField(max_length=10, choices=PM_CHOICES, blank=True, default="")
    status         = models.CharField(max_length=10, choices=STATUS_CHOICES, default="PENDING")
    note           = models.CharField(max_length=255, blank=True, default="")

    # Validation (manager / caissier…)
    validated_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="validated_sales")

    # Horodatage
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.article} x{self.quantity} — {self.amount}$ par {self.seller}"
