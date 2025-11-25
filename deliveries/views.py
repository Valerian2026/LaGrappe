# deliveries/views.py
from django.shortcuts import render, get_object_or_404, redirect
from .models import Delivery
from django.contrib import messages

def delivery_dashboard(request):
    deliveries = Delivery.objects.filter(delivery_person=request.user)
    return render(request, "deliveries/dashboard.html", {"deliveries": deliveries})

def validate_qr(request):
    if request.method == "POST":
        qr_value = request.POST.get("qr_code")
        delivery = get_object_or_404(Delivery, qr_code=qr_value)

        if delivery.status != "delivered":
            delivery.status = "delivered"
            delivery.save()
            messages.success(request, f"Commande {delivery.order_id} validée ✅")
        else:
            messages.warning(request, "Cette commande est déjà livrée.")

        return redirect("deliveries:dashboard")

    return render(request, "deliveries/validate.html")
