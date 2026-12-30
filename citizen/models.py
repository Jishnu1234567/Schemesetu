"""Citizen personal records (FR6, FR7, FR9). All records are strictly private per citizen."""
from django.conf import settings
from django.db import models

from schemes.models import Scheme


class SavedScheme(models.Model):
    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="saved_schemes"
    )
    scheme = models.ForeignKey(Scheme, on_delete=models.CASCADE, related_name="saved_by")
    saved_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-saved_at"]
        constraints = [models.UniqueConstraint(fields=["citizen", "scheme"], name="unique_saved_scheme")]

    def __str__(self):
        return f"{self.citizen.username} saved {self.scheme.title}"


class ApplicationProgress(models.Model):
    """Progress entered by the citizen themselves; no external portal integration (FR7)."""

    class Status(models.TextChoices):
        NOT_STARTED = "NOT_STARTED", "Not yet applied"
        SUBMITTED = "SUBMITTED", "Application submitted"
        UNDER_REVIEW = "UNDER_REVIEW", "Under review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"
        OTHER = "OTHER", "Other"

    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="applications"
    )
    scheme = models.ForeignKey(Scheme, on_delete=models.CASCADE, related_name="tracked_by")
    reference_no = models.CharField(max_length=100, blank=True, help_text="Reference number you received from the official portal/office")
    status = models.CharField(max_length=15, choices=Status.choices, default=Status.NOT_STARTED)
    notes = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-updated_at"]
        constraints = [models.UniqueConstraint(fields=["citizen", "scheme"], name="unique_citizen_application")]
        verbose_name_plural = "application progress records"

    def __str__(self):
        return f"{self.citizen.username} - {self.scheme.title} ({self.get_status_display()})"


class FeedbackEnquiry(models.Model):
    class Type(models.TextChoices):
        FEEDBACK = "FEEDBACK", "Feedback"
        ENQUIRY = "ENQUIRY", "Enquiry"

    class Status(models.TextChoices):
        OPEN = "OPEN", "Open"
        IN_REVIEW = "IN_REVIEW", "In review"
        RESOLVED = "RESOLVED", "Resolved"

    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="feedback_items"
    )
    type = models.CharField(max_length=10, choices=Type.choices, default=Type.FEEDBACK)
    subject = models.CharField(max_length=200)
    message = models.TextField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.OPEN)
    admin_reply = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.get_type_display()}: {self.subject}"
