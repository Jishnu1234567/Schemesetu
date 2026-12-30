"""Administrator management views (FR9, FR10)."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View
from django.views.generic import CreateView, ListView, UpdateView

from accounts.models import User
from adminpanel.forms import (
    AdminUserForm, CategoryForm, DepartmentForm, FeedbackReplyForm, NotificationForm,
)
from citizen.models import FeedbackEnquiry
from common.mixins import AdminRequiredMixin
from common.models import ActivityLog, Department, Notification, SchemeCategory, log_activity
from schemes.forms import (
    SchemeCoreForm, apply_proposed_data, core_initial_from_scheme, parse_dynamic_rows,
    proposed_display, rows_from_scheme,
)
from schemes.models import Scheme, SchemeSubmission


class AdminDashboardView(AdminRequiredMixin, ListView):
    model = SchemeSubmission
    template_name = "adminpanel/dashboard.html"
    context_object_name = "pending_submissions"

    def get_queryset(self):
        return SchemeSubmission.objects.filter(status=SchemeSubmission.Status.PENDING).select_related("submitted_by")[:8]

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            "citizen_count": User.objects.filter(role=User.Role.CITIZEN).count(),
            "officer_count": User.objects.filter(role=User.Role.OFFICER).count(),
            "department_count": Department.objects.count(),
            "published_count": Scheme.objects.published().count(),
            "pending_count": SchemeSubmission.objects.filter(status=SchemeSubmission.Status.PENDING).count(),
            "open_feedback_count": FeedbackEnquiry.objects.exclude(status=FeedbackEnquiry.Status.RESOLVED).count(),
            "recent_activity": ActivityLog.objects.select_related("actor")[:10],
        })
        return ctx


class AdminSubmissionListView(AdminRequiredMixin, ListView):
    model = SchemeSubmission
    template_name = "adminpanel/submission_list.html"
    context_object_name = "submissions"
    paginate_by = 20

    def get_queryset(self):
        qs = SchemeSubmission.objects.select_related("submitted_by", "scheme", "reviewed_by")
        status = self.request.GET.get("status", "").upper()
        if status in SchemeSubmission.Status.values:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["selected_status"] = self.request.GET.get("status", "")
        return ctx


class SubmissionReviewView(AdminRequiredMixin, View):
    """Approve or reject an officer submission (FR8, FR10)."""

    template_name = "adminpanel/submission_review.html"

    def get(self, request, pk):
        submission = get_object_or_404(SchemeSubmission, pk=pk)
        return render(request, self.template_name, {
            "submission": submission,
            "display": proposed_display(submission.proposed_data),
            "current_scheme": submission.scheme,
        })

    def post(self, request, pk):
        submission = get_object_or_404(SchemeSubmission, pk=pk)
        if submission.status != SchemeSubmission.Status.PENDING:
            messages.error(request, "This submission has already been reviewed.")
            return redirect("adminpanel:submissions")
        decision = request.POST.get("decision")
        remarks = request.POST.get("review_remarks", "").strip()
        if decision not in ("approve", "reject"):
            messages.error(request, "Invalid review decision.")
            return redirect("adminpanel:submission_review", pk=pk)

        submission.reviewed_by = request.user
        submission.reviewed_at = timezone.now()
        submission.review_remarks = remarks
        if decision == "approve":
            scheme = submission.scheme
            if scheme is None:
                scheme = Scheme(submitted_by=submission.submitted_by)
            apply_proposed_data(scheme, submission.proposed_data, request.user, remarks)
            submission.scheme = scheme
            submission.status = SchemeSubmission.Status.APPROVED
            log_activity(request.user, "Approved scheme submission", submission.proposed_data.get("title", ""))
            messages.success(request, f"'{scheme.title}' is now published.")
        else:
            submission.status = SchemeSubmission.Status.REJECTED
            log_activity(request.user, "Rejected scheme submission", submission.proposed_data.get("title", ""))
            messages.warning(request, "Submission rejected. The officer can revise and resubmit it.")
        submission.save()
        return redirect("adminpanel:submissions")


class UserListView(AdminRequiredMixin, ListView):
    model = User
    template_name = "adminpanel/user_list.html"
    context_object_name = "users"
    paginate_by = 20

    def get_queryset(self):
        qs = User.objects.order_by("role", "username")
        role = self.request.GET.get("role", "").upper()
        if role in User.Role.values:
            qs = qs.filter(role=role)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["selected_role"] = self.request.GET.get("role", "")
        return ctx


class UserEditView(AdminRequiredMixin, UpdateView):
    model = User
    form_class = AdminUserForm
    template_name = "adminpanel/user_form.html"

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs["request_user"] = self.request.user
        return kwargs

    def get_success_url(self):
        messages.success(self.request, "User account updated.")
        log_activity(self.request.user, "Updated user account", self.object.username)
        return reverse("adminpanel:users")


# --- Departments and categories -------------------------------------------------

class DepartmentListView(AdminRequiredMixin, ListView):
    model = Department
    template_name = "adminpanel/department_list.html"
    context_object_name = "departments"


class DepartmentCreateView(AdminRequiredMixin, CreateView):
    model = Department
    form_class = DepartmentForm
    template_name = "adminpanel/department_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Department added.")
        log_activity(self.request.user, "Added department", form.instance.name)
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("adminpanel:departments")


class DepartmentEditView(AdminRequiredMixin, UpdateView):
    model = Department
    form_class = DepartmentForm
    template_name = "adminpanel/department_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Department updated.")
        log_activity(self.request.user, "Updated department", form.instance.name)
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("adminpanel:departments")


class CategoryListView(AdminRequiredMixin, ListView):
    model = SchemeCategory
    template_name = "adminpanel/category_list.html"
    context_object_name = "categories"


class CategoryCreateView(AdminRequiredMixin, CreateView):
    model = SchemeCategory
    form_class = CategoryForm
    template_name = "adminpanel/category_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Scheme category added.")
        log_activity(self.request.user, "Added category", form.instance.name)
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("adminpanel:categories")


class CategoryEditView(AdminRequiredMixin, UpdateView):
    model = SchemeCategory
    form_class = CategoryForm
    template_name = "adminpanel/category_form.html"

    def form_valid(self, form):
        messages.success(self.request, "Scheme category updated.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("adminpanel:categories")


# --- Published schemes and criteria ---------------------------------------------

class PublishedSchemeListView(AdminRequiredMixin, ListView):
    model = Scheme
    template_name = "adminpanel/scheme_list.html"
    context_object_name = "schemes"
    paginate_by = 20

    def get_queryset(self):
        qs = Scheme.objects.select_related("department", "category").prefetch_related("districts")
        status = self.request.GET.get("status", "").upper()
        if status in Scheme.Status.values:
            qs = qs.filter(status=status)
        q = self.request.GET.get("q", "").strip()
        if q:
            qs = qs.filter(title__icontains=q)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["selected_status"] = self.request.GET.get("status", "")
        ctx["q"] = self.request.GET.get("q", "")
        return ctx


class AdminSchemeEditView(AdminRequiredMixin, View):
    """Edit a published scheme's details, criteria and document checklist directly."""

    template_name = "adminpanel/scheme_form.html"

    def get(self, request, pk):
        scheme = get_object_or_404(Scheme, pk=pk)
        criteria, documents = rows_from_scheme(scheme)
        return render(request, self.template_name, {
            "scheme": scheme,
            "form": SchemeCoreForm(initial=core_initial_from_scheme(scheme)),
            "criteria_rows": criteria,
            "document_rows": documents,
            "row_errors": [],
        })

    def post(self, request, pk):
        scheme = get_object_or_404(Scheme, pk=pk)
        form = SchemeCoreForm(request.POST)
        criteria, documents, row_errors = parse_dynamic_rows(request.POST)
        if form.is_valid() and not row_errors:
            data = {
                "title": form.cleaned_data["title"],
                "department_id": form.cleaned_data["department"].pk,
                "category_id": form.cleaned_data["category"].pk,
                "district_ids": [d.pk for d in form.cleaned_data["districts"]],
                "short_description": form.cleaned_data["short_description"],
                "benefits": form.cleaned_data["benefits"],
                "eligibility_summary": form.cleaned_data["eligibility_summary"],
                "application_procedure": form.cleaned_data["application_procedure"],
                "official_link": form.cleaned_data["official_link"],
                "criteria": criteria,
                "documents": documents,
            }
            apply_proposed_data(scheme, data, request.user, "Direct administrator update")
            log_activity(request.user, "Updated scheme", scheme.title)
            messages.success(request, "Scheme details, criteria and documents updated.")
            return redirect("adminpanel:schemes")
        return render(request, self.template_name, {
            "scheme": scheme,
            "form": form,
            "criteria_rows": criteria,
            "document_rows": documents,
            "row_errors": row_errors,
        }, status=400)


class SchemeStatusToggleView(AdminRequiredMixin, View):
    def post(self, request, pk):
        scheme = get_object_or_404(Scheme, pk=pk)
        if scheme.status == Scheme.Status.PUBLISHED:
            scheme.status = Scheme.Status.UNPUBLISHED
            messages.info(request, f"'{scheme.title}' was unpublished.")
        else:
            scheme.status = Scheme.Status.PUBLISHED
            scheme.published_at = timezone.now()
            messages.success(request, f"'{scheme.title}' is published again.")
        scheme.save(update_fields=["status", "published_at", "updated_at"])
        log_activity(request.user, "Changed scheme publication status", scheme.title)
        return redirect("adminpanel:schemes")


# --- Notifications and feedback -------------------------------------------------

class NotificationListView(AdminRequiredMixin, ListView):
    model = Notification
    template_name = "adminpanel/notification_list.html"
    context_object_name = "notifications"


class NotificationCreateView(AdminRequiredMixin, CreateView):
    model = Notification
    form_class = NotificationForm
    template_name = "adminpanel/notification_form.html"

    def form_valid(self, form):
        form.instance.created_by = self.request.user
        messages.success(self.request, "Notification published.")
        log_activity(self.request.user, "Posted notification", form.instance.title)
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("adminpanel:notifications")


class NotificationToggleView(AdminRequiredMixin, View):
    def post(self, request, pk):
        notice = get_object_or_404(Notification, pk=pk)
        notice.is_active = not notice.is_active
        notice.save(update_fields=["is_active"])
        messages.info(request, "Notification visibility updated.")
        return redirect("adminpanel:notifications")


class FeedbackListView(AdminRequiredMixin, ListView):
    model = FeedbackEnquiry
    template_name = "adminpanel/feedback_list.html"
    context_object_name = "items"

    def get_queryset(self):
        qs = FeedbackEnquiry.objects.select_related("citizen")
        status = self.request.GET.get("status", "").upper()
        if status in FeedbackEnquiry.Status.values:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["selected_status"] = self.request.GET.get("status", "")
        return ctx


class FeedbackReplyView(AdminRequiredMixin, View):
    template_name = "adminpanel/feedback_reply.html"

    def get(self, request, pk):
        item = get_object_or_404(FeedbackEnquiry, pk=pk)
        return render(request, self.template_name, {
            "item": item,
            "form": FeedbackReplyForm(instance=item),
        })

    def post(self, request, pk):
        item = get_object_or_404(FeedbackEnquiry, pk=pk)
        form = FeedbackReplyForm(request.POST, instance=item)
        if form.is_valid():
            if form.cleaned_data["status"] == FeedbackEnquiry.Status.RESOLVED and not form.cleaned_data["admin_reply"]:
                form.add_error("admin_reply", "Add a reply before marking as resolved.")
                return render(request, self.template_name, {"item": item, "form": form}, status=400)
            form.save()
            log_activity(request.user, f"Responded to {item.get_type_display().lower()}", item.subject)
            messages.success(request, "Response saved.")
            return redirect("adminpanel:feedback")
        return render(request, self.template_name, {"item": item, "form": form}, status=400)


class ActivityLogView(AdminRequiredMixin, ListView):
    model = ActivityLog
    template_name = "adminpanel/activity_log.html"
    context_object_name = "logs"
    paginate_by = 30
