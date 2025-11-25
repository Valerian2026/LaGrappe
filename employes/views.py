# employes/views.py
from django.contrib.auth.decorators import login_required, user_passes_test
from django.db.models import Q, Sum, Count, DecimalField, IntegerField, Value
from django.db.models.functions import Coalesce
from django.core.paginator import Paginator
from django.http import HttpResponse, HttpResponseForbidden
from django.shortcuts import get_object_or_404, render, redirect
from django.utils.dateparse import parse_date
from django.contrib.auth import get_user_model
from django.contrib import messages
from .models import Sale
import csv

User = get_user_model()

# --- utilitaire local : vider le panier de la session courante ---
def _clear_cart_session(session):
    session["cart"] = {}
    session["cart_total"] = "0.00"
    session.modified = True

def is_manager(user):
    # Adapte à ta logique si tu as un flag custom
    return bool(user and (user.is_staff or user.is_superuser))

# --- utilitaire commun : appliquer les filtres GET de façon robuste ---
def _apply_filters(qs, request):
    """
    Applique les filtres en ignorant explicitement 'Tous' / 'All' / ''.
    Filtres: start_date, end_date, payment_method, status, q
    """
    start_date_str = (request.GET.get("start_date") or "").strip()
    end_date_str   = (request.GET.get("end_date") or "").strip()
    payment_method = (request.GET.get("payment_method") or "").strip()
    status         = (request.GET.get("status") or "").strip()
    q              = (request.GET.get("q") or "").strip()

    start_date = parse_date(start_date_str) if start_date_str else None
    end_date   = parse_date(end_date_str) if end_date_str else None

    if start_date:
        qs = qs.filter(created_at__date__gte=start_date)
    if end_date:
        qs = qs.filter(created_at__date__lte=end_date)

    if payment_method and payment_method.lower() not in {"tous", "all"}:
        qs = qs.filter(payment_method=payment_method)

    if status and status.lower() not in {"tous", "all"}:
        qs = qs.filter(status=status)

    if q:
        qs = qs.filter(
            Q(article__icontains=q) |
            Q(catalogue__icontains=q) |
            Q(note__icontains=q)
        )

    return qs

@login_required
def sales_me(request):
    return redirect("employes:sales_by_seller", seller_id=request.user.pk)

@login_required
def sales_by_seller(request, seller_id):
    seller = get_object_or_404(User, pk=seller_id)

    # Non-manager : interdit de consulter la page d’un autre vendeur
    if not is_manager(request.user) and (request.user.pk != seller.pk):
        return HttpResponseForbidden("Accès refusé.")

    # Base queryset selon le rôle
    if is_manager(request.user):
        # Admin/manager : voit TOUTES les ventes
        base_qs = Sale.objects.all()
    else:
        # Utilisateur normal : que ses ventes (faites OU validées par lui)
        base_qs = Sale.objects.filter(
            Q(seller=request.user) | Q(validated_by=request.user)
        )

    qs = _apply_filters(base_qs.order_by("-created_at"), request)

    # Totaux agrégés
    agg = qs.aggregate(
        total_amount=Coalesce(
            Sum("amount"),
            Value(0),
            output_field=DecimalField(max_digits=12, decimal_places=2),
        ),
        total_count=Coalesce(
            Count("id"),
            Value(0),
            output_field=IntegerField(),
        ),
    )
    total_amount = agg["total_amount"]
    total_count  = agg["total_count"]

    # Pagination
    paginator = Paginator(qs, 25)
    page_obj = paginator.get_page(request.GET.get("page"))
    sales = page_obj.object_list

    ctx = {
        "seller": seller,                 # utilisé par ton template pour l’en-tête
        "is_manager": is_manager(request.user),
        "sales": sales,
        "page_obj": page_obj,
        "total_amount": total_amount,
        "total_count": total_count,
        # valeurs pour préremplir les filtres
        "start_date": (request.GET.get("start_date") or "").strip(),
        "end_date": (request.GET.get("end_date") or "").strip(),
        "payment_method": (request.GET.get("payment_method") or "").strip(),
        "status": (request.GET.get("status") or "").strip(),
        "q": (request.GET.get("q") or "").strip(),
    }
    return render(request, "employes/ventes_vendeur.html", ctx)

@login_required
@user_passes_test(is_manager)
def validate_sale(request, pk):
    """
    Valide la vente, affiche la page vendeur et vide le panier de la session courante.
    Ce bouton est généralement cliqué par le caissier/manager.
    """
    sale = get_object_or_404(Sale, pk=pk)
    sale.status = "VALIDATED"
    sale.validated_by = request.user
    try:
        sale.save(update_fields=["status", "validated_by", "updated_at"])
    except Exception:
        sale.save(update_fields=["status", "validated_by"])

    try:
        _clear_cart_session(request.session)
    except Exception:
        pass

    messages.success(
        request,
        f"Vente validée : {getattr(sale, 'article', 'Article')} (Montant {sale.amount}$). Le panier a été vidé."
    )
    return redirect("employes:sales_by_seller", seller_id=sale.seller_id)

@login_required
def sales_by_seller_export(request, seller_id):
    seller = get_object_or_404(User, pk=seller_id)

    # Non-manager : interdit d’exporter si ce n’est pas soi-même
    if not is_manager(request.user) and (request.user.pk != seller.pk):
        return HttpResponseForbidden("Accès refusé.")

    # Base queryset selon le rôle
    if is_manager(request.user):
        base_qs = Sale.objects.all()
        filename = "ventes_toutes.csv"
    else:
        base_qs = Sale.objects.filter(
            Q(seller=request.user) | Q(validated_by=request.user)
        )
        filename = f"ventes_{request.user.username}.csv"

    qs = _apply_filters(base_qs.order_by("-created_at"), request)

    # Export CSV (UTF-8)
    resp = HttpResponse(content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    writer = csv.writer(resp)
    writer.writerow(["Date", "Catalogue", "Article", "PU", "Qté", "Montant", "Paiement", "Statut", "Validé par"])

    for s in qs:
        payment_display = s.get_payment_method_display() if hasattr(s, "get_payment_method_display") else s.payment_method
        status_display  = s.get_status_display() if hasattr(s, "get_status_display") else s.status
        writer.writerow([
            s.created_at.strftime("%Y-%m-%d %H:%M"),
            getattr(s, "catalogue", ""),
            getattr(s, "article", ""),
            f"{getattr(s, 'unit_price', '')}",
            f"{getattr(s, 'quantity', '')}",
            f"{s.amount}",
            payment_display,
            status_display,
            getattr(getattr(s, "validated_by", None), "username", ""),
        ])
    return resp
