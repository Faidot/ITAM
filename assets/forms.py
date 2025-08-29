from django import forms

from accounts.models import Company
from .models import Asset, AssetCategory, AssetCategoryField, AssetFieldValue


class AssetCategoryForm(forms.ModelForm):
    class Meta:
        model = AssetCategory
        fields = ["name", "short_name", "asset_type", "is_bulk"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "short_name": forms.TextInput(attrs={"class": "form-control"}),
            "asset_type": forms.Select(attrs={"class": "form-select"}),
            "is_bulk": forms.CheckboxInput(attrs={"class": "form-check-input"}),
        }


class AssetCategoryFieldForm(forms.ModelForm):
    class Meta:
        model = AssetCategoryField
        fields = ["name", "short_name", "field_type", "required", "options"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "short_name": forms.TextInput(attrs={"class": "form-control"}),
            "field_type": forms.Select(attrs={"class": "form-select"}),
            "required": forms.CheckboxInput(attrs={"class": "form-check-input"}),
            "options": forms.Textarea(attrs={"class": "form-control", "rows": 2, "placeholder": "Comma-separated options (if select)"}),
        }


class AssetForm(forms.ModelForm):
    class Meta:
        model = Asset
        fields = [
            "name", "category", "company", "serial_no", "manufacturer", "purchase_date",
            "unit_price", "qty"
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "category": forms.Select(attrs={"class": "form-select", "id": "assetCategorySelect"}),
            "company": forms.Select(attrs={"class": "form-select"}),
            "serial_no": forms.TextInput(attrs={"class": "form-control"}),
            "manufacturer": forms.TextInput(attrs={"class": "form-control"}),
            "purchase_date": forms.DateInput(attrs={"type": "date", "class": "form-control"}),
            "unit_price": forms.NumberInput(attrs={"class": "form-control", "step": "0.01"}),
            "qty": forms.NumberInput(attrs={"class": "form-control", "min": 1}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Hide qty by default; JS will toggle if category.is_bulk
        self.fields["qty"].required = False

