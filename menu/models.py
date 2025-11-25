from django.db import models
# menu/models.py
import uuid
from django.db import models
from django.utils.text import slugify

class Category(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField("Nom de la rubrique", max_length=120, unique=True)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    order = models.PositiveIntegerField("Ordre d’affichage", default=0)
    is_active = models.BooleanField("Active", default=True)

    class Meta:
        ordering = ["order", "name"]
        verbose_name = "Rubrique"
        verbose_name_plural = "Rubriques"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:140]
        super().save(*args, **kwargs)


class Dish(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name="dishes")
    name = models.CharField("Nom du plat", max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    description = models.TextField("Description", blank=True)
    price = models.DecimalField("Prix", max_digits=8, decimal_places=2)
    image = models.ImageField(upload_to="menu/dishes/", blank=True, null=True)
    is_available = models.BooleanField("Disponible", default=True)
    order = models.PositiveIntegerField("Ordre dans la rubrique", default=0)

    # 🔥 PROMOTION
    is_promo = models.BooleanField("En promotion", default=False)
    discount_percent = models.PositiveIntegerField("Réduction (%)", default=0)

    class Meta:
        ordering = ["order", "name"]
        unique_together = [("category", "name")]
        verbose_name = "Plat"
        verbose_name_plural = "Plats"

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)[:180]
        super().save(*args, **kwargs)

    @property
    def promo_price(self):
        if self.is_promo and self.discount_percent > 0:
            return round(self.price * (100 - self.discount_percent) / 100, 2)
        return self.price

"""class MenuCategory(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True)

    class Meta:
        verbose_name = "Catégorie du menu"
        verbose_name_plural = "Catégories du menu"

    def __str__(self):
        return self.name


class MenuItem(models.Model):
    category = models.ForeignKey(MenuCategory, on_delete=models.CASCADE, related_name="items")
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    image = models.ImageField(upload_to="menu/", blank=True, null=True)

    class Meta:
        verbose_name = "Article du menu"
        verbose_name_plural = "Articles du menu"
        ordering = ["category", "name"]

    def __str__(self):
        return f"{self.name} ({self.price}$)"
"""