from django.urls import path
from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("catalog/", views.dashboard, name="dashboard_legacy"),
    path("productos/", views.products, name="products"),
    path("movimientos/nuevo/", views.movement_create, name="movement_create"),
    path("movimientos/<int:pk>/cancelar/", views.movement_cancel, name="movement_cancel"),
    path("productos/crear/", views.product_create, name="product_create"),
    path("productos/search/", views.product_search, name="product_search"),
    path("productos/eliminar/", views.product_bulk_delete, name="product_bulk_delete"),
]

