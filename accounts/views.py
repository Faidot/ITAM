

from django.contrib.auth.decorators import login_required, user_passes_test
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from .models import AppSettings, Notification, Profile, Company, Department
from django import forms
from django.http import JsonResponse

# Clear notifications view
@login_required
@require_POST
def clear_notifications_view(request):
    Notification.objects.filter(user=request.user).delete()
    return redirect(request.META.get('HTTP_REFERER', '/'))

def is_superuser(user):
    return user.is_superuser

@login_required
@user_passes_test(is_superuser)
@csrf_protect
def toggle_admin_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if user == request.user:
        messages.error(request, "You cannot change your own admin status.", extra_tags="user_management")
        return redirect('user_management')
    if request.method == 'POST':
        user.is_superuser = not user.is_superuser
        msg = f"{user.username} is now an admin." if user.is_superuser else f"Removed admin rights from {user.username}."
        messages.success(request, msg, extra_tags="user_management")
        user.save()
    return redirect('user_management')

# single helper definition used across decorators
@login_required
def dashboard_view(request):
    # Example stats, you can replace with real data
    # For demo: count logged-in users as active sessions
    # Show only the current logged-in user as active session
    stats = {
        'users': User.objects.count(),
        'pending': User.objects.filter(is_active=False).count(),
        'approved': User.objects.filter(is_active=True).count(),
        'admins': User.objects.filter(is_superuser=True).count(),
    }
    from .models import Notification
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    app_settings = AppSettings.objects.first()
    return render(request, 'dashboard.html', {'stats': stats, 'app_settings': app_settings, 'notifications': notifications})

@login_required
@user_passes_test(is_superuser)
def settings_view(request):
    app_settings, _ = AppSettings.objects.get_or_create(id=1)
    if request.method == 'POST':
        app_settings.app_name = request.POST.get('app_name', app_settings.app_name)
        app_settings.save()
        messages.success(request, 'App settings updated!')
    from .models import Notification
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'settings.html', {'app_settings': app_settings, 'notifications': notifications})

@csrf_protect
def login_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        password = request.POST['password']
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_active:
            login(request, user)
            from .models import Profile
            profile, _ = Profile.objects.get_or_create(user=user)
            from .models import Notification
            # Show approval notification if just approved
            if getattr(profile, 'just_approved', False):
                Notification.objects.create(user=user, message="Your account has been approved!")
                profile.just_approved = False
                profile.save()
            # Show welcome notification only once per session
            if not request.session.get('welcome_shown', False):
                display_name = user.get_full_name() or user.username
                Notification.objects.create(user=user, message=f"Welcome, {display_name}!")
                request.session['welcome_shown'] = True
            return redirect('/')
        else:
            messages.error(request, 'Invalid credentials or not approved yet.', extra_tags="error")
            return render(request, 'login.html')
    return render(request, 'login.html')

@csrf_protect
def signup_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        name = request.POST.get('name', '')
        password1 = request.POST['password1']
        password2 = request.POST['password2']
        if password1 != password2:
            messages.error(request, 'Passwords do not match.')
            return render(request, 'signup.html')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
            return render(request, 'signup.html')
        else:
            # Split name into first and last name if possible
            name_parts = name.strip().split(' ', 1)
            first_name = name_parts[0] if len(name_parts) > 0 else ''
            last_name = name_parts[1] if len(name_parts) > 1 else ''
            user = User.objects.create_user(username=username, password=password1, is_active=False, first_name=first_name, last_name=last_name)
            from .models import Profile
            Profile.objects.get_or_create(user=user)
            return render(request, 'signup.html', {'success_message': 'Signup successful! Await admin approval to login.'})
    return render(request, 'signup.html')

def logout_view(request):
    logout(request)
    return redirect('login')

@login_required
def profile_view(request):
    user = request.user
    # Ensure profile exists
    from .models import Profile
    profile, created = Profile.objects.get_or_create(user=user)
    if request.method == 'POST':
        user.email = request.POST['email']
        user.first_name = request.POST.get('first_name', '')
        user.last_name = request.POST.get('last_name', '')
        user.save()
        # Update profile fields
        profile.phone = request.POST.get('phone', '')
        profile.address = request.POST.get('address', '')
        profile.bio = request.POST.get('bio', '')
        dob = request.POST.get('date_of_birth', '')
        profile.date_of_birth = dob if dob else None
        profile.gender = request.POST.get('gender', '')
        profile.linkedin = request.POST.get('linkedin', '')
        profile.github = request.POST.get('github', '')
        # Handle image upload
        image_file = request.FILES.get('profile_image')
        if image_file:
            profile.image = image_file
        profile.save()
        if request.headers.get('x-requested-with') == 'XMLHttpRequest':
            image_url = profile.image.url if profile.image else ''
            return JsonResponse({'success': True, 'image_url': image_url})
        messages.success(request, 'Profile updated!')
    from .models import Notification
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'profile.html', {'user': user, 'notifications': notifications})

def is_superuser(user):
    return user.is_superuser

@login_required
@user_passes_test(is_superuser)
def user_management_view(request):
    from django.core.paginator import Paginator
    query = request.GET.get('q', '').strip()
    users_qs = User.objects.all().order_by('username')
    if query:
        from django.db.models import Q
        users_qs = users_qs.filter(Q(username__icontains=query) | Q(email__icontains=query) | Q(first_name__icontains=query) | Q(last_name__icontains=query))
    paginator = Paginator(users_qs, 10)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    from .models import Notification
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'user_management/list.html', {
        'users': page_obj.object_list,
        'page_obj': page_obj,
        'q': query,
        'notifications': notifications
    })

@login_required
@user_passes_test(is_superuser)
@csrf_protect
def add_user_view(request):
    if request.method == 'POST':
        username = request.POST['username']
        email = request.POST['email']
        password1 = request.POST['password1']
        password2 = request.POST['password2']
        if password1 != password2:
            messages.error(request, 'Passwords do not match.')
        elif User.objects.filter(username=username).exists():
            messages.error(request, 'Username already exists.')
        elif User.objects.filter(email=email).exists():
            messages.error(request, 'Email already exists.')
        else:
            user = User.objects.create_user(username=username, email=email, password=password1, is_active=True)
            from .models import Profile
            Profile.objects.get_or_create(user=user)
            messages.success(request, 'User added and approved!')
            return redirect('user_management')
    return render(request, 'user_management/add.html')

@login_required
@user_passes_test(is_superuser)
@csrf_protect
def approve_user_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.is_active = True
    user.save()
    # Set approved flag in profile for notification
    from .models import Profile
    profile, _ = Profile.objects.get_or_create(user=user)
    profile.just_approved = True
    profile.save()
    messages.success(request, f'User {user.username} approved!')
    return redirect('user_management')

@login_required
@user_passes_test(is_superuser)
@csrf_protect
def delete_user_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    user.delete()
    messages.success(request, 'User deleted!')
    return redirect('user_management')

@login_required
@user_passes_test(is_superuser)
@csrf_protect
def change_password_view(request, user_id):
    user = get_object_or_404(User, id=user_id)
    if request.method == 'POST':
        new_password = request.POST['new_password']
        confirm_password = request.POST['confirm_password']
        if new_password != confirm_password:
            messages.error(request, 'Passwords do not match.', extra_tags='change_password')
        else:
            user.set_password(new_password)
            user.save()
            messages.success(request, 'Password changed!', extra_tags='change_password')
            return redirect('user_management')
    return render(request, 'user_management/change_password.html', {'user': user})

# -------------------- Company & Department Management --------------------
class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = ["name", "short_name"]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Company name"}),
            "short_name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Short code"}),
        }

class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ["company", "name"]
        widgets = {
            "company": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control", "placeholder": "Department name"}),
        }

@login_required
@user_passes_test(is_superuser)
def company_list_create_view(request):
    companies = Company.objects.all()
    form = CompanyForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Company saved!')
        return redirect('company_list')
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'companies/list.html', {
        'companies': companies,
        'form': form,
        'notifications': notifications,
    })

@login_required
@user_passes_test(is_superuser)
def department_list_create_view(request):
    departments = Department.objects.select_related('company').all()
    form = DepartmentForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Department saved!')
        return redirect('department_list')
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'departments/list.html', {
        'departments': departments,
        'form': form,
        'notifications': notifications,
    })

@login_required
@user_passes_test(is_superuser)
def company_edit_view(request, pk: int):
    company = get_object_or_404(Company, pk=pk)
    form = CompanyForm(request.POST or None, instance=company)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Company updated!')
        return redirect('company_list')
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'companies/edit.html', {'form': form, 'company': company, 'notifications': notifications})

@login_required
@user_passes_test(is_superuser)
@csrf_protect
def company_delete_view(request, pk: int):
    company = get_object_or_404(Company, pk=pk)
    if request.method == 'POST':
        company.delete()
        messages.success(request, 'Company deleted!')
        return redirect('company_list')
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shared/confirm_delete.html', {'object': company, 'type': 'Company', 'cancel_url': 'company_list', 'notifications': notifications})

@login_required
@user_passes_test(is_superuser)
def department_edit_view(request, pk: int):
    department = get_object_or_404(Department, pk=pk)
    form = DepartmentForm(request.POST or None, instance=department)
    if request.method == 'POST' and form.is_valid():
        form.save()
        messages.success(request, 'Department updated!')
        return redirect('department_list')
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'departments/edit.html', {'form': form, 'department': department, 'notifications': notifications})

@login_required
@user_passes_test(is_superuser)
@csrf_protect
def department_delete_view(request, pk: int):
    department = get_object_or_404(Department, pk=pk)
    if request.method == 'POST':
        department.delete()
        messages.success(request, 'Department deleted!')
        return redirect('department_list')
    notifications = Notification.objects.filter(user=request.user).order_by('-created_at')
    return render(request, 'shared/confirm_delete.html', {'object': department, 'type': 'Department', 'cancel_url': 'department_list', 'notifications': notifications})
