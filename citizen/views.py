"""Citizen dashboard and personal modules (FR6, FR7, FR9)."""
from django.contrib import messages
from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views import View
from django.views.generic import CreateView, ListView, TemplateView

from citizen.forms import ApplicationProgressForm, FeedbackForm
from citizen.models import ApplicationProgress, FeedbackEnquiry, SavedScheme
from common.mixins import CitizenRequiredMixin
from common.models import Notification
from schemes.eligibility import assess_published_schemes, get_or_create_profile
from schemes.models import Scheme


class CitizenDashboardView(CitizenRequiredMixin, TemplateView):
    template_name = "citizen/dashboard.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        profile = get_or_create_profile(self.request.user)
        results = assess_published_schemes(profile)
        ctx.update({
            "saved_count": SavedScheme.objects.filter(citizen=self.request.user).count(),
            "application_count": ApplicationProgress.objects.filter(citizen=self.request.user).count(),
            "feedback_count": FeedbackEnquiry.objects.filter(citizen=self.request.user).count(),
            "notification_count": Notification.objects.for_citizen(self.request.user).count(),
            "matched_count": sum(1 for r in results if r["result"]["status"] == "MATCHED"),
            "top_matches": [r for r in results if r["result"]["status"] == "MATCHED"][:4],
            "profile_complete": all(
                profile.eligibility_values().get(f) not in (None, "")
                for f in ("age", "annual_income", "gender", "category", "occupation", "district")
            ),
        })
        return ctx


class SavedSchemeListView(CitizenRequiredMixin, ListView):
    model = SavedScheme
    template_name = "citizen/saved_list.html"
    context_object_name = "saved_items"

    def get_queryset(self):
        return SavedScheme.objects.filter(citizen=self.request.user).select_related("scheme", "scheme__department")


class SavedSchemeToggleView(CitizenRequiredMixin, View):
    """Save or remove a scheme from the citizen's saved list (FR6)."""

    def post(self, request, pk):
        scheme = get_object_or_404(Scheme.objects.published(), pk=pk)
        existing = SavedScheme.objects.filter(citizen=request.user, scheme=scheme).first()
        if existing:
            existing.delete()
            messages.info(request, f"Removed '{scheme.title}' from your saved schemes.")
        else:
            SavedScheme.objects.create(citizen=request.user, scheme=scheme)
            messages.success(request, f"Saved '{scheme.title}' for later reference.")
        next_url = request.POST.get("next") or request.META.get("HTTP_REFERER") or reverse("citizen:saved")
        if not next_url.startswith("/"):
            next_url = reverse("citizen:saved")
        return redirect(next_url)


class ApplicationProgressListView(CitizenRequiredMixin, ListView):
    model = ApplicationProgress
    template_name = "citizen/application_list.html"
    context_object_name = "applications"

    def get_queryset(self):
        return ApplicationProgress.objects.filter(citizen=self.request.user).select_related("scheme")


class ApplicationProgressEditView(CitizenRequiredMixin, View):
    """Add or update the citizen's own application status (FR7)."""

    template_name = "citizen/application_form.html"

    def get_instance(self, request, pk=None):
        if pk is None:
            return None
        obj = get_object_or_404(ApplicationProgress, pk=pk)
        if obj.citizen != request.user:
            raise PermissionDenied("You can only edit your own application records.")
        return obj

    def get(self, request, pk=None):
        instance = self.get_instance(request, pk)
        form = ApplicationProgressForm(instance=instance, citizen=request.user)
        return render(request, self.template_name, {"form": form, "instance": instance})

    def post(self, request, pk=None):
        instance = self.get_instance(request, pk)
        form = ApplicationProgressForm(request.POST, instance=instance, citizen=request.user)
        if form.is_valid():
            obj = form.save(commit=False)
            obj.citizen = request.user
            obj.save()
            messages.success(request, "Application progress saved.")
            return redirect("citizen:applications")
        return render(request, self.template_name, {"form": form, "instance": instance}, status=400)


class ApplicationProgressDeleteView(CitizenRequiredMixin, View):
    def post(self, request, pk):
        obj = get_object_or_404(ApplicationProgress, pk=pk)
        if obj.citizen != request.user:
            raise PermissionDenied("You can only delete your own application records.")
        obj.delete()
        messages.info(request, "Application record removed.")
        return redirect("citizen:applications")


class NotificationListView(CitizenRequiredMixin, ListView):
    model = Notification
    template_name = "citizen/notifications.html"
    context_object_name = "notifications"
    paginate_by = 20

    def get_queryset(self):
        return Notification.objects.for_citizen(self.request.user)


class FeedbackCreateView(CitizenRequiredMixin, CreateView):
    model = FeedbackEnquiry
    form_class = FeedbackForm
    template_name = "citizen/feedback_form.html"

    def form_valid(self, form):
        form.instance.citizen = self.request.user
        messages.success(self.request, "Your feedback/enquiry has been submitted.")
        return super().form_valid(form)

    def get_success_url(self):
        return reverse("citizen:feedback")


class FeedbackListView(CitizenRequiredMixin, ListView):
    model = FeedbackEnquiry
    template_name = "citizen/feedback_list.html"
    context_object_name = "items"

    def get_queryset(self):
        return FeedbackEnquiry.objects.filter(citizen=self.request.user)
