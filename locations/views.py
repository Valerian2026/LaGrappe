from django.shortcuts import render,redirect, get_object_or_404
from django.http import JsonResponse
from .models import Location
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from .forms import LocationForm


@staff_member_required
def admin_list(request):
    q = request.GET.get("q", "").strip()
    qs = Location.objects.all()
    if q:
        qs = qs.filter(name__icontains=q)
    return render(request, "locations/admin_list.html", {"locations": qs, "q": q})

@staff_member_required
def admin_create(request):
    if request.method == "POST":
        form = LocationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Emplacement créé.")
            return redirect("locations:admin_list")
    else:
        form = LocationForm()
    return render(request, "locations/admin_form.html", {"form": form, "title": "Créer un emplacement"})

@staff_member_required
def admin_edit(request, pk):
    loc = get_object_or_404(Location, pk=pk)
    if request.method == "POST":
        form = LocationForm(request.POST, instance=loc)
        if form.is_valid():
            form.save()
            messages.success(request, "Emplacement mis à jour.")
            return redirect("locations:admin_list")
    else:
        form = LocationForm(instance=loc)
    return render(request, "locations/admin_form.html", {"form": form, "title": f"Modifier : {loc.name}"})

@staff_member_required
def admin_delete(request, pk):
    loc = get_object_or_404(Location, pk=pk)
    if request.method == "POST":
        loc.delete()
        messages.success(request, "Emplacement supprimé.")
        return redirect("locations:admin_list")
    return render(request, "locations/admin_confirm_delete.html", {"loc": loc})

def index(request):
    # Liste publique des emplacements actifs
    points = Location.objects.filter(is_active=True, latitude__isnull=False, longitude__isnull=False)
    return render(request, "locations/index.html", {"points": points})

def detail(request, pk):
    loc = get_object_or_404(Location, pk=pk, is_active=True)
    return render(request, "locations/detail.html", {"loc": loc})

# Optionnel: API JSON pour la carte (si tu préfères charger en AJAX)
def api_points(request):
    qs = Location.objects.filter(is_active=True)
    data = [
        {
            "id": l.id,
            "name": l.name,
            "address": l.address,
            "city": l.city,
            "lat": float(l.latitude) if l.latitude is not None else None,
            "lng": float(l.longitude) if l.longitude is not None else None,
        }
        for l in qs
    ]
    return JsonResponse(data, safe=False)
