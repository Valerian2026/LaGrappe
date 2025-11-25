from django.contrib import admin
from .models import Category, Dish

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "order", "is_active")
    list_editable = ("order", "is_active")
    search_fields = ("name",)

@admin.register(Dish)
class DishAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "price", "is_promo", "discount_percent", "is_available", "order")
    list_filter = ("category", "is_available", "is_promo")
    list_editable = ("price", "is_promo", "discount_percent", "is_available", "order")
    search_fields = ("name", "description")
