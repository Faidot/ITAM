
from django.db import models
from django.contrib.auth.models import User

class Company(models.Model):
    name = models.CharField(max_length=150, unique=True)
    short_name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self) -> str:
        return f"{self.name} ({self.short_name})"

class Department(models.Model):
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="departments")
    name = models.CharField(max_length=150)

    class Meta:
        unique_together = ("company", "name")
        ordering = ["company__name", "name"]

    def __str__(self) -> str:
        return f"{self.company.short_name} - {self.name}"

class Notification(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    message = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    read = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.user.username}: {self.message}"

class AppSettings(models.Model):
    app_name = models.CharField(max_length=100, default='MyApp')

    def __str__(self):
        return self.app_name

    class Meta:
        verbose_name = 'App Setting'
        verbose_name_plural = 'App Settings'


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='profile')
    image = models.ImageField(upload_to='profile_images/', blank=True, null=True)
    phone = models.CharField(max_length=20, blank=True, null=True)
    address = models.CharField(max_length=255, blank=True, null=True)
    bio = models.TextField(blank=True, null=True)
    date_of_birth = models.DateField(blank=True, null=True)
    gender = models.CharField(max_length=20, blank=True, null=True)
    linkedin = models.URLField(blank=True, null=True)

    github = models.URLField(blank=True, null=True)
    just_approved = models.BooleanField(default=False)

    def __str__(self):
        return f"Profile of {self.user.username}"

