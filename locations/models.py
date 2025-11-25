from django.db import models
from django.urls import reverse

class Location(models.Model):
    name = models.CharField("Nom du point", max_length=150)
    address = models.CharField("Adresse", max_length=255, blank=True, default="")
    city = models.CharField("Ville", max_length=120, blank=True, default="")
    latitude = models.DecimalField("Latitude", max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField("Longitude", max_digits=9, decimal_places=6, null=True, blank=True)
    is_active = models.BooleanField("Actif", default=True)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse("locations:detail", args=[self.pk])
