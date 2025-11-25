# ─────────────────────────────────────────────────────────────────────────────
# presence/urls.py
# ─────────────────────────────────────────────────────────────────────────────
from django.urls import path
from . import views

app_name = "presence"

urlpatterns = [
    path("", views.attendance_list, name="attendance_list"),
    path("new/", views.attendance_create, name="attendance_create"),
    path("<int:pk>/edit/", views.attendance_edit, name="attendance_edit"),
    path("me/today/", views.my_today, name="my_today"),
]

