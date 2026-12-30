"""Master data and in-app notifications shared across the system."""
from django.conf import settings
from django.db import models


class District(models.Model):
    """The 14 districts of Kerala, used for district applicability and search."""

    name = models.CharField(max_length=50, unique=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Department(models.Model):
    """Government department that owns one or more schemes (FR10)."""

    name = models.CharField(max_length=150, unique=True)
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class SchemeCategory(models.Model):
    """Category used to group and filter schemes (FR2)."""

    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "scheme categories"

    def __str__(self):
        return self.name


class NotificationQuerySet(models.QuerySet):
    def for_citizen(self, user):
        district_id = None
        if hasattr(user, "profile"):
            district_id = user.profile.district_id
        district_id = district_id or user.district_id
        return self.filter(
            is_active=True,
        ).filter(
            models.Q(target=Notification.Target.ALL)
            | models.Q(target=Notification.Target.DISTRICT, district_id=district_id)
            | models.Q(target=Notification.Target.CITIZEN, citizen=user)
        )


class Notification(models.Model):
    """In-app notification about scheme updates (FR9). No email/SMS is sent."""

    class Target(models.TextChoices):
        ALL = "ALL", "All Citizens"
        DISTRICT = "DISTRICT", "Specific District"
        CITIZEN = "CITIZEN", "Specific Citizen"

    title = models.CharField(max_length=200)
    message = models.TextField()
    target = models.CharField(max_length=10, choices=Target.choices, default=Target.ALL)
    district = models.ForeignKey(District, null=True, blank=True, on_delete=models.SET_NULL)
    citizen = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
        related_name="notifications",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="created_notifications",
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = NotificationQuerySet.as_manager()

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return self.title


class ActivityLog(models.Model):
    """Simple audit trail supporting administrator activity monitoring (FR10)."""

    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
        related_name="activity_logs",
    )
    action = models.CharField(max_length=200)
    detail = models.CharField(max_length=300, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.actor or 'System'}: {self.action}"


def log_activity(user, action, detail=""):
    ActivityLog.objects.create(actor=user, action=action, detail=detail[:300])
