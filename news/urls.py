from django.urls import path
from . import views

app_name = "news"

urlpatterns = [
    path("", views.post_list, name="list"),
    path("<slug:slug>/", views.post_detail, name="detail"),
    path("<slug:slug>/comment/", views.add_comment, name="comment"),
        # --- Espace admin (staff) ---
    path("manage/posts/new/", views.admin_post_create, name="admin_create"),
    path("manage/posts/", views.admin_post_list, name="admin_list"),
    path("manage/posts/<uuid:pk>/edit/", views.admin_post_edit, name="admin_edit"),     
    path("manage/posts/<uuid:pk>/delete/", views.admin_post_delete, name="admin_delete"),
]
