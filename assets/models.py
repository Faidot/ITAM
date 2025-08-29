from django.db import models
from django.contrib.auth.models import User

from accounts.models import Company, Department


class AssetType(models.TextChoices):
    HARDWARE = "hardware", "Hardware"
    SOFTWARE = "software", "Software"
    CLOUD = "cloud", "Cloud"
    NETWORKING = "networking", "Networking"
    DATABASE_STORAGE = "database_storage", "Database Storage"
    SECURITY = "security", "Security"
    OTHER_SOFTWARE = "other_software", "Other Software"
    OTHER = "other", "Other"


class AssetCategory(models.Model):
    name = models.CharField(max_length=150, unique=True)
    short_name = models.CharField(max_length=30)
    asset_type = models.CharField(max_length=20, choices=AssetType.choices, default=AssetType.HARDWARE)
    is_bulk = models.BooleanField(default=False)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.short_name})"


class AssetStatus(models.TextChoices):
    AVAILABLE = "available", "Available"
    ASSIGNED = "assigned", "Assigned"
    MAINTENANCE = "maintenance", "Maintenance"
    RETIRED = "retired", "Retired"
    FOR_SALE = "for_sale", "For Sale"
    SOLD = "sold", "Sold"


FIELD_TYPE_CHOICES = (
    ("text", "Text"),
    ("number", "Number"),
    ("date", "Date"),
    ("select", "Select"),
)


class AssetCategoryField(models.Model):
    category = models.ForeignKey(AssetCategory, on_delete=models.CASCADE, related_name="fields")
    name = models.CharField(max_length=100)
    short_name = models.CharField(max_length=30)
    field_type = models.CharField(max_length=20, choices=FIELD_TYPE_CHOICES)
    required = models.BooleanField(default=False)
    options = models.TextField(blank=True, help_text="Comma-separated options for select field", null=True)

    class Meta:
        unique_together = ("category", "short_name")
        ordering = ["category__name", "name"]

    def __str__(self) -> str:
        return f"{self.category.short_name}:{self.short_name}"


class Asset(models.Model):
    name = models.CharField(max_length=150)
    category = models.ForeignKey(AssetCategory, on_delete=models.PROTECT, related_name="assets")
    company = models.ForeignKey(Company, on_delete=models.PROTECT, related_name="assets")
    serial_no = models.CharField(max_length=150, blank=True, null=True, unique=True)
    manufacturer = models.CharField(max_length=150, blank=True, null=True)
    purchase_date = models.DateField(blank=True, null=True)
    unit_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    qty = models.PositiveIntegerField(default=1)
    total_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    assigned_to_user = models.ForeignKey(User, on_delete=models.SET_NULL, blank=True, null=True, related_name="assigned_assets")
    assigned_to_department = models.ForeignKey(Department, on_delete=models.SET_NULL, blank=True, null=True, related_name="assigned_assets")
    asset_id = models.CharField(max_length=50, unique=True, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=AssetStatus.choices, default=AssetStatus.AVAILABLE)
    # Sale info (set when status becomes SOLD)
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, blank=True, null=True)
    sale_date = models.DateTimeField(blank=True, null=True)
    buyer_name = models.CharField(max_length=200, blank=True, null=True)
    buyer_address = models.TextField(blank=True, null=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.asset_id or self.name

    def save(self, *args, **kwargs):
        # Normalize empty serial_no to None so uniqueness is enforced only when provided
        if self.serial_no == "":
            self.serial_no = None
        # Compute total price
        if self.category and self.category.is_bulk:
            if self.unit_price is not None and self.qty is not None:
                self.total_price = (self.unit_price or 0) * (self.qty or 0)
        else:
            # Non-bulk: total price equals unit price
            self.total_price = self.unit_price

        # Generate asset_id if missing before saving
        if not self.asset_id and self.company_id and self.category_id:
            prefix = f"{self.company.short_name}-{self.category.short_name}"
            next_num = (Asset.objects.filter(asset_id__startswith=prefix).count() + 1)
            candidate = f"{prefix}-{next_num:03d}"
            # Ensure uniqueness in case of concurrent or deleted rows
            while Asset.objects.filter(asset_id=candidate).exists():
                next_num += 1
                candidate = f"{prefix}-{next_num:03d}"
            self.asset_id = candidate

        super().save(*args, **kwargs)

    @property
    def available_qty(self) -> int:
        if not self.category.is_bulk:
            # 1 if not assigned, else 0
            return 0 if AssetAssignment.objects.filter(asset=self, qty_remaining__gt=0).exists() else 1
        total_assigned = AssetAssignment.objects.filter(asset=self, qty_remaining__gt=0).aggregate(models.Sum('qty_remaining')).get('qty_remaining__sum') or 0
        return max(self.qty - total_assigned, 0)

    @property
    def assigned_qty(self) -> int:
        if not self.category.is_bulk:
            return 1 if AssetAssignment.objects.filter(asset=self, qty_remaining__gt=0).exists() else 0
        total_assigned = AssetAssignment.objects.filter(asset=self, qty_remaining__gt=0).aggregate(models.Sum('qty_remaining')).get('qty_remaining__sum') or 0
        return int(total_assigned)


class AssetFieldValue(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name="field_values")
    category_field = models.ForeignKey(AssetCategoryField, on_delete=models.CASCADE, related_name="values")
    # Store values as text; interpret based on field type in views/forms
    value = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ("asset", "category_field")

    def __str__(self) -> str:
        return f"{self.asset.asset_id}:{self.category_field.short_name}={self.value}"


class AssetAssignment(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='assignments')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True)
    qty_assigned = models.PositiveIntegerField(default=1)
    qty_remaining = models.PositiveIntegerField(default=1)
    assigned_at = models.DateTimeField(auto_now_add=True)
    returned_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-assigned_at']

    def __str__(self) -> str:
        to = self.user.username if self.user else (self.department.name if self.department else '-')
        return f"{self.asset.asset_id} -> {to} ({self.qty_remaining}/{self.qty_assigned})"


class AssetActivityType(models.TextChoices):
    CREATED = "created", "Created"
    ASSIGNED = "assigned", "Assigned"
    RETURNED = "returned", "Returned"
    UNASSIGNED = "unassigned", "Unassigned"
    STATUS_CHANGED = "status_changed", "Status Changed"


class AssetActivity(models.Model):
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE, related_name='activities')
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='asset_actions')
    event = models.CharField(max_length=32, choices=AssetActivityType.choices)
    message = models.TextField(blank=True)
    qty = models.PositiveIntegerField(null=True, blank=True)
    target_user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='asset_targets')
    target_department = models.ForeignKey(Department, on_delete=models.SET_NULL, null=True, blank=True, related_name='asset_targets')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"{self.asset.asset_id} {self.event} @ {self.created_at:%Y-%m-%d %H:%M}"


class AssetRequestStatus(models.TextChoices):
    PENDING = "pending", "Pending"
    APPROVED = "approved", "Approved"
    REJECTED = "rejected", "Rejected"


class AssetRequest(models.Model):
    requester = models.ForeignKey(User, on_delete=models.CASCADE, related_name='asset_requests')
    note = models.TextField(blank=True, null=True)
    status = models.CharField(max_length=20, choices=AssetRequestStatus.choices, default=AssetRequestStatus.PENDING)
    decision_note = models.TextField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)
    decided_at = models.DateTimeField(blank=True, null=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self) -> str:
        return f"Req#{self.id} by {self.requester.username} ({self.status})"


class AssetRequestItem(models.Model):
    request = models.ForeignKey(AssetRequest, on_delete=models.CASCADE, related_name='items')
    asset = models.ForeignKey(Asset, on_delete=models.CASCADE)
    qty_requested = models.PositiveIntegerField(default=1)
    qty_assigned = models.PositiveIntegerField(default=0)

    def __str__(self) -> str:
        return f"{self.asset.asset_id} x {self.qty_requested}"

