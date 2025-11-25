# menu/views.py
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.core.paginator import Paginator
from django.views.decorators.http import require_POST
from django.db.models import Prefetch

from .models import Category, Dish
from .forms import CategoryForm, DishForm


# ----------- PAGE PUBLIQUE MENU (Category/Dish uniquement) -----------
from django.db.models import Prefetch
from django.contrib import messages
from django.shortcuts import render
from .models import Category, Dish

def menu_page(request):
    """
    Affiche toutes les rubriques actives et, pour chacune, ses plats disponibles.
    Inclut aussi une section dédiée aux plats en promotion.
    Fallback: si aucune rubrique active, on affiche toutes les rubriques pour éviter une page vide (utile en dev).
    """
    # Tous les plats disponibles
    available = Dish.objects.filter(is_available=True).order_by("order", "name")

    # 🔹 Sélection des plats en promotion
    promos = Dish.objects.filter(is_available=True, is_promo=True).order_by("order", "name")

    # 🔹 Rubriques actives
    qs = (
        Category.objects.filter(is_active=True)
        .order_by("order", "name")
        .prefetch_related(
            Prefetch("dishes", queryset=available, to_attr="available")
        )
    )
    categories = list(qs)

    # 🔹 Fallback (si aucune rubrique active)
    if not categories:
        qs = (
            Category.objects.all()
            .order_by("order", "name")
            .prefetch_related(
                Prefetch("dishes", queryset=available, to_attr="available")
            )
        )
        categories = list(qs)

    # 🔹 Bandeau debug pour les comptes staff
    if request.user.is_authenticated and request.user.is_staff:
        n_cat = len(categories)
        n_dishes = sum(len(getattr(c, "available", [])) for c in categories)
        n_promos = promos.count()
        messages.info(
            request,
            f"[DEBUG] rubriques={n_cat}, plats_disponibles={n_dishes}, promos={n_promos}"
        )

    # 🔹 Retour du rendu avec les promotions incluses
    return render(
        request,
        "menu/menu.html",
        {
            "categories": categories,
            "promos": promos,  # <-- ajouté ici
        },
    )


def is_staff(user):
    return user.is_authenticated and user.is_staff


# ------------------------ CRUD RUBRIQUES ------------------------
@login_required
@user_passes_test(is_staff)
def admin_category_list(request):
    qs = Category.objects.all().order_by("order", "name")
    paginator = Paginator(qs, 20)
    page = request.GET.get("page")
    categories = paginator.get_page(page)
    return render(request, "menu/admin_category_list.html", {"categories": categories})

@login_required
@user_passes_test(is_staff)
def admin_category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Rubrique créée.")
            return redirect("menu:admin_category_list")
        messages.error(request, "Veuillez corriger les erreurs.")
    else:
        form = CategoryForm()
    return render(request, "menu/admin_category_form.html", {"form": form, "mode": "create"})

@login_required
@user_passes_test(is_staff)
def admin_category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk)
    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category)
        if form.is_valid():
            form.save()
            messages.success(request, "Rubrique mise à jour.")
            return redirect("menu:admin_category_list")
        messages.error(request, "Veuillez corriger les erreurs.")
    else:
        form = CategoryForm(instance=category)
    return render(request, "menu/admin_category_form.html", {"form": form, "category": category, "mode": "edit"})

@login_required
@user_passes_test(is_staff)
@require_POST
def admin_category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk)
    title = category.name
    category.delete()
    messages.success(request, f"Rubrique « {title} » supprimée.")
    return redirect("menu:admin_category_list")


# -------------------------- CRUD PLATS --------------------------
@login_required
@user_passes_test(is_staff)
def admin_dish_list(request):
    qs = Dish.objects.select_related("category").order_by("category__order", "order", "name")
    cat = request.GET.get("category")
    if cat:
        qs = qs.filter(category_id=cat)
    paginator = Paginator(qs, 20)
    page = request.GET.get("page")
    dishes = paginator.get_page(page)
    categories = Category.objects.all().order_by("order", "name")
    return render(request, "menu/admin_dish_list.html",
                  {"dishes": dishes, "categories": categories, "active_category": cat})

@login_required
@user_passes_test(is_staff)
def admin_dish_create(request):
    if request.method == "POST":
        form = DishForm(request.POST, request.FILES)
        if form.is_valid():
            form.save()
            messages.success(request, "Plat créé.")
            return redirect("menu:admin_dish_list")
        messages.error(request, "Veuillez corriger les erreurs.")
    else:
        form = DishForm()
    return render(request, "menu/admin_dish_form.html", {"form": form, "mode": "create"})

@login_required
@user_passes_test(is_staff)
def admin_dish_edit(request, pk):
    dish = get_object_or_404(Dish, pk=pk)
    if request.method == "POST":
        form = DishForm(request.POST, request.FILES, instance=dish)
        if form.is_valid():
            form.save()
            messages.success(request, "Plat mis à jour.")
            return redirect("menu:admin_dish_list")
        messages.error(request, "Veuillez corriger les erreurs.")
    else:
        form = DishForm(instance=dish)
    return render(request, "menu/admin_dish_form.html", {"form": form, "dish": dish, "mode": "edit"})

@login_required
@user_passes_test(is_staff)
@require_POST
def admin_dish_delete(request, pk):
    dish = get_object_or_404(Dish, pk=pk)
    title = dish.name
    dish.delete()
    messages.success(request, f"Plat « {title} » supprimé.")
    return redirect("menu:admin_dish_list")
