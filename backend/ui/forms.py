from django import forms
from inventory.models import Movement, Product

class MovementForm(forms.ModelForm):
    class Meta:
        model = Movement
        fields = ["product", "mov_type", "quantity", "note"]
        widgets = {
            "product": forms.Select(attrs={"class": "form-select"}),
            "mov_type": forms.RadioSelect(choices=Movement.MOV_TYPES),
            "quantity": forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"}),
            "note": forms.TextInput(attrs={"class": "form-control", "placeholder": "Opcional"}),
        }


class ProductForm(forms.ModelForm):
    initial_stock = forms.DecimalField(
        label="Stock inicial",
        required=False,
        min_value=0,
        decimal_places=2,
        max_digits=14,
        initial=0,
        widget=forms.NumberInput(attrs={"class": "form-control", "step": "0.01", "min": "0"})
    )

    class Meta:
        model = Product
        fields = ["name", "sku", "category", "supplier"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "sku": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-select"}),
            "supplier": forms.Select(attrs={"class": "form-select"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["supplier"].required = False
        self.fields["supplier"].empty_label = "Sin proveedor"
