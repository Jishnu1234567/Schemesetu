from django.urls import path

from schemes import views

app_name = "schemes"

urlpatterns = [
    path("", views.SchemeListView.as_view(), name="list"),
    path("eligibility/", views.EligibilityView.as_view(), name="eligibility"),
    path("<slug:slug>/", views.SchemeDetailView.as_view(), name="detail"),
]
