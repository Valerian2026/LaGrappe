# cart/services.py
from django.contrib.auth import get_user_model
from django.db import transaction
from employes.models import Sale
from .utils import iter_cart_lines, cart_total, clear_cart
User = get_user_model()

def _default_web_seller():
    # 1) essaie un user dédié "websales"
    u = User.objects.filter(username="websales").first()
    if u:
        return u
    # 2) à défaut, prends le premier staff/manager
    u = User.objects.filter(is_staff=True).order_by("id").first()
    return u  # peut être None, mais on tente au max d'éviter None

@transaction.atomic
def create_sales_from_cart(request, *, payment_method: str, status: str, note: str = "", msisdn: str = ""):
    pm_code = PAYMENT_CODE[payment_method]
    if request.user.is_authenticated and request.user.is_staff:
        seller = request.user
    else:
        seller = _default_web_seller()

    created = []
    for line in iter_cart_lines(request):
        if line["qty"] <= 0:
            continue
        s = Sale.objects.create(
            seller=seller,                             # <--- toujours renseigné
            catalogue=line["catalogue"],
            article=line["name"],
            unit_price=line["unit_price"],
            quantity=line["qty"],
            amount=line["line_total"],
            payment_method=pm_code,
            status=status,
            note=note or (f"msisdn: {msisdn}" if msisdn else ""),
            validated_by=request.user if (status == "VALIDATED" and getattr(request.user, "is_staff", False)) else None,
        )
        created.append(s)
    return created
