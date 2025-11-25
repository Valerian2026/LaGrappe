from django.urls import path
from . import views

app_name = "finances"

urlpatterns = [
    path("caisse/", views.caisse_view, name="caisse"),
    path("dettes/", views.dettes_view, name="dettes"),
]

