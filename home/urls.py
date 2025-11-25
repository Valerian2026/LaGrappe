from django.contrib import admin
from django.urls import path
from . import views # Page d'accueil



urlpatterns = [
    #path("admin/", admin.site.urls),
    path('', views.home_page_view, name='home'),
]
