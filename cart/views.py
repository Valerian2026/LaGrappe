# cart/views.py
from decimal import Decimal
from django.apps import apps
from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import UpdateItemForm, RemoveItemForm, CheckoutForm
from employes.models import Sale  # <- modèle des ventes (app employes)

User = get_user_model()

# ===== Constantes session =====
CART_KEY = "cart"
TOTAL_KEY = "cart_total"
FLEXPAY_IDS_KEY = "flexpay_sale_ids"      # IDs des ventes créées (Flexpay)
FLEXPAY_SELLER_KEY = "flexpay_last_seller_id"


# ===== Helpers session =====
def _get_cart(session) -> dict:
    return session.get(CART_KEY, {})

def _set_cart(session, cart: dict) -> None:
    session[CART_KEY] = cart
    total = Decimal("0.00")
    for it in cart.values():
        total += Decimal(str(it["unit_price"])) * int(it["qty"])
    session[TOTAL_KEY] = str(total)
    session.modified = True

def _clear_cart(session) -> None:
    session[CART_KEY] = {}
    session[TOTAL_KEY] = "0.00"
    session.modified = True

def _get_total(session) -> Decimal:
    return Decimal(session.get(TOTAL_KEY, "0.00"))


# ===== Helpers domaine =====
def _product_model():
    """
    Essaie de retrouver ton modèle produit sans t'obliger à renommer.
    Adapte 'menu.Dish' si besoin.
    """
    for candidate in [("menu", "Dish"), ("menu", "Product"), ("products", "Product")]:
        try:
            return apps.get_model(*candidate)
        except Exception:
            continue
    raise LookupError(
        "Modèle produit introuvable (essayé: menu.Dish / menu.Product / products.Product)."
    )

def _get_price(p) -> Decimal:
    for field in ["promo_price", "price", "unit_price", "current_price"]:
        if hasattr(p, field):
            return Decimal(str(getattr(p, field)))
    raise AttributeError("Le produit ne possède pas de champ de prix compatible.")

def _is_employee(user) -> bool:
    return user.is_authenticated and (user.is_staff or user.groups.filter(name__iexact="employes").exists())

def _resolve_seller(request):
    """
    Retourne l'utilisateur vendeur à rattacher à la vente.
    - Employé connecté : request.user
    - Sinon : user 'websales' si présent, sinon premier staff, sinon None
    """
    if request.user.is_authenticated and request.user.is_staff:
        return request.user
    u = User.objects.filter(username="websales").first()
    if u:
        return u
    u = User.objects.filter(is_staff=True).order_by("id").first()
    return u


# ===== Page Panier =====
def cart_detail(request):
    """
    Rend la page panier 100% serveur.
    """
    try:
        cart = _get_cart(request.session)
        Product = _product_model()

        product_ids = list(cart.keys())  # clés = str(pk)
        products = {str(p.pk): p for p in Product.objects.filter(pk__in=product_ids)}

        items = []
        for pid_str, data in cart.items():
            p = products.get(pid_str)
            if not p:
                continue
            unit = Decimal(str(data["unit_price"]))
            qty = int(data["qty"])
            items.append({
                "product": p,
                "qty": qty,
                "unit_price": unit,
                "line_total": unit * qty,
                "product_id": pid_str,   # string (UUID en texte possible)
            })

        total = _get_total(request.session)
        # 👉 Tous les utilisateurs voient Cash & Flexpay
        checkout_form = CheckoutForm(methods=["Cash", "Flexpay"])

        context = {
            "items": items,
            "total": total,
            "update_form": UpdateItemForm(),
            "remove_form": RemoveItemForm(),
            "checkout_form": checkout_form,
            "is_employee": _is_employee(request.user),
        }
        return render(request, "cart/detail.html", context)

    except Exception as e:
        messages.error(request, f"Erreur panier: {e}")
        return render(request, "cart/detail.html", {
            "items": [],
            "total": Decimal("0.00"),
            "update_form": UpdateItemForm(),
            "remove_form": RemoveItemForm(),
            "checkout_form": CheckoutForm(methods=["Cash", "Flexpay"]),
            "is_employee": _is_employee(request.user),
        })


# ===== Mutations Panier =====
@require_POST
def cart_add(request, product_id):
    """
    product_id peut être UUID.
    Reste sur la page d’origine si possible (HTTP_REFERER), sinon redirige vers le panier.
    """
    Product = _product_model()
    p = get_object_or_404(Product, pk=product_id)
    price = _get_price(p)

    cart = _get_cart(request.session)
    key = str(p.pk)
    if key in cart:
        cart[key]["qty"] = int(cart[key]["qty"]) + 1
    else:
        cart[key] = {"name": getattr(p, "name", str(p)), "unit_price": str(price), "qty": 1}

    _set_cart(request.session, cart)
    messages.success(request, "Article ajouté au panier.")
    return redirect(request.META.get("HTTP_REFERER") or "cart:detail")

@require_POST
def cart_update(request):
    form = UpdateItemForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest("Formulaire invalide")

    product_id = form.cleaned_data["product_id"]  # UUID ou int
    qty = form.cleaned_data["qty"]
    key = str(product_id)

    cart = _get_cart(request.session)
    if qty <= 0:
        cart.pop(key, None)
    else:
        Product = _product_model()
        p = get_object_or_404(Product, pk=product_id)
        price = _get_price(p)
        cart[key] = {"name": getattr(p, "name", str(p)), "unit_price": str(price), "qty": qty}

    _set_cart(request.session, cart)
    messages.success(request, "Panier mis à jour.")
    return redirect("cart:detail")

@require_POST
def cart_remove(request):
    form = RemoveItemForm(request.POST)
    if not form.is_valid():
        return HttpResponseBadRequest("Formulaire invalide")

    key = str(form.cleaned_data["product_id"])  # UUID -> string
    cart = _get_cart(request.session)
    cart.pop(key, None)
    _set_cart(request.session, cart)
    messages.info(request, "Article retiré.")
    return redirect("cart:detail")

@require_POST
def cart_clear(request):
    _clear_cart(request.session)
    messages.info(request, "Panier vidé.")
    return redirect("cart:detail")


# ===== Création des ventes depuis le panier =====
def _iter_cart_as_sales_lines(request):
    """
    Itère le panier et renvoie des dicts prêts pour Sale(...)
    """
    cart = _get_cart(request.session)
    Product = _product_model()
    product_ids = list(cart.keys())
    products = {str(p.pk): p for p in Product.objects.filter(pk__in=product_ids)}

    for pid_str, data in cart.items():
        p = products.get(pid_str)
        if not p:
            continue
        qty = int(data["qty"])
        unit = Decimal(str(data["unit_price"]))
        if qty <= 0:
            continue
        yield {
            "catalogue": getattr(getattr(p, "category", None), "name", "") or "",
            "article": getattr(p, "name", str(p)),
            "unit_price": unit,
            "quantity": qty,
            "amount": unit * qty,
        }


# ===== Checkout : Cash & Flexpay =====
@require_POST
@transaction.atomic
def checkout(request):
    """
    - Cash: crée ventes VALIDATED, vide panier, redirige tableau employé.
    - Flexpay: crée ventes PENDING, stocke IDs en session, redirige page d'attente.
    """
    cart = _get_cart(request.session)
    if not cart or _get_total(request.session) <= Decimal("0.00"):
        messages.error(request, "Votre panier est vide.")
        return redirect("cart:detail")

    # Tous ont Cash & Flexpay
    form = CheckoutForm(request.POST, methods=["Cash", "Flexpay"])
    if not form.is_valid():
        messages.error(request, "Choix de paiement invalide.")
        return redirect("cart:detail")

    method_label = form.cleaned_data["payment_method"]  # "Cash" | "Flexpay"
    method = method_label.lower()                       # "cash" | "flexpay"
    msisdn = (request.POST.get("msisdn") or "").strip()

    # Règle de mapping vers codes du modèle Sale
    if method == "cash":
        pm_code = "CASH"
        target_status = "VALIDATED"
    else:
        pm_code = "MOBILE"   # Flexpay = Mobile Money
        target_status = "PENDING"

    seller = _resolve_seller(request)

    # Crée les ventes (une par ligne panier)
    created_ids = []
    for line in _iter_cart_as_sales_lines(request):
        s = Sale.objects.create(
            seller=seller,
            catalogue=line["catalogue"],
            article=line["article"],
            unit_price=line["unit_price"],
            quantity=line["quantity"],
            amount=line["amount"],
            payment_method=pm_code,
            status=target_status,
            #validated_by=(request.user if (target_status == "VALIDATED" and _is_employee(request.user)) else None),
            validated_by=(request.user ),
            note=(f"msisdn: {msisdn}" if (method == "flexpay" and msisdn) else ""),
        )
        created_ids.append(str(s.pk))

    # Cash => on vide le panier et on redirige de suite
    if method == "cash":
        _clear_cart(request.session)
        messages.success(request, "Paiement cash enregistré, commande validée.")
        # Redirige vers le tableau des ventes du vendeur
        return redirect("employes:sales_by_seller", seller_id=(request.user.pk if request.user.is_authenticated else (seller.pk if seller else 0)))

    # Flexpay => numéro requis
    if not msisdn:
        messages.warning(request, "Numéro Mobile Money requis pour Flexpay.")
        return redirect("cart:detail")

    # Stocke les IDs pour la confirmation
    request.session[FLEXPAY_IDS_KEY] = created_ids
    request.session[FLEXPAY_SELLER_KEY] = (request.user.pk if request.user.is_authenticated else (seller.pk if seller else None))
    request.session.modified = True

    # (Ici tu peux déclencher l'init réelle Flexpay et rediriger)
    return redirect("cart:flexpay_wait")


def flexpay_wait(request):
    """
    Page d'attente : invite l'utilisateur à valider l'OTP et cliquer "J'ai payé".
    """
    return render(request, "cart/flexpay_wait.html")


@transaction.atomic
def flexpay_confirm(request):
    """
    Confirmation manuelle (démo). En prod: webhook Flexpay qui met à jour la vente,
    puis redirection vers cette vue (ou une page de succès) pour vider le panier.
    """
    ids = request.session.pop(FLEXPAY_IDS_KEY, [])
    if ids:
        # Valide uniquement les ventes créées pour cette session
        Sale.objects.filter(pk__in=ids).update(
            status="VALIDATED",
            validated_by=(request.user )
            #validated_by=(request.user if _is_employee(request.user) else None)
        )
        _clear_cart(request.session)
        messages.success(request, "Paiement Flexpay confirmé, commande validée.")
    else:
        messages.warning(request, "Aucune vente en attente trouvée pour cette session.")

    seller_id = request.session.pop(FLEXPAY_SELLER_KEY, None)
    if not seller_id and request.user.is_authenticated:
        seller_id = request.user.pk

    if seller_id:
        return redirect("employes:sales_by_seller", seller_id=seller_id)
    return redirect("cart:detail")
