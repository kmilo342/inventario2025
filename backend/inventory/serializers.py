from rest_framework import serializers
from .models import Category, Supplier, Product, Inventory, Movement

# --- Básicos ---
class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "description", "created_at", "updated_at"]


class SupplierSerializer(serializers.ModelSerializer):
    class Meta:
        model = Supplier
        fields = ["id", "name", "contact_email", "phone", "address", "created_at", "updated_at"]


# --- Product con campos de solo lectura “derivados” ---
class ProductSerializer(serializers.ModelSerializer):
    category_name = serializers.ReadOnlyField(source="category.name")
    supplier_name = serializers.ReadOnlyField(source="supplier.name")
    stock = serializers.SerializerMethodField()
    bajo_minimo = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id", "sku", "name", "category", "category_name",
            "supplier", "supplier_name", "unit", "min_stock",
            "stock", "bajo_minimo", "created_at", "updated_at",
        ]

    def get_stock(self, obj):
        inv = getattr(obj, "inventory", None)
        return float(inv.quantity) if inv else 0

    def get_bajo_minimo(self, obj):
        inv = getattr(obj, "inventory", None)
        cantidad = inv.quantity if inv else 0
        return cantidad < obj.min_stock



class InventorySerializer(serializers.ModelSerializer):
    product_sku = serializers.ReadOnlyField(source="product.sku")
    product_name = serializers.ReadOnlyField(source="product.name")

    class Meta:
        model = Inventory
        fields = ["id", "product", "product_sku", "product_name", "quantity", "created_at", "updated_at"]


class MovementSerializer(serializers.ModelSerializer):
    product_sku = serializers.ReadOnlyField(source="product.sku")
    product_name = serializers.ReadOnlyField(source="product.name")

    class Meta:
        model = Movement
        fields = ["id", "product", "product_sku", "product_name", "mov_type", "quantity", "note", "created_at"]

    # Validación adicional en la capa de API (además de models.clean)
    def validate_quantity(self, value):
        if value is None or value <= 0:
            raise serializers.ValidationError("La cantidad debe ser mayor que 0.")
        return value
