"""
URL configuration for config project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path
from django.urls import re_path
from django.views.static import serve
from django.urls import include
from django.contrib.auth.views import LogoutView
from django.conf import settings
from django.conf.urls.static import static

#from pages import views  # adapte le nom de l’app###
app_name = 'accounts'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include("home.urls")),# Mes templates située dans la pages application
    path("accounts/", include("django.contrib.auth.urls")),  # login/logout/reset/password
    path("accounts/", include("accounts.urls")),    # inscription
    path("cart/", include(("cart.urls", "cart"), namespace="cart")),  # ⬅️
    path("paiements/", include(("payments.urls", "payments"), namespace="payments")),
    path('logout/', LogoutView.as_view(next_page='home'), name='logout'),
    path("finances/", include(("finances.urls", "finances"), namespace="finances")),
    path("menu/", include("menu.urls", "menu"), name="menu"),
    path("employes/", include("employes.urls", namespace="employes")),
    path("deliveries/", include("deliveries.urls", namespace="deliveries")),
    path("checkout/", include(("payments.urls", "payments"), namespace="checkout_payments")),
    path("a-propos/", include("about.urls", namespace="about")),
    path("locations/", include("locations.urls", namespace="locations")),
    path("actus/", include("news.urls", namespace="news")),
    path('presence/', include('presence.urls')),
    path('contact/', include('contact.urls')),
    path("api/payments/", include("payments.api.urls", namespace="payments_api")),  # <-- AJOUT

]

urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
# --- MEDIA & STATIC en développement ---
#if settings.DEBUG:
#    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
#    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)

# --- (Optionnel) fallback pour servir MEDIA si DEBUG=False et sans Nginx/Apache ---
#else:
#    urlpatterns += [
#        re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
#    ]