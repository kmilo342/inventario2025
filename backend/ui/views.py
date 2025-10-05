from decimal import Decimal
# backend/ui/views.py
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages

from django.db.models import F, Value as V, DecimalField
from django.db.models.functions import Coalesce
from django.db import transaction

from inventory.models import Product, Movement, Inventory
from .forms import MovementForm, ProductForm

from django.http import HttpResponse, HttpResponseBadRequest

from django.views.decorators.http import require_GET, require_POST
from django.template.loader import render_to_string
from django.utils import timezone

from django.core.exceptions import ValidationError

@login_required
def dashboard(request):
    # 1) Total de productos
    total_products = Product.objects.count()

    # 2) Conteo de productos bajo mÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã…Â¡ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â­nimo (cuidando tipos Decimal vs Integer)
    low_stock_count = (
        Product.objects
        .annotate(
            stock=Coalesce(
                F("inventory__quantity"),
                V(0, output_field=DecimalField(max_digits=14, decimal_places=2))
            )
        )
        .filter(stock__lt=F("min_stock"))
        .count()
    )

    # 3) ÃƒÆ’Ã†â€™Ãƒâ€ Ã¢â‚¬â„¢ÃƒÆ’Ã¢â‚¬Â ÃƒÂ¢Ã¢â€šÂ¬Ã¢â€žÂ¢ÃƒÆ’Ã†â€™ÃƒÂ¢Ã¢â€šÂ¬Ã‚Â¦ÃƒÆ’Ã¢â‚¬Å¡Ãƒâ€šÃ‚Â¡ltimos movimientos
    last_movements = (
        Movement.objects.select_related("product")
        .order_by("-created_at")[:10]
    )

    return render(request, "ui/dashboard.html", {
        "total_products": total_products,
        "low_stock_count": low_stock_count,
        "last_movements": last_movements,
    })


@login_required
def products(request):
    items = Product.objects.select_related("category", "supplier").all().order_by("name")
    form = ProductForm()
    return render(request, "ui/products.html", {"products": items, "product_form": form})


@login_required
def movement_create(request):
    if request.method == "POST":
        form = MovementForm(request.POST)
        if form.is_valid():
            try:
                form.save()
                messages.success(request, "Movimiento registrado.")
                return redirect("products")
            except Exception as e:
                messages.error(request, f"Error: {e}")
    else:
        form = MovementForm()

    return render(request, "ui/movement_form.html", {"form": form})


@require_POST
@login_required
def movement_cancel(request, pk):
    movement = get_object_or_404(
        Movement.objects.select_related("product"),
        pk=pk,
    )

    if movement.is_cancelled:
        messages.info(request, "El movimiento ya fue cancelado.")
        return redirect("dashboard")

    with transaction.atomic():
        inventory_qs = Inventory.objects.select_for_update()
        inv, _ = inventory_qs.get_or_create(
            product=movement.product,
            defaults={"quantity": Decimal("0")},
        )

        if movement.mov_type == Movement.IN:
            if inv.quantity < movement.quantity:
                messages.error(
                    request,
                    "No hay stock suficiente para revertir esta entrada.",
                )
                return redirect("dashboard")
            inv.quantity = inv.quantity - movement.quantity
        else:
            inv.quantity = inv.quantity + movement.quantity

        inv.save(update_fields=["quantity"])
        movement.is_cancelled = True
        movement.cancelled_at = timezone.now()
        movement.save(update_fields=["is_cancelled", "cancelled_at"])

    messages.success(request, "Movimiento cancelado.")
    return redirect("dashboard")


@login_required
def product_create(request):
    form = ProductForm(request.POST)
    if not form.is_valid():
        items = Product.objects.select_related("category", "supplier").all().order_by("name")
        return render(request, "ui/products.html", {"products": items, "product_form": form}, status=400)

    initial_stock = form.cleaned_data.get("initial_stock")
    if initial_stock is None:
        initial_stock = Decimal("0")

    with transaction.atomic():
        product = form.save()
        Inventory.objects.create(product=product, quantity=initial_stock)

    messages.success(request, f"Producto {product.name} creado.")
    return redirect("products")


@login_required
def product_search(request):
    q = request.GET.get("q", "")
    items = (
        Product.objects.select_related("category", "supplier")
        .filter(name__icontains=q)
        .order_by("name")
    )
    return render(request, "ui/_product_table.html", {"products": items})


@require_POST
@login_required
def product_bulk_delete(request):
    ids = request.POST.getlist("selected_products")
    if not ids:
        messages.warning(request, "Selecciona al menos un producto.")
        return redirect("products")

    queryset = Product.objects.filter(id__in=ids)
    deleted_count = queryset.count()

    if deleted_count == 0:
        messages.info(request, "No se encontraron productos para eliminar.")
        return redirect("products")

    queryset.delete()
    mensaje = "1 producto eliminado." if deleted_count == 1 else f"{deleted_count} productos eliminados."
    messages.success(request, mensaje)
    return redirect("products")


# @require_GET
# @login_required
# def movement_modal(request):
#     """
#     Devuelve el HTML del modal con el formulario.
#     Si viene ?product=<id>, preselecciona ese producto.
#     """
#     initial = {}
#     product_id = request.GET.get("product")
#     if product_id:
#         initial["product"] = product_id

#     form = MovementForm(initial=initial)
#     html = render_to_string("ui/_movement_modal.html", {"form": form}, request=request)
#     return HttpResponse(html)


# from django.urls import reverse

# @require_POST
# @login_required
# def movement_create_htmx(request):
#     form = MovementForm(request.POST)
#     if not form.is_valid():
#         html = render_to_string("ui/_movement_modal.html", {"form": form}, request=request)
#         return HttpResponse(html, status=400)

#     try:
#         movement = form.save()
#     except ValidationError as e:
#         msgs = getattr(e, "messages", None) or [str(e)]
#         for m in msgs:
#             form.add_error(None, m)
#         html = render_to_string("ui/_movement_modal.html", {"form": form}, request=request)
#         return HttpResponse(html, status=400)

#     # Limpia el modal y dispara la limpieza del backdrop
#     clear_modal = '<div id="modal" hx-swap-oob="true"></div>'
#     cleanup_hook = '<div id="modal-cleanup-hook" hx-swap-oob="true"></div>'

#     # Refresca TODO el tbody con la lista de productos actualizada
#     refresh_tbody = f"""
#     <div id="reload-tbody" hx-swap-oob="true"
#          hx-get="{ reverse('product_search') }"
#          hx-target="#products-table-body"
#          hx-trigger="load"></div>
#     """

#     return HttpResponse(clear_modal + cleanup_hook + refresh_tbody)
