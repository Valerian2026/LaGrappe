from django.urls import path
from . import views

app_name = "locations"

urlpatterns = [
    path("", views.index, name="index"),
    path("<int:pk>/", views.detail, name="detail"),
    path("api/points/", views.api_points, name="api_points"),  # optionnel

    # vues publiques éventuelles: path("", views.index, name="index"), ...
    path("admin/list/", views.admin_list, name="admin_list"),
    path("admin/create/", views.admin_create, name="admin_create"),
    path("admin/<int:pk>/edit/", views.admin_edit, name="admin_edit"),
    path("admin/<int:pk>/delete/", views.admin_delete, name="admin_delete"),

]
