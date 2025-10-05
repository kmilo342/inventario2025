from django.shortcuts import render

from rest_framework import viewsets, permissions, filters
from django_filters.rest_framework import DjangoFilterBackend
from .models import Category, Supplier, Product, Inventory, Movement
from .serializers import (
    CategorySerializer, SupplierSerializer, ProductSerializer,
    InventorySerializer, MovementSerializer
)

class IsAuthenticatedJWT(permissions.IsAuthenticated):
    """Atajo para dejar claro que todo requiere auth."""
    pass

class BaseViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAuthenticatedJWT]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]

class CategoryViewSet(BaseViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    search_fields = ["name", "description"]
    ordering_fields = ["name", "id"]

class SupplierViewSet(BaseViewSet):
    queryset = Supplier.objects.all()
    serializer_class = SupplierSerializer
    search_fields = ["name", "contact_email", "phone"]
    ordering_fields = ["name", "id"]

class ProductViewSet(BaseViewSet):
    queryset = Product.objects.select_related("category", "supplier").all()
    serializer_class = ProductSerializer
    filterset_fields = ["category", "supplier"]
    search_fields = ["sku", "name"]
    ordering_fields = ["sku", "name", "min_stock", "id"]

from rest_framework.decorators import action #estas iportaciones las colocare arriba mas adelante
from rest_framework.response import Response #estas iportaciones las colocare arriba mas adelante
import csv #estas iportaciones las colocare arriba mas adelante
from django.http import HttpResponse #estas iportaciones las colocare arriba mas adelante

class InventoryViewSet(BaseViewSet):
    queryset = Inventory.objects.select_related("product").all()
    serializer_class = InventorySerializer
    filterset_fields = ["product"]
    search_fields = ["product__sku", "product__name"]
    ordering_fields = ["updated_at", "id"]

    @action(detail=False, methods=["get"])
    def export_csv(self, request):
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="inventario.csv"'

        writer = csv.writer(response)
        writer.writerow(["SKU", "Nombre", "Categoría", "Proveedor", "Cantidad", "Mínimo"])

        for inv in self.get_queryset():
            writer.writerow([
                inv.product.sku,
                inv.product.name,
                inv.product.category.name,
                inv.product.supplier.name if inv.product.supplier else "",
                inv.quantity,
                inv.product.min_stock,
            ])
        return response


from rest_framework.response import Response  #estas iportaciones las colocare arriba mas adelante
from rest_framework import status #estas iportaciones las colocare arriba mas adelante

class MovementViewSet(BaseViewSet):
    queryset = Movement.objects.select_related("product").all()
    serializer_class = MovementSerializer
    filterset_fields = ["product", "mov_type", "created_at"]
    search_fields = ["product__sku", "product__name", "note"]
    ordering_fields = ["created_at", "quantity", "id"]

    def update(self, request, *args, **kwargs):
        return Response({"detail": "No se permite editar movimientos."}, status=405)

    def partial_update(self, request, *args, **kwargs):
        return Response({"detail": "No se permite editar movimientos."}, status=405)

    def destroy(self, request, *args, **kwargs):
        return Response({"detail": "No se permite eliminar movimientos."}, status=405)



