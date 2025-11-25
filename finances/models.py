# finances/models.py
from django.db import models
from django.contrib.auth import get_user_model

User = get_user_model()

employee = models.ForeignKey(
    User,
    on_delete=models.PROTECT,
    related_name='fin_cash_ops',   # <- différent (si tu veux éviter tout risque)
)

class CashOperation(models.Model):
    """Opération de caisse (Entrée = vente / revenu, Sortie = dépense)."""
    TYPE_CHOICES = (
        ('IN', 'Entrée (vente / revenu)'),
        ('OUT', 'Sortie (dépense)'),
    )

    created_at = models.DateTimeField(auto_now_add=True)
    date = models.DateField(auto_now_add=True)
    employee = models.ForeignKey(
        User,
        on_delete=models.PROTECT,
        related_name='cash_ops',
        verbose_name="Employé"
    )
    op_type = models.CharField(max_length=3, choices=TYPE_CHOICES)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    payment_method = models.CharField(
        max_length=32,
        blank=True,
        default='cash',
        help_text="cash / mpesa / airtel / orange / card"
    )
    note = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        ordering = ['-created_at']
        verbose_name = "Opération de caisse"
        verbose_name_plural = "Opérations de caisse"

    def __str__(self):
        return f"{self.date} | {self.employee} | {self.op_type} | {self.amount}"


class Investor(models.Model):
    """Investisseur (prêteur)."""
    name = models.CharField(max_length=100)
    phone = models.CharField(max_length=50, blank=True, default='')
    email = models.EmailField(blank=True, default='')

    class Meta:
        ordering = ['name']
        verbose_name = "Investisseur"
        verbose_name_plural = "Investisseurs"

    def __str__(self):
        return self.name


class Debt(models.Model):
    """Dette contractée auprès d'un investisseur."""
    investor = models.ForeignKey(
        Investor,
        on_delete=models.CASCADE,
        related_name='debts'
    )
    principal = models.DecimalField(max_digits=12, decimal_places=2)
    start_date = models.DateField()
    rate_annual = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        default=0,
        help_text="Taux annuel en %, 0 si sans intérêt"
    )
    note = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        ordering = ['-id']
        verbose_name = "Dette"
        verbose_name_plural = "Dettes"

    def __str__(self):
        return f"Dette #{self.pk} – {self.investor.name}"

    @property
    def total_repaid(self):
        from django.db.models import Sum
        return self.repayments.aggregate(s=Sum('amount'))['s'] or 0

    @property
    def balance(self):
        # Simple: principal - remboursé (sans calcul d'intérêts)
        return self.principal - self.total_repaid


class Repayment(models.Model):
    """Remboursement d'une dette."""
    debt = models.ForeignKey(
        Debt,
        on_delete=models.CASCADE,
        related_name='repayments'
    )
    date = models.DateField(auto_now_add=True)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(
        max_length=32,
        blank=True,
        default='cash',
        help_text="cash / mpesa / airtel / orange / bank"
    )
    note = models.CharField(max_length=255, blank=True, default='')

    class Meta:
        ordering = ['-date', '-id']
        verbose_name = "Remboursement"
        verbose_name_plural = "Remboursements"

    def __str__(self):
        return f"Remboursement {self.amount} sur dette #{self.debt_id}"
