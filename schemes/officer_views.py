"""Department officer scheme submission workflow (FR8)."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import ListView, TemplateView, View

from common.mixins import OfficerRequiredMixin
from schemes.forms import (
    SchemeCoreForm, build_proposed_data, core_initial_from_proposed,
    core_initial_from_scheme, parse_dynamic_rows, proposed_display, rows_from_proposed,
    rows_from_scheme,
)
from schemes.models import Scheme, SchemeSubmission


class OfficerDashboardView(OfficerRequiredMixin, TemplateView):
    template_name = "officer/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        own = SchemeSubmission.objects.filter(submitted_by=self.request.user)
        ctx.update({
            "total_submissions": own.count(),
            "pending_count": own.filter(status=SchemeSubmission.Status.PENDING).count(),
            "approved_count": own.filter(status=SchemeSubmission.Status.APPROVED).count(),
            "rejected_count": own.filter(status=SchemeSubmission.Status.REJECTED).count(),
            "recent_submissions": own[:8],
            "published_count": Scheme.objects.published().count(),
        })
        return ctx


class SubmissionListView(OfficerRequiredMixin, ListView):
    model = SchemeSubmission
    template_name = "officer/submission_list.html"
    context_object_name = "submissions"
    paginate_by = 15

    def get_queryset(self):
        qs = SchemeSubmission.objects.filter(submitted_by=self.request.user).select_related("scheme", "reviewed_by")
        status = self.request.GET.get("status", "").upper()
        if status in SchemeSubmission.Status.values:
            qs = qs.filter(status=status)
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx["selected_status"] = self.request.GET.get("status", "")
        return ctx


def _render_editor(request, form, criteria_rows, document_rows, existing_scheme=None,
                   submission=None, errors=None, status=200):
    schemes = Scheme.objects.published().order_by("title")
    return render(request, "officer/submission_form.html", {
        "form": form,
        "criteria_rows": criteria_rows,
        "document_rows": document_rows,
        "schemes": schemes,
        "existing_scheme": existing_scheme,
        "submission": submission,
        "row_errors": errors or [],
    }, status=status)


class SubmissionCreateView(OfficerRequiredMixin, View):
    """Create a new scheme or an update proposal with PENDING status."""

    def get(self, request):
        scheme_id = request.GET.get("scheme")
        existing = Scheme.objects.published().filter(pk=scheme_id).first() if scheme_id and scheme_id.isdigit() else None
        if existing:
            initial = core_initial_from_scheme(existing)
            criteria_rows, document_rows = rows_from_scheme(existing)
        else:
            initial, criteria_rows, document_rows = {}, [], []
        return _render_editor(request, SchemeCoreForm(initial=initial), criteria_rows, document_rows, existing)

    def post(self, request):
        form = SchemeCoreForm(request.POST)
        criteria_rows, document_rows, row_errors = parse_dynamic_rows(request.POST)
        scheme_id = request.POST.get("existing_scheme", "").strip()
        existing = Scheme.objects.published().filter(pk=scheme_id).first() if scheme_id.isdigit() else None
        if scheme_id and existing is None:
            row_errors.append("Selected scheme for update no longer exists or is not published.")

        if form.is_valid() and not row_errors:
            proposed = build_proposed_data(form, criteria_rows, document_rows)
            SchemeSubmission.objects.create(
                scheme=existing,
                change_type=SchemeSubmission.ChangeType.UPDATE if existing else SchemeSubmission.ChangeType.NEW,
                proposed_data=proposed,
                status=SchemeSubmission.Status.PENDING,
                submitted_by=request.user,
            )
            messages.success(request, "Scheme details submitted for administrator review.")
            return redirect("officer:submissions")
        return _render_editor(
            request, form, criteria_rows, document_rows, existing,
            errors=row_errors, status=400,
        )


class SubmissionReviseView(OfficerRequiredMixin, View):
    """Resubmit a rejected (or pending) submission with corrected information."""

    def get_object(self, request, pk):
        submission = get_object_or_404(SchemeSubmission, pk=pk)
        if submission.submitted_by != request.user and request.user.role != "ADMIN":
            raise PermissionDenied("You can only revise your own submissions.")
        return submission

    def get(self, request, pk):
        submission = self.get_object(request, pk)
        criteria_rows, document_rows = rows_from_proposed(submission.proposed_data)
        form = SchemeCoreForm(initial=core_initial_from_proposed(submission.proposed_data))
        return _render_editor(
            request, form, criteria_rows, document_rows,
            existing_scheme=submission.scheme, submission=submission,
        )

    def post(self, request, pk):
        submission = self.get_object(request, pk)
        form = SchemeCoreForm(request.POST)
        criteria_rows, document_rows, row_errors = parse_dynamic_rows(request.POST)
        if form.is_valid() and not row_errors:
            submission.proposed_data = build_proposed_data(form, criteria_rows, document_rows)
            submission.status = SchemeSubmission.Status.PENDING
            submission.review_remarks = ""
            submission.reviewed_by = None
            submission.reviewed_at = None
            submission.save()
            messages.success(request, "Revised scheme details resubmitted for review.")
            return redirect("officer:submissions")
        return _render_editor(
            request, form, criteria_rows, document_rows,
            existing_scheme=submission.scheme, submission=submission,
            errors=row_errors, status=400,
        )


class SubmissionDetailView(OfficerRequiredMixin, TemplateView):
    template_name = "officer/submission_detail.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        submission = get_object_or_404(SchemeSubmission, pk=kwargs["pk"])
        if submission.submitted_by != self.request.user and self.request.user.role != "ADMIN":
            raise PermissionDenied("You can only view your own submissions.")
        ctx["submission"] = submission
        ctx["display"] = proposed_display(submission.proposed_data)
        return ctx
