"""Citizen-facing scheme discovery, details and eligibility assessment (FR2-FR5)."""
from django.db.models import Q
from django.views.generic import DetailView, ListView, TemplateView

from common.mixins import CitizenRequiredMixin
from common.models import Department, District, SchemeCategory
from schemes.eligibility import (
    RESULT_LABELS, assess_published_schemes, assess_scheme, get_or_create_profile,
)
from schemes.models import Scheme


class SchemeListView(ListView):
    """Search published schemes by keyword, category, department and district (FR2)."""

    model = Scheme
    template_name = "schemes/list.html"
    context_object_name = "schemes"
    paginate_by = 12

    def get_queryset(self):
        qs = Scheme.objects.published().select_related("department", "category").prefetch_related("districts")
        params = self.request.GET
        q = params.get("q", "").strip()
        category = params.get("category", "").strip()
        department = params.get("department", "").strip()
        district = params.get("district", "").strip()

        if q:
            qs = qs.filter(
                Q(title__icontains=q)
                | Q(short_description__icontains=q)
                | Q(benefits__icontains=q)
                | Q(eligibility_summary__icontains=q)
            )
        if category.isdigit():
            qs = qs.filter(category_id=int(category))
        if department.isdigit():
            qs = qs.filter(department_id=int(department))
        if district.isdigit():
            qs = qs.filter(
                Q(districts__id=int(district)) | Q(districts__isnull=True)
            ).distinct()
        return qs

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            "categories": SchemeCategory.objects.all(),
            "departments": Department.objects.filter(is_active=True),
            "districts": District.objects.all(),
            "filters": {k: self.request.GET.get(k, "") for k in ("q", "category", "department", "district")},
        })
        return ctx


class SchemeDetailView(DetailView):
    """Benefits, conditions, document checklist, procedure and official link (FR4, FR5)."""

    model = Scheme
    template_name = "schemes/detail.html"
    context_object_name = "scheme"

    def get_queryset(self):
        return Scheme.objects.published().select_related("department", "category").prefetch_related(
            "districts", "criteria", "documents"
        )

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        user = self.request.user
        is_citizen = user.is_authenticated and user.role == "CITIZEN"
        ctx["is_saved"] = False
        ctx["assessment"] = None
        if is_citizen:
            from citizen.models import SavedScheme

            ctx["is_saved"] = SavedScheme.objects.filter(
                citizen=user, scheme=self.object
            ).exists()
            profile = get_or_create_profile(user)
            ctx["assessment"] = assess_scheme(self.object, profile)
        return ctx


class EligibilityView(CitizenRequiredMixin, TemplateView):
    """Compare the citizen's profile with all published scheme criteria (FR3)."""

    template_name = "schemes/eligibility.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        profile = get_or_create_profile(self.request.user)
        all_results = assess_published_schemes(profile)
        selected = self.request.GET.get("result", "ALL").upper()
        results = all_results if selected == "ALL" else [
            item for item in all_results if item["result"]["status"] == selected
        ]
        counts = {key: 0 for key in RESULT_LABELS}
        for item in all_results:
            counts[item["result"]["status"]] += 1
        ctx.update({
            "profile": profile,
            "results": results,
            "counts": counts,
            "selected_result": selected,
            "result_labels": RESULT_LABELS,
            "profile_complete": all(
                profile.eligibility_values().get(field) not in (None, "")
                for field in ("age", "annual_income", "gender", "category", "occupation", "district")
            ),
        })
        return ctx
