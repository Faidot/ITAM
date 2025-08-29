from django.contrib import messages
from django.contrib.auth.decorators import login_required, user_passes_test
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.csrf import csrf_protect
import json
from django.utils import timezone
from decimal import Decimal, InvalidOperation

from accounts.views import is_superuser
from .forms import AssetCategoryForm, AssetCategoryFieldForm, AssetForm
from .models import Asset, AssetCategory, AssetCategoryField, AssetFieldValue, AssetAssignment, AssetStatus, AssetActivity, AssetActivityType, AssetRequest, AssetRequestItem, AssetRequestStatus
from django.contrib.auth.models import User
from accounts.models import Department


@login_required
@user_passes_test(is_superuser)
def asset_category_list_create_view(request):
    categories = AssetCategory.objects.all()
    form = AssetCategoryForm(request.POST or None)
    # Inline field creation support
    field_form = None
    selected_category_id = request.GET.get("category") or request.POST.get("category")
    if selected_category_id:
        try:
            selected_category = AssetCategory.objects.get(pk=selected_category_id)
            field_form = AssetCategoryFieldForm(request.POST or None)
        except AssetCategory.DoesNotExist:
            selected_category = None
    if request.method == "POST":
        if request.POST.get("_save_category") and form.is_valid():
            form.save()
            messages.success(request, "Category saved!")
            return redirect("asset_category_list")
        if request.POST.get("_add_field") and field_form and field_form.is_valid() and selected_category:
            new_field = field_form.save(commit=False)
            new_field.category = selected_category
            new_field.save()
            messages.success(request, "Field added!")
            return redirect(f"{request.path}?category={selected_category.id}")
    return render(request, "assets/categories/list.html", {
        "categories": categories,
        "form": form,
        "field_form": field_form,
        "selected_category_id": selected_category_id,
    })


@login_required
@user_passes_test(is_superuser)
def asset_category_edit_view(request, pk: int):
    category = get_object_or_404(AssetCategory, pk=pk)
    form = AssetCategoryForm(request.POST or None, instance=category)
    # Inline field add on edit page
    field_form = AssetCategoryFieldForm(request.POST or None)
    if request.method == "POST":
        if request.POST.get("_save_category") and form.is_valid():
            form.save()
            messages.success(request, "Category updated!")
            return redirect("asset_category_list")
        if request.POST.get("_add_field") and field_form.is_valid():
            f = field_form.save(commit=False)
            f.category = category
            f.save()
            messages.success(request, "Field added!")
            return redirect("asset_category_edit", pk=category.id)
    fields = category.fields.all()
    return render(request, "assets/categories/edit.html", {"form": form, "category": category, "field_form": field_form, "fields": fields})


@login_required
@user_passes_test(is_superuser)
@csrf_protect
def asset_category_delete_view(request, pk: int):
    category = get_object_or_404(AssetCategory, pk=pk)
    if request.method == "POST":
        category.delete()
        messages.success(request, "Category deleted!")
        return redirect("asset_category_list")
    return render(request, "shared/confirm_delete.html", {"object": category, "type": "Asset Category", "cancel_url": "asset_category_list"})


@login_required
@user_passes_test(is_superuser)
@csrf_protect
def asset_category_field_delete_view(request, pk: int, field_id: int):
    category = get_object_or_404(AssetCategory, pk=pk)
    field = get_object_or_404(AssetCategoryField, pk=field_id, category=category)
    if request.method == "POST":
        field.delete()
        messages.success(request, "Field deleted!")
        return redirect("asset_category_edit", pk=category.id)
    return render(request, "shared/confirm_delete.html", {"object": field, "type": "Category Field", "cancel_url": "asset_category_edit", "notifications": []})


@login_required
@user_passes_test(is_superuser)
def asset_list_create_view(request):
    assets = (
        Asset.objects
        .select_related("category", "company", "assigned_to_user", "assigned_to_department")
        .prefetch_related("assignments__user", "assignments__department")
        .all()
    )
    # Build active assignment summaries for bulk assets
    for a in assets:
        active_assignments = [asg for asg in getattr(a, 'assignments').all() if asg.qty_remaining and asg.qty_remaining > 0]
        unique_user_ids = {asg.user_id for asg in active_assignments if asg.user_id}
        unique_dept_ids = {asg.department_id for asg in active_assignments if asg.department_id}
        a.summary_users = len(unique_user_ids)
        a.summary_departments = len(unique_dept_ids)
    form = AssetForm(request.POST or None)
    # Build categories meta for frontend without template tags inside JS
    categories = AssetCategory.objects.prefetch_related("fields").all()
    categories_meta = {
        str(c.id): {
            "bulk": c.is_bulk,
            "fields": [
                {
                    "id": f.id,
                    "name": f.name,
                    "short_name": f.short_name,
                    "field_type": f.field_type,
                    "required": f.required,
                    "options": [opt.strip() for opt in (f.options or "").split(",") if opt.strip()],
                }
                for f in c.fields.all()
            ],
        }
        for c in categories
    }
    return render(
        request,
        "assets/assets/list.html",
        {"assets": assets, "form": form, "categories_meta": json.dumps(categories_meta)},
    )


@login_required
@user_passes_test(is_superuser)
def asset_detail_view(request, pk: int):
    asset = get_object_or_404(Asset.objects.select_related("category", "company", "assigned_to_user", "assigned_to_department").prefetch_related("assignments__user", "assignments__department"), pk=pk)
    values = AssetFieldValue.objects.select_related("category_field").filter(asset=asset)
    status_events = asset.activities.filter(event=AssetActivityType.STATUS_CHANGED)
    active_assignments = asset.assignments.filter(qty_remaining__gt=0).select_related('user', 'department')
    # Derive a single current status note for display (for Maintenance/Retired/For Sale/Sold)
    current_status_note = None
    def extract_note(message: str | None) -> str | None:
        if not message:
            return None
        parts = message.split('|', 1)
        if len(parts) == 2:
            return parts[1].strip()
        return message
    if asset.status in {AssetStatus.MAINTENANCE, AssetStatus.RETIRED, AssetStatus.FOR_SALE, AssetStatus.SOLD}:
        if asset.status == AssetStatus.SOLD:
            note_bits = []
            if asset.sale_price is not None:
                note_bits.append(f"Sold for {asset.sale_price}")
            if asset.buyer_name:
                note_bits.append(f"to {asset.buyer_name}")
            if asset.sale_date:
                note_bits.append(f"on {asset.sale_date:%Y-%m-%d %H:%M}")
            # Append custom note from the last status change to SOLD if present
            sold_event = next((ev for ev in status_events if f"-> {AssetStatus.SOLD}" in (ev.message or "")), None)
            extra = extract_note(sold_event.message) if sold_event else None
            if extra:
                note_bits.append(extra)
            current_status_note = ' '.join(note_bits) if note_bits else None
        else:
            # Find the most recent status change matching current status
            matching = next((ev for ev in status_events if f"-> {asset.status}" in (ev.message or "")), None)
            current_status_note = extract_note(matching.message) if matching else None
    return render(request, "assets/assets/detail.html", {"asset": asset, "values": values, "status_events": status_events, "current_status_note": current_status_note, "active_assignments": active_assignments})


@login_required
@user_passes_test(is_superuser)
def asset_sale_receipt_view(request, pk: int):
    asset = get_object_or_404(Asset, pk=pk)
    if asset.status != AssetStatus.SOLD:
        messages.error(request, 'Receipt available only for Sold assets.')
        return redirect('asset_detail', pk=asset.id)
    return render(request, 'assets/assets/receipt.html', { 'asset': asset })


@login_required
@user_passes_test(is_superuser)
def asset_add_view(request):
    form = AssetForm(request.POST or None)
    categories = AssetCategory.objects.prefetch_related("fields").all()
    categories_meta = {
        str(c.id): {
            "bulk": c.is_bulk,
            "fields": [
                {
                    "id": f.id,
                    "name": f.name,
                    "short_name": f.short_name,
                    "field_type": f.field_type,
                    "required": f.required,
                    "options": [opt.strip() for opt in (f.options or "").split(",") if opt.strip()],
                }
                for f in c.fields.all()
            ],
        }
        for c in categories
    }
    # Validate required dynamic fields
    dyn_errors = {}
    if request.method == "POST":
        selected_category_id = request.POST.get('category') or request.POST.get('category_id')
        if selected_category_id:
            try:
                selected_category = AssetCategory.objects.get(pk=selected_category_id)
                for f in selected_category.fields.all():
                    key = f"dyn_{f.id}"
                    if f.required and not request.POST.get(key):
                        dyn_errors[key] = "This field is required."
            except AssetCategory.DoesNotExist:
                pass
        if not dyn_errors and form.is_valid():
            asset = form.save()
            for category_field in asset.category.fields.all():
                field_name = f"dyn_{category_field.id}"
                value = request.POST.get(field_name)
                AssetFieldValue.objects.update_or_create(
                    asset=asset,
                    category_field=category_field,
                    defaults={"value": value},
                )
            AssetActivity.objects.create(asset=asset, actor=request.user, event=AssetActivityType.CREATED, message=f"Created asset {asset.asset_id}")
            messages.success(request, "Asset saved! You can add another or go back to list.")
            if request.POST.get("add_another") == "yes":
                return redirect("asset_add")
            return redirect("asset_list")
    return render(request, "assets/assets/add_full.html", {"form": form, "categories_meta": json.dumps(categories_meta)})


@login_required
@user_passes_test(is_superuser)
def asset_edit_view(request, pk: int):
    asset = get_object_or_404(Asset, pk=pk)
    form = AssetForm(request.POST or None, instance=asset)
    categories = AssetCategory.objects.prefetch_related("fields").all()
    categories_meta = {
        str(c.id): {
            "bulk": c.is_bulk,
            "fields": [
                {
                    "id": f.id,
                    "name": f.name,
                    "short_name": f.short_name,
                    "field_type": f.field_type,
                    "required": f.required,
                    "options": [opt.strip() for opt in (f.options or "").split(",") if opt.strip()],
                }
                for f in c.fields.all()
            ],
        }
        for c in categories
    }
    posted_values = {}
    if request.method == "POST":
        # Capture posted dynamic values to re-render on validation error
        for f in AssetCategoryField.objects.all():
            key = f"dyn_{f.id}"
            if key in request.POST:
                posted_values[str(f.id)] = request.POST.get(key)
        if form.is_valid():
            asset = form.save()
            # Upsert values for current category fields
            current_fields = list(asset.category.fields.all())
            for category_field in current_fields:
                field_name = f"dyn_{category_field.id}"
                value = request.POST.get(field_name, "")
                # Normalize blanks
                if value == "":
                    value = None
                AssetFieldValue.objects.update_or_create(
                    asset=asset,
                    category_field=category_field,
                    defaults={"value": value},
                )
            # Remove values from fields that are no longer part of this category
            AssetFieldValue.objects.filter(asset=asset).exclude(category_field__in=current_fields).delete()
            messages.success(request, "Asset updated!")
            return redirect("asset_list")
    # Build existing dynamic field values map { field_id: value }
    existing_values = {
        v.category_field_id: v.value
        for v in AssetFieldValue.objects.filter(asset=asset)
    }
    return render(
        request,
        "assets/assets/edit.html",
        {
            "form": form,
            "asset": asset,
            "categories_meta": json.dumps(categories_meta),
            "existing_values": existing_values,
            "existing_values_json": json.dumps(existing_values),
            "posted_values_json": json.dumps(posted_values),
        },
    )


@login_required
@user_passes_test(is_superuser)
def asset_assign_view(request, pk: int | None = None):
    assets_qs = Asset.objects.select_related('category').all()
    users_qs = User.objects.all().order_by('username')
    departments_qs = Department.objects.all().order_by('name') if 'accounts' in globals() else []
    # Preselect asset if provided
    selected_asset = Asset.objects.filter(pk=pk).first() if pk else None
    if request.method == 'POST':
        # Support multi-assign of selected assets (from hidden inputs or single asset)
        asset_ids = request.POST.getlist('assets')
        if not asset_ids and request.POST.get('asset'):
            asset_ids = [request.POST.get('asset')]
        # Deduplicate to avoid double-processing when inputs are duplicated
        asset_ids = list(dict.fromkeys([aid for aid in asset_ids if aid]))
        user_id = request.POST.get('user')
        dept_id = request.POST.get('department')
        if not asset_ids or (not user_id and not dept_id):
            messages.error(request, 'Select one or more assets and either a user or department to assign.')
        else:
            for aid in asset_ids:
                if not aid:
                    continue
                asset = get_object_or_404(Asset, pk=aid)
                # Determine quantity to assign (1 for non-bulk)
                assign_qty = 1
                if asset.category.is_bulk:
                    try:
                        assign_qty = max(1, int(request.POST.get('qty', '1')))
                    except ValueError:
                        assign_qty = 1
                    if assign_qty > asset.available_qty:
                        messages.error(request, f'Not enough available quantity for {asset.asset_id}. Available: {asset.available_qty}')
                        continue
                # Create assignment record and update asset status
                assignment = AssetAssignment(asset=asset, qty_assigned=assign_qty, qty_remaining=assign_qty)
                if user_id:
                    assignment.user_id = int(user_id)
                    asset.assigned_to_user_id = int(user_id)
                    asset.assigned_to_department = None
                elif dept_id:
                    assignment.department_id = int(dept_id)
                    asset.assigned_to_department_id = int(dept_id)
                    asset.assigned_to_user = None
                assignment.save()
                AssetActivity.objects.create(asset=asset, actor=request.user, event=AssetActivityType.ASSIGNED, qty=assign_qty, target_user=assignment.user, target_department=assignment.department, message="Assigned")
                asset.status = AssetStatus.ASSIGNED
                asset.save(update_fields=['assigned_to_user', 'assigned_to_department', 'status'])
            messages.success(request, 'Assets assigned successfully!')
            return redirect('asset_list')
    return render(request, 'assets/assets/assign.html', {
        'assets': assets_qs,
        'users': users_qs,
        'departments': Department.objects.all(),
        'selected_asset': selected_asset,
    })


@login_required
@user_passes_test(is_superuser)
def asset_unassign_view(request, pk: int):
    asset = get_object_or_404(Asset, pk=pk)
    asset.assigned_to_user = None
    asset.assigned_to_department = None
    asset.status = AssetStatus.AVAILABLE
    asset.save(update_fields=['assigned_to_user', 'assigned_to_department', 'status'])
    AssetActivity.objects.create(asset=asset, actor=request.user, event=AssetActivityType.UNASSIGNED, message="Unassigned")
    messages.success(request, 'Asset unassigned.')
    return redirect('asset_list')


@login_required
@user_passes_test(is_superuser)
def asset_return_view(request):
    # Simple return flow: choose assignment and quantity to return
    assignments = AssetAssignment.objects.filter(qty_remaining__gt=0).select_related('asset', 'user', 'department')
    if request.method == 'POST':
        asg_id = request.POST.get('assignment')
        qty = int(request.POST.get('qty', '1'))
        asg = get_object_or_404(AssetAssignment, pk=asg_id)
        qty = max(1, min(qty, asg.qty_remaining))
        asg.qty_remaining -= qty
        if asg.qty_remaining == 0:
            asg.returned_at = asg.returned_at or timezone.now()
        asg.save(update_fields=['qty_remaining', 'returned_at'])
        AssetActivity.objects.create(asset=asg.asset, actor=request.user, event=AssetActivityType.RETURNED, qty=qty, target_user=asg.user, target_department=asg.department, message="Returned")
        # Update asset status if fully available
        if asg.asset.available_qty > 0:
            asg.asset.status = AssetStatus.AVAILABLE
            asg.asset.save(update_fields=['status'])
        messages.success(request, 'Asset returned.')
        return redirect('asset_return')
    return render(request, 'assets/assets/return.html', {'assignments': assignments})


@login_required
@user_passes_test(is_superuser)
def asset_status_view(request, pk: int):
    asset = get_object_or_404(Asset, pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(AssetStatus.choices):
            # Assign via status change requires target
            if new_status == AssetStatus.ASSIGNED:
                user_id = request.POST.get('user')
                dept_id = request.POST.get('department')
                qty = 1
                if asset.category.is_bulk:
                    try:
                        qty = max(1, int(request.POST.get('qty', '1')))
                    except ValueError:
                        qty = 1
                    if qty > asset.available_qty:
                        messages.error(request, f'Not enough available quantity. Available: {asset.available_qty}')
                        return redirect('asset_status', pk=asset.id)
                if not user_id and not dept_id:
                    messages.error(request, 'Select a user or department to assign.')
                    return redirect('asset_status', pk=asset.id)
                assignment = AssetAssignment(asset=asset, qty_assigned=qty, qty_remaining=qty)
                if user_id:
                    assignment.user_id = int(user_id)
                    asset.assigned_to_user_id = int(user_id)
                    asset.assigned_to_department = None
                elif dept_id:
                    assignment.department_id = int(dept_id)
                    asset.assigned_to_department_id = int(dept_id)
                    asset.assigned_to_user = None
                assignment.save()
                asset.status = AssetStatus.ASSIGNED
                asset.save(update_fields=['assigned_to_user', 'assigned_to_department', 'status'])
                AssetActivity.objects.create(asset=asset, actor=request.user, event=AssetActivityType.ASSIGNED, qty=qty, target_user=assignment.user, target_department=assignment.department, message='Assigned via status change')
                messages.success(request, 'Asset assigned.')
                return redirect('asset_detail', pk=asset.id)
            old = asset.status
            asset.status = new_status
            note = request.POST.get('note', '')
            # Handle sale details when sold
            if new_status == AssetStatus.SOLD:
                sale_price_str = request.POST.get('sale_price')
                if not sale_price_str:
                    messages.error(request, 'Sale price is required when marking as Sold.')
                    return redirect('asset_status', pk=asset.id)
                try:
                    asset.sale_price = Decimal(sale_price_str)
                except (InvalidOperation, ValueError):
                    messages.error(request, 'Invalid sale price.')
                    return redirect('asset_status', pk=asset.id)
                buyer_name = request.POST.get('buyer_name', '').strip()
                buyer_address = request.POST.get('buyer_address', '').strip()
                if not buyer_name or not buyer_address:
                    messages.error(request, 'Buyer name and address are required when Sold.')
                    return redirect('asset_status', pk=asset.id)
                asset.buyer_name = buyer_name
                asset.buyer_address = buyer_address
                asset.sale_date = timezone.now()
            elif new_status == AssetStatus.FOR_SALE:
                # For Sale only records note; clear any previous sale fields
                asset.sale_price = None
                asset.sale_date = None
                asset.buyer_name = None
                asset.buyer_address = None
            else:
                # Clear sale info if changing away from sold
                asset.sale_price = None
                asset.sale_date = None
                asset.buyer_name = None
                asset.buyer_address = None
            asset.save(update_fields=['status', 'sale_price', 'sale_date', 'buyer_name', 'buyer_address'])
            sale_note = ''
            if new_status == AssetStatus.SOLD and asset.sale_price is not None:
                sale_note = f" | sale: {asset.sale_price} | buyer: {asset.buyer_name}"
            msg = f"{old} -> {new_status}" + (f" | {note}" if note else '') + sale_note
            AssetActivity.objects.create(asset=asset, actor=request.user, event=AssetActivityType.STATUS_CHANGED, message=msg)
            messages.success(request, 'Status updated.')
            return redirect('asset_detail', pk=asset.id)
        messages.error(request, 'Invalid status selected.')
    return render(request, 'assets/assets/status.html', {
        'asset': asset,
        'choices': AssetStatus.choices,
        'users': User.objects.all().order_by('username'),
        'departments': Department.objects.all().order_by('name'),
    })


@login_required
def asset_request_create_view(request):
    # Non-admin users can request assets
    assets_qs = Asset.objects.select_related('category').all()
    if request.method == 'POST':
        note = request.POST.get('note', '').strip()
        # collect selected asset ids and per-asset qtys
        asset_ids = request.POST.getlist('assets')
        if not asset_ids:
            messages.error(request, 'Select at least one asset to request.')
        else:
            req = AssetRequest.objects.create(requester=request.user, note=note)
            for aid in dict.fromkeys(asset_ids):
                try:
                    asset = assets_qs.get(pk=aid)
                except Asset.DoesNotExist:
                    continue
                qty_key = f"qty_{aid}"
                try:
                    qty = max(1, int(request.POST.get(qty_key, '1')))
                except ValueError:
                    qty = 1
                AssetRequestItem.objects.create(request=req, asset=asset, qty_requested=qty)
            messages.success(request, 'Request submitted!')
            return redirect('asset_request_detail', pk=req.id)
    return render(request, 'assets/requests/create.html', { 'assets': assets_qs })


@login_required
def asset_request_list_view(request):
    # Admins see all, users see their own
    if is_superuser(request.user):
        qs = AssetRequest.objects.select_related('requester').prefetch_related('items__asset').all()
    else:
        qs = AssetRequest.objects.select_related('requester').prefetch_related('items__asset').filter(requester=request.user)
    return render(request, 'assets/requests/list.html', { 'requests': qs })


@login_required
def asset_request_detail_view(request, pk: int):
    req = get_object_or_404(AssetRequest.objects.select_related('requester').prefetch_related('items__asset__category'), pk=pk)
    if not is_superuser(request.user) and req.requester != request.user:
        messages.error(request, 'Not allowed.')
        return redirect('asset_request_list')
    return render(request, 'assets/requests/detail.html', { 'req': req })


@login_required
@user_passes_test(is_superuser)
def asset_request_approve_view(request, pk: int):
    req = get_object_or_404(AssetRequest.objects.prefetch_related('items__asset__category'), pk=pk)
    if req.status != AssetRequestStatus.PENDING:
        messages.error(request, 'Request already processed.')
        return redirect('asset_request_detail', pk=req.id)
    # Assign items if available
    for item in req.items.all():
        asset = item.asset
        # Determine assign qty
        assign_qty = 1
        if asset.category.is_bulk:
            assign_qty = min(asset.available_qty, item.qty_requested)
        else:
            assign_qty = 1 if asset.available_qty > 0 else 0
        if assign_qty <= 0:
            continue
        assignment = AssetAssignment(asset=asset, qty_assigned=assign_qty, qty_remaining=assign_qty)
        assignment.user = req.requester
        asset.assigned_to_user = req.requester
        asset.assigned_to_department = None
        assignment.save()
        asset.status = AssetStatus.ASSIGNED
        asset.save(update_fields=['assigned_to_user', 'assigned_to_department', 'status'])
        AssetActivity.objects.create(asset=asset, actor=request.user, event=AssetActivityType.ASSIGNED, qty=assign_qty, target_user=req.requester, message=f"Assigned via request #{req.id}")
        item.qty_assigned = assign_qty
        item.save(update_fields=['qty_assigned'])
    req.status = AssetRequestStatus.APPROVED
    req.decided_at = timezone.now()
    req.decision_note = request.POST.get('decision_note', '')
    req.save(update_fields=['status', 'decided_at', 'decision_note'])
    messages.success(request, 'Request approved and assets assigned where available.')
    return redirect('asset_request_detail', pk=req.id)


@login_required
@user_passes_test(is_superuser)
def asset_request_reject_view(request, pk: int):
    req = get_object_or_404(AssetRequest, pk=pk)
    if req.status != AssetRequestStatus.PENDING:
        messages.error(request, 'Request already processed.')
        return redirect('asset_request_detail', pk=req.id)
    req.status = AssetRequestStatus.REJECTED
    req.decided_at = timezone.now()
    req.decision_note = request.POST.get('decision_note', '')
    req.save(update_fields=['status', 'decided_at', 'decision_note'])
    messages.success(request, 'Request rejected.')
    return redirect('asset_request_detail', pk=req.id)


@login_required
@user_passes_test(is_superuser)
@csrf_protect
def asset_delete_view(request, pk: int):
    asset = get_object_or_404(Asset, pk=pk)
    if request.method == "POST":
        asset.delete()
        messages.success(request, "Asset deleted!")
        return redirect("asset_list")
    return render(request, "shared/confirm_delete.html", {"object": asset, "type": "Asset", "cancel_url": "asset_list"})

