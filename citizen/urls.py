from django.urls import path

from citizen import views

app_name = "citizen"

urlpatterns = [
    path("", views.CitizenDashboardView.as_view(), name="dashboard"),
    path("saved/", views.SavedSchemeListView.as_view(), name="saved"),
    path("saved/<int:pk>/toggle/", views.SavedSchemeToggleView.as_view(), name="saved_toggle"),
    path("applications/", views.ApplicationProgressListView.as_view(), name="applications"),
    path("applications/new/", views.ApplicationProgressEditView.as_view(), name="application_create"),
    path("applications/<int:pk>/edit/", views.ApplicationProgressEditView.as_view(), name="application_edit"),
    path("applications/<int:pk>/delete/", views.ApplicationProgressDeleteView.as_view(), name="application_delete"),
    path("notifications/", views.NotificationListView.as_view(), name="notifications"),
    path("feedback/", views.FeedbackListView.as_view(), name="feedback"),
    path("feedback/new/", views.FeedbackCreateView.as_view(), name="feedback_create"),
]
