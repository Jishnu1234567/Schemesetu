"""Scheme catalogue, eligibility criteria, document checklist and review submissions."""
from django.conf import settings
from django.db import models
from django.urls import reverse

from common.models import Department, District, SchemeCategory
from schemes.eligibility import ELIGIBILITY_FIELDS, FIELD_CHOICES, OPERATOR_CHOICES


class SchemeQuerySet(models.QuerySet):
    def published(self):
        return self.filter(status=Scheme.Status.PUBLISHED)


class Scheme(models.Model):
    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Review"
        PUBLISHED = "PUBLISHED", "Published"
        REJECTED = "REJECTED", "Rejected"
        UNPUBLISHED = "UNPUBLISHED", "Unpublished"

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=220, unique=True)
    short_description = models.CharField(max_length=300, blank=True)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="schemes")
    category = models.ForeignKey(SchemeCategory, on_delete=models.PROTECT, related_name="schemes")
    districts = models.ManyToManyField(District, blank=True, related_name="schemes")
    benefits = models.TextField()
    eligibility_summary = models.TextField(blank=True)
    application_procedure = models.TextField(blank=True)
    official_link = models.URLField(blank=True, help_text="Official government application website")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="schemes_submitted",
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="schemes_reviewed",
    )
    review_remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(null=True, blank=True)

    objects = SchemeQuerySet.as_manager()

    class Meta:
        ordering = ["-published_at", "-updated_at"]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse("schemes:detail", kwargs={"slug": self.slug})

    @property
    def district_applicability(self):
        names = list(self.districts.values_list("name", flat=True))
        return ", ".join(names) if names else "All Kerala"

    def applies_to_district(self, district):
        if not district:
            return True
        return not self.districts.exists() or self.districts.filter(pk=district.pk).exists()


class EligibilityCriterion(models.Model):
    """One structured rule compared with a citizen's profile (FR3)."""

    scheme = models.ForeignKey(Scheme, on_delete=models.CASCADE, related_name="criteria")
    field = models.CharField(max_length=30, choices=FIELD_CHOICES)
    operator = models.CharField(max_length=10, choices=OPERATOR_CHOICES)
    value = models.CharField(max_length=150)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["field"]
        constraints = [
            models.UniqueConstraint(
                fields=["scheme", "field", "operator", "value"],
                name="unique_scheme_criterion",
            )
        ]

    def label(self):
        return ELIGIBILITY_FIELDS.get(self.field, {}).get("label", self.field)

    def __str__(self):
        return f"{self.label()} {self.operator} {self.value}"


class SchemeDocument(models.Model):
    """A required document name shown in the scheme-wise checklist (FR5)."""

    scheme = models.ForeignKey(Scheme, on_delete=models.CASCADE, related_name="documents")
    name = models.CharField(max_length=200)
    description = models.CharField(max_length=255, blank=True)
    is_mandatory = models.BooleanField(default=True)

    class Meta:
        ordering = ["name"]
        constraints = [
            models.UniqueConstraint(fields=["scheme", "name"], name="unique_scheme_document")
        ]

    def __str__(self):
        return self.name


class SchemeSubmission(models.Model):
    """Officer proposal for a new scheme or an update (FR8).

    Proposed data is stored as a snapshot so a published scheme is never changed
    until an administrator approves the submission (FR10).
    """

    class ChangeType(models.TextChoices):
        NEW = "NEW", "New Scheme"
        UPDATE = "UPDATE", "Update Existing Scheme"

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending Review"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    scheme = models.ForeignKey(
        Scheme, null=True, blank=True, on_delete=models.SET_NULL, related_name="submissions"
    )
    change_type = models.CharField(max_length=10, choices=ChangeType.choices, default=ChangeType.NEW)
    proposed_data = models.JSONField()
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    submitted_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="submissions"
    )
    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="reviewed_submissions",
    )
    review_remarks = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-updated_at"]

    def __str__(self):
        return f"{self.get_change_type_display()}: {self.proposed_data.get('title', 'Untitled')} ({self.status})"
