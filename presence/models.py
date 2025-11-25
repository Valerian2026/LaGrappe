# presence/models.py
from django.conf import settings
from django.db import models
from django.utils import timezone


class Attendance(models.Model):
    class Status(models.TextChoices):
        PRESENT = "PRESENT", "Présent"
        LEAVE   = "LEAVE",   "Congé"
        ABSENT  = "ABSENT",  "Absent"

    # Employé lié au compte
    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="attendances",
    )

    # Nom saisi manuellement (prioritaire à l'affichage)
    employee_name = models.CharField(max_length=150, blank=True, default="")

    # Jour travaillé
    work_date = models.DateField()

    # Statut du jour
    status = models.CharField(
        max_length=16,
        choices=Status.choices,
        default=Status.PRESENT,
    )

    # Heures réelles d'entrée/sortie (date + heure)
    check_in  = models.DateTimeField(null=True, blank=True)
    check_out = models.DateTimeField(null=True, blank=True)

    # Heures attendues (heure seule)
    expected_start = models.TimeField(null=True, blank=True)
    expected_end   = models.TimeField(null=True, blank=True)

    # Extension (site / boutique / local), FK en chaîne pour éviter les imports circulaires
    extension = models.ForeignKey(
        "locations.Location",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    # Notes libres
    notes = models.TextField(blank=True, default="")

    class Meta:
        verbose_name = "Pointage"
        verbose_name_plural = "Pointages"
        unique_together = ("employee", "work_date")
        ordering = ("-work_date", "-check_in")
        indexes = [
            models.Index(fields=["work_date"]),
            models.Index(fields=["status"]),
        ]

    # ---- Propriétés utiles pour l'affichage / admin / templates ----

    @property
    def display_employee_name(self) -> str:
        """
        Affiche en priorité le nom saisi manuellement, sinon le nom complet
        ou le nom d'utilisateur du compte.
        """
        if self.employee_name:
            return self.employee_name
        # get_full_name peut ne rien renvoyer selon le User Model
        full = getattr(self.employee, "get_full_name", lambda: "")() or ""
        return full or getattr(self.employee, "username", "—")

    @property
    def worked_minutes(self) -> int:
        """
        Minutes réellement travaillées.
        - Si check_in et check_out présents: différence stricte.
        - Sinon: 0 (sûr pour l'affichage et les agrégations simples).
        """
        if self.check_in and self.check_out:
            delta = self.check_out - self.check_in
            return max(0, int(delta.total_seconds() // 60))
        return 0

    @property
    def worked_hours(self) -> str:
        """
        Représentation compacte basée sur worked_minutes, ex: '3h25'.
        Renvoie une chaîne vide si aucune durée.
        """
        mins = self.worked_minutes
        if not mins:
            return ""
        h, m = divmod(mins, 60)
        return f"{h}h{m:02d}"

    @property
    def is_late(self) -> bool:
        """
        True si l'heure d'entrée réelle est après l'heure attendue.
        Si l'une des valeurs manque, on considère 'pas en retard'.
        """
        try:
            if self.expected_start and self.check_in:
                return self.check_in.time() > self.expected_start
        except Exception:
            pass
        return False

    def __str__(self) -> str:
        return f"{self.display_employee_name} — {self.work_date} — {self.get_status_display()}"
