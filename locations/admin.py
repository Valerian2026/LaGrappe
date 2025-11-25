from django.contrib import admin
from .models import Location

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ("name", "city", "is_active", "created")
    list_filter = ("is_active", "city")
    search_fields = ("name", "address", "city", "phone")
