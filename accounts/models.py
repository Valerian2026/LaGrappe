from django.conf import settings
from django.db import models, connection
from django.db.utils import OperationalError, ProgrammingError
from django.db.models.signals import post_save
from django.dispatch import receiver

class Profile(models.Model):
    class Roles(models.TextChoices):
        ADMIN = "ADMIN", "Administrateur"
        GERANT = "GERANT", "Gérant"
        EMPLOYE = "EMPLOYE", "Employé"
        LIVREUR = "LIVREUR", "Livreur"
        CLIENT = "CLIENT", "Client"

    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profile")
    role = models.CharField(max_length=10, choices=Roles.choices, default=Roles.EMPLOYE)

    def __str__(self):
        return f"{self.user.username} — {self.get_role_display()}"

@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_or_update_user_profile(sender, instance, created, **kwargs):
    # Pare-feu: si la table n'existe pas (avant migrations), on sort sans rien faire
    try:
        if "accounts_profile" not in connection.introspection.table_names():
            return
    except (OperationalError, ProgrammingError):
        return

    from .models import Profile  # import local pour éviter des effets de bord au démarrage

    try:
        if created:
            Profile.objects.get_or_create(user=instance)
        else:
            Profile.objects.get_or_create(user=instance)
    except (OperationalError, ProgrammingError):
        # Si la DB n'est pas prête (ex. pendant migrate), on ignore
        return
