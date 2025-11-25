# menu/templatetags/menu_extras.py
from django import template
from menu.models import Dish

register = template.Library()

@register.inclusion_tag("menu/partials/_promo_cards.html")
def promo_cards(limit=6):
    qs = (Dish.objects
          .filter(is_available=True, is_promo=True)
          .order_by("-discount_percent", "order", "name")[:limit])
    return {"promos": qs}   # <-- ICI: promos, pas dishes

@register.inclusion_tag("menu/partials/_product_cards.html")
def product_cards(limit=8):
    qs = (Dish.objects
          .filter(is_available=True, is_promo=False)
          .order_by("order", "name")[:limit])
    return {"dishes": qs}
