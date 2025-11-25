# cart/utils.py
from decimal import Decimal
from django.apps import apps

Product = apps.get_model('menu', 'Dish')  # remplace par ton modèle réel

def get_cart(request):
    # ex de structure: {"12": {"qty": 2, "price": "0.50", "name": "Riz", "catalogue": "Plats"}}
    return request.session.get("cart", {})

def iter_cart_lines(request):
    cart = get_cart(request)
    ids = [int(pid) for pid in cart.keys()]
    products = {p.id: p for p in Product.objects.filter(id__in=ids)}
    for pid, e in cart.items():
        qty = int(e.get("qty", 0))
        price = Decimal(str(e.get("price", "0")))
        prod = products.get(int(pid))
        yield {
            "product_id": int(pid),
            "product": prod,
            "catalogue": (e.get("catalogue") or getattr(getattr(prod, "category", None), "name", "")) or "",
            "name": e.get("name") or (getattr(prod, "name", f"Produit {pid}")),
            "qty": qty,
            "unit_price": price,
            "line_total": price * qty,
        }

def cart_total(request):
    return sum(l["line_total"] for l in iter_cart_lines(request))

def clear_cart(request):
    request.session["cart"] = {}
    request.session.modified = True
