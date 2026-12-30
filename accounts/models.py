"""User accounts with roles and citizen profile data used for eligibility checks."""
from datetime import date

from django.contrib.auth.models import AbstractUser
from django.db import models

from common.models import District


class User(AbstractUser):
    class Role(models.TextChoices):
        CITIZEN = "CITIZEN", "Citizen"
        OFFICER = "OFFICER", "Department Officer"
        ADMIN = "ADMIN", "Administrator"

    role = models.CharField(max_length=10, choices=Role.choices, default=Role.CITIZEN)
    phone = models.CharField(max_length=15, blank=True)
    district = models.ForeignKey(
        District, null=True, blank=True, on_delete=models.SET_NULL, related_name="users"
    )

    @property
    def role_label(self):
        return self.get_role_display()

    def dashboard_url(self):
        from django.urls import reverse

        if self.role == self.Role.ADMIN:
            return reverse("adminpanel:dashboard")
        if self.role == self.Role.OFFICER:
            return reverse("officer:dashboard")
        return reverse("citizen:dashboard")

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.role_label})"


class CitizenProfile(models.Model):
    """Citizen-provided information compared with scheme eligibility criteria (FR3)."""

    class Gender(models.TextChoices):
        MALE = "Male", "Male"
        FEMALE = "Female", "Female"
        OTHER = "Other", "Other"

    class Category(models.TextChoices):
        GENERAL = "General", "General"
        OBC = "OBC", "OBC"
        SC = "SC", "SC"
        ST = "ST", "ST"
        OTHER = "Other", "Other"

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    date_of_birth = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=10, choices=Gender.choices, blank=True)
    annual_income = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True,
        help_text="Annual household income in rupees",
    )
    category = models.CharField(max_length=20, choices=Category.choices, blank=True)
    occupation = models.CharField(max_length=100, blank=True)
    district = models.ForeignKey(
        District, null=True, blank=True, on_delete=models.SET_NULL, related_name="profiles"
    )
    address = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def age(self):
        if not self.date_of_birth:
            return None
        today = date.today()
        return today.year - self.date_of_birth.year - (
            (today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day)
        )

    def eligibility_values(self):
        """Map criterion field keys to values supplied by this citizen."""
        return {
            "age": self.age,
            "annual_income": self.annual_income,
            "gender": self.gender,
            "category": self.category,
            "occupation": self.occupation,
            "district": self.district.name if self.district else (self.user.district.name if self.user.district else None),
        }

    def __str__(self):
        return f"Profile of {self.user.username}"
