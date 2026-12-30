from django.urls import path

from schemes import officer_views

app_name = "officer"

urlpatterns = [
    path("", officer_views.OfficerDashboardView.as_view(), name="dashboard"),
    path("submissions/", officer_views.SubmissionListView.as_view(), name="submissions"),
    path("submissions/new/", officer_views.SubmissionCreateView.as_view(), name="submission_create"),
    path("submissions/<int:pk>/", officer_views.SubmissionDetailView.as_view(), name="submission_detail"),
    path("submissions/<int:pk>/revise/", officer_views.SubmissionReviseView.as_view(), name="submission_revise"),
]
