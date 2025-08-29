from django.contrib import admin

from .models import AssetCategory, AssetCategoryField, Asset, AssetFieldValue


class AssetCategoryFieldInline(admin.TabularInline):
    model = AssetCategoryField
    extra = 1


@admin.register(AssetCategory)
class AssetCategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "short_name", "asset_type", "is_bulk")
    search_fields = ("name", "short_name")
    list_filter = ("asset_type", "is_bulk")
    inlines = [AssetCategoryFieldInline]


class AssetFieldValueInline(admin.TabularInline):
    model = AssetFieldValue
    extra = 0


@admin.register(Asset)
class AssetAdmin(admin.ModelAdmin):
    list_display = ("asset_id", "name", "category", "company", "assigned_to_user", "assigned_to_department", "qty", "total_price")
    search_fields = ("asset_id", "name", "serial_no")
    list_filter = ("category", "company")
    inlines = [AssetFieldValueInline]


@admin.register(AssetCategoryField)
class AssetCategoryFieldAdmin(admin.ModelAdmin):
    list_display = ("category", "name", "short_name", "field_type", "required")
    list_filter = ("category", "field_type", "required")
    search_fields = ("name", "short_name")


@admin.register(AssetFieldValue)
class AssetFieldValueAdmin(admin.ModelAdmin):
    list_display = ("asset", "category_field", "value")
    list_filter = ("category_field__category",)

