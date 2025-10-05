from django.db import models
from django.core.exceptions import ValidationError
from django.utils.translation import gettext_lazy as _

class TimestampedModel(models.Model):
    """Modelo base que agrega marcas de tiempo de creacion y actualizacion."""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Category(TimestampedModel):
    """Agrupa productos segun sus caracteristicas."""
    name = models.CharField(max_length=120, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Supplier(TimestampedModel):
    """Registra proveedores y la informacion de contacto asociada."""
    name = models.CharField(max_length=180, unique=True)
    contact_email = models.EmailField(blank=True)
    phone = models.CharField(max_length=40, blank=True)
    address = models.CharField(max_length=250, blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Product(TimestampedModel):
    """Describe un producto vendible y su relacion con categoria y proveedor."""
    sku = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=180)
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="products")
    supplier = models.ForeignKey(Supplier, on_delete=models.SET_NULL, null=True, blank=True, related_name="products")
    unit = models.CharField(max_length=20, default="unidad")  # unidad, caja, kg, etc.
    min_stock = models.DecimalField(max_digits=12, decimal_places=2, default=0)

    class Meta:
        unique_together = ("name", "category")
        indexes = [
            models.Index(fields=["sku"]),
            models.Index(fields=["name"]),
        ]
        ordering = ["name"]

    def __str__(self):
        return f"{self.sku} - {self.name}"


class Inventory(TimestampedModel):
    """Mantiene el stock acumulado por producto."""
    product = models.OneToOneField(Product, on_delete=models.CASCADE, related_name="inventory")
    quantity = models.DecimalField(max_digits=14, decimal_places=2, default=0)

    class Meta:
        verbose_name_plural = "Inventory"

    def __str__(self):
        return f"{self.product.sku}: {self.quantity}"


class Movement(TimestampedModel):
    """Registra entradas y salidas y ajusta el inventario automaticamente."""
    IN = "IN"
    OUT = "OUT"
    MOV_TYPES = [(IN, "Entrada"), (OUT, "Salida")]

    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name="movements")
    mov_type = models.CharField(max_length=3, choices=MOV_TYPES)
    quantity = models.DecimalField(max_digits=14, decimal_places=2)
    note = models.CharField(max_length=250, blank=True)
    is_cancelled = models.BooleanField(default=False)
    cancelled_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["created_at"]),
            models.Index(fields=["mov_type"]),
            models.Index(fields=["is_cancelled"]),
        ]

    def clean(self):
        # Validacion basica: cantidades > 0
        if self.quantity is None or self.quantity <= 0:
            raise ValidationError({"quantity": _("La cantidad debe ser mayor que 0.")})

        # Verifica que el movimiento no deje el inventario en negativo
        inv, _ = Inventory.objects.get_or_create(product=self.product, defaults={"quantity": 0})
        projected = inv.quantity + (self.quantity if self.mov_type == self.IN else -self.quantity)
        if projected < 0:
            raise ValidationError(_("Esta salida dejaria el inventario negativo."))

    def save(self, *args, **kwargs):
        # Ejecuta validaciones de clean() antes de guardar
        self.full_clean()

        is_new = self.pk is None
        # Guardamos primero el movimiento
        super().save(*args, **kwargs)

        if not is_new or self.is_cancelled:
            return

        # Ajuste de inventario solo al crear
        inv, _ = Inventory.objects.get_or_create(product=self.product, defaults={"quantity": 0})
        if self.mov_type == self.IN:
            inv.quantity = inv.quantity + self.quantity
        else:
            inv.quantity = inv.quantity - self.quantity
        inv.save(update_fields=["quantity"])

    def __str__(self):
        signo = "+" if self.mov_type == self.IN else "-"
        status = " (cancelado)" if self.is_cancelled else ""
        return f"{self.product.sku} {signo}{self.quantity} @ {self.created_at:%Y-%m-%d %H:%M}{status}"

