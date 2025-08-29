from django.contrib import admin
from .models import AppSettings, Profile, Notification, Company, Department

@admin.register(AppSettings)
class AppSettingsAdmin(admin.ModelAdmin):
    list_display = ("app_name",)

@admin.register(Profile)
class ProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "phone", "gender", "just_approved")
    search_fields = ("user__username", "user__email", "phone")

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    list_display = ("user", "message", "created_at", "read")
    list_filter = ("read", "created_at")
    search_fields = ("user__username", "message")

@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = ("name", "short_name")
    search_fields = ("name", "short_name")

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("name", "company")
    list_filter = ("company",)
    search_fields = ("name", "company__name", "company__short_name")
