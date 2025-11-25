# menu/urls.py
from django.urls import path
from . import views

app_name = "menu"

urlpatterns = [
    # tes URLs publiques existantes (menu, etc.) peuvent rester ici
    path("", views.menu_page, name="menu"),

    # Back-office staff
    path("manage/categories/", views.admin_category_list, name="admin_category_list"),
    path("manage/categories/new/", views.admin_category_create, name="admin_category_create"),
    path("manage/categories/<uuid:pk>/edit/", views.admin_category_edit, name="admin_category_edit"),
    path("manage/categories/<uuid:pk>/delete/", views.admin_category_delete, name="admin_category_delete"),

    path("manage/dishes/", views.admin_dish_list, name="admin_dish_list"),
    path("manage/dishes/new/", views.admin_dish_create, name="admin_dish_create"),
    path("manage/dishes/<uuid:pk>/edit/", views.admin_dish_edit, name="admin_dish_edit"),
    path("manage/dishes/<uuid:pk>/delete/", views.admin_dish_delete, name="admin_dish_delete"),
]
