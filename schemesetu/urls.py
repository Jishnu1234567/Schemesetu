"""URL configuration for SchemeSetu project."""
from django.contrib import admin
from django.urls import include, path

from common import views as common_views

urlpatterns = [
    path("", common_views.HomeView.as_view(), name="home"),
    path("accounts/", include("accounts.urls")),
    path("schemes/", include("schemes.urls")),
    path("officer/", include("schemes.officer_urls")),
    path("citizen/", include("citizen.urls")),
    path("admin/", include("adminpanel.urls")),
    path("django-admin/", admin.site.urls),
]
