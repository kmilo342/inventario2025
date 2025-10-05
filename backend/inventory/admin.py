from django.contrib import admin
from .models import Category, Supplier, Product, Inventory, Movement

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ("name",)
    list_display = ("name", "description", "created_at")


@admin.register(Supplier)
class SupplierAdmin(admin.ModelAdmin):
    search_fields = ("name", "contact_email", "phone")
    list_display = ("name", "contact_email", "phone", "created_at")


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    search_fields = ("sku", "name")
    list_filter = ("category", "supplier")
    list_display = ("sku", "name", "category", "supplier", "unit", "min_stock", "created_at")


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_select_related = ("product",)
    search_fields = ("product__sku", "product__name")
    list_display = ("product", "quantity", "updated_at")


@admin.register(Movement)
class MovementAdmin(admin.ModelAdmin):
    list_select_related = ("product",)
    search_fields = ("product__sku", "product__name", "note")
    list_filter = ("mov_type", "created_at")
    list_display = ("product", "mov_type", "quantity", "note", "created_at")
