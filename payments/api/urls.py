# payments/api/urls.py
from django.urls import path
from . import views

app_name = "payments_api"

urlpatterns = [
    # Payments génériques
    path("mine/", views.MyPaymentsListView.as_view(), name="my_payments"),
    path("<uuid:pk>/", views.PaymentDetailView.as_view(), name="payment_detail"),

    # Flexpay Mobile Money
    path(
        "flexpay/mobile/",
        views.FlexpayMobileInitView.as_view(),
        name="flexpay_mobile_init",
    ),
    path(
        "flexpay/mobile/<str:order_number>/",
        views.FlexpayMobileCheckView.as_view(),
        name="flexpay_mobile_check",
    ),

    # Flexpay Card
    path(
        "flexpay/card/",
        views.FlexpayCardInitView.as_view(),
        name="flexpay_card_init",
    ),
]
