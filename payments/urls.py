from django.urls import path
from . import views

app_name = "payments"

urlpatterns = [
    # --- Flexpay Save-Now-Buy-Later (tes endpoints existants) ---
    path("flexpay/book/", views.flexpay_book, name="flexpay_book"),
    path("flexpay/validate/online/", views.flexpay_validate_online, name="flexpay_validate_online"),
    path("flexpay/validate/confirm/", views.flexpay_validate_confirm, name="flexpay_validate_confirm"),
    path("webhook/flexpay/", views.webhook_flexpay, name="webhook_flexpay"),

    # --- Flexpay Mobile Money (Payment Service) ---
    path("flexpay/mobile/pay/", views.flexpay_mobile_pay, name="flexpay_mobile_pay"),
    path("flexpay/mobile/callback/", views.flexpay_mobile_callback, name="flexpay_mobile_callback"),
    path("flexpay/mobile/check/<str:order_number>/", views.flexpay_mobile_check, name="flexpay_mobile_check"),

    # --- Flexpay Card (Payment Service V2) ---
    path("flexpay/card/pay/", views.flexpay_card_pay, name="flexpay_card_pay"),
    path("flexpay/card/callback/", views.flexpay_card_callback, name="flexpay_card_callback"),

    # Pages de résultat
    path("success/<uuid:pk>/", views.payment_success, name="success"),
    path("failed/<uuid:pk>/", views.payment_failed, name="failed"),
]
