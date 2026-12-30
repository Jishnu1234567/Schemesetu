"""Small context values available in every template."""
from common.models import Notification
from schemes.eligibility import FIELD_CHOICES, OPERATOR_CHOICES


def site_context(request):
    ctx = {
        "field_choices": FIELD_CHOICES,
        "operator_choices": OPERATOR_CHOICES,
    }
    if request.user.is_authenticated and request.user.role == "CITIZEN":
        notices = Notification.objects.for_citizen(request.user)[:5]
        ctx.update({
            "citizen_notifications": notices,
            "citizen_notification_count": notices.count(),
        })
    if request.user.is_authenticated and request.user.role == "ADMIN":
        from schemes.models import SchemeSubmission
        ctx["admin_pending_count"] = SchemeSubmission.objects.filter(
            status=SchemeSubmission.Status.PENDING
        ).count()
    return ctx
