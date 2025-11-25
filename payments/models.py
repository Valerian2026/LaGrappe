import uuid
import re
from decimal import Decimal
from django.db import models
from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.urls import reverse

User = settings.AUTH_USER_MODEL


class Payment(models.Model):
    class Provider(models.TextChoices):
        FLEXPAY = "flexpay", "Flexpay (SNBL)"  # <- SEUL provider

    class Status(models.TextChoices):
        CREATED = "created", "Créé"
        PENDING = "pending", "En attente"
        SUCCESS = "success", "Succès"
        FAILED = "failed", "Échoué"
        CANCELLED = "cancelled", "Annulé"

    msisdn_validator = RegexValidator(
        regex=r"^(0|\+243|\+254)[0-9]{9,}$",
        message="Numéro au format 0XXXXXXXXX ou +243XXXXXXXXX ou +254XXXXXXXXX.",
    )

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        User, on_delete=models.SET_NULL, null=True, blank=True, related_name="payments"
    )

    provider = models.CharField(max_length=16, choices=Provider.choices, default=Provider.FLEXPAY, db_index=True)
    msisdn = models.CharField(max_length=20, blank=True, default="", validators=[msisdn_validator])
    amount = models.DecimalField(max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    currency = models.CharField(max_length=8, default="USD")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.CREATED, db_index=True)
    note = models.CharField(max_length=255, blank=True, default="")

    sale = models.ForeignKey(
        "employes.Sale",
        null=True, blank=True,
        on_delete=models.SET_NULL,
        related_name="payments",
    )

    # Réfs & logs
    provider_ref = models.CharField(max_length=64, blank=True, default="", db_index=True)
    merchant_ref = models.CharField(max_length=64, blank=True, default="", db_index=True)

    # NEW: order_number renvoyé par FlexPay (clé pour check/callback)
    order_number = models.CharField(max_length=64, blank=True, default="", db_index=True)

    raw_request = models.JSONField(null=True, blank=True)
    raw_response = models.JSONField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["provider", "status"]),
            models.Index(fields=["merchant_ref"]),
            models.Index(fields=["provider_ref"]),
            models.Index(fields=["order_number"]),  # NEW
        ]
        constraints = [
            models.UniqueConstraint(
                fields=["provider", "provider_ref"],
                condition=~models.Q(provider_ref=""),
                name="uniq_provider_ref_when_present",
            )
        ]

    def __str__(self):
        return f"Flexpay {self.amount} {self.currency} — {self.get_status_display()}"

    @property
    def is_success(self) -> bool:
        return self.status == self.Status.SUCCESS

    def get_absolute_url(self):
        return reverse("payments:success", kwargs={"pk": str(self.pk)})

    # Normalisation MSISDN simple
    def clean_msisdn(self, msisdn: str) -> str:
        if not msisdn:
            return ""
        s = re.sub(r"\s+", "", msisdn)
        if re.match(r"^0[0-9]{9}$", s):
            # Suppose RDC (+243). Adapte si besoin.
            return "+243" + s[1:]
        return s

    def save(self, *args, **kwargs):
        if self.msisdn:
            self.msisdn = self.clean_msisdn(self.msisdn)
        super().save(*args, **kwargs)


class FlexpayBooking(models.Model):
    """Réservation Flexpay (Save-Now-Buy-Later), liée 1-1 à un Payment."""
    payment = models.OneToOneField(Payment, on_delete=models.CASCADE, related_name="flexpay")
    booking_reference = models.CharField(max_length=64, unique=True)
    product_name = models.CharField(max_length=120)
    product_price = models.DecimalField(max_digits=12, decimal_places=2)
    deposit = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    booking_days = models.PositiveIntegerField(default=30)
    deadline_date = models.DateField(null=True, blank=True)
    available_amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0"))
    status = models.CharField(
        max_length=16,
        choices=[("pending", "En attente"), ("completed", "Terminé"), ("cancelled", "Annulé")],
        default="pending",
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.booking_reference} ({self.status})"
