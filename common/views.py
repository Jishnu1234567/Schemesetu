"""Public landing page for SchemeSetu."""
from django.views.generic import TemplateView

from common.models import Department, District, SchemeCategory
from schemes.models import Scheme


class HomeView(TemplateView):
    template_name = "home.html"

    def get_context_data(self, **kwargs):
        ctx = super().get_context_data(**kwargs)
        ctx.update({
            "published_count": Scheme.objects.published().count(),
            "department_count": Department.objects.filter(is_active=True).count(),
            "district_count": District.objects.count(),
            "featured_schemes": Scheme.objects.published().select_related(
                "department", "category"
            )[:6],
            "categories": SchemeCategory.objects.all()[:8],
        })
        return ctx
