from django.urls import path
from . import views

app_name = "cart"

urlpatterns = [
    # 🛒 Gestion du panier
    path("", views.cart_detail, name="detail"),
    path("add/<uuid:product_id>/", views.cart_add, name="add"),  # UUID ou int selon ton modèle
    path("update/", views.cart_update, name="update"),
    path("remove/", views.cart_remove, name="remove"),
    path("clear/", views.cart_clear, name="clear"),

    # 💳 Paiement & commandes
    path("checkout/", views.checkout, name="checkout"),

    # 🔄 Flux Flexpay (paiement mobile)
    path("flexpay/wait/", views.flexpay_wait, name="flexpay_wait"),
    path("flexpay/confirm/", views.flexpay_confirm, name="flexpay_confirm"),
]
