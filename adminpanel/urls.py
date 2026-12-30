from django.urls import path

from adminpanel import views

app_name = "adminpanel"

urlpatterns = [
    path("", views.AdminDashboardView.as_view(), name="dashboard"),
    path("submissions/", views.AdminSubmissionListView.as_view(), name="submissions"),
    path("submissions/<int:pk>/review/", views.SubmissionReviewView.as_view(), name="submission_review"),
    path("users/", views.UserListView.as_view(), name="users"),
    path("users/<int:pk>/edit/", views.UserEditView.as_view(), name="user_edit"),
    path("departments/", views.DepartmentListView.as_view(), name="departments"),
    path("departments/new/", views.DepartmentCreateView.as_view(), name="department_create"),
    path("departments/<int:pk>/edit/", views.DepartmentEditView.as_view(), name="department_edit"),
    path("categories/", views.CategoryListView.as_view(), name="categories"),
    path("categories/new/", views.CategoryCreateView.as_view(), name="category_create"),
    path("categories/<int:pk>/edit/", views.CategoryEditView.as_view(), name="category_edit"),
    path("schemes/", views.PublishedSchemeListView.as_view(), name="schemes"),
    path("schemes/<int:pk>/edit/", views.AdminSchemeEditView.as_view(), name="scheme_edit"),
    path("schemes/<int:pk>/toggle/", views.SchemeStatusToggleView.as_view(), name="scheme_toggle"),
    path("notifications/", views.NotificationListView.as_view(), name="notifications"),
    path("notifications/new/", views.NotificationCreateView.as_view(), name="notification_create"),
    path("notifications/<int:pk>/toggle/", views.NotificationToggleView.as_view(), name="notification_toggle"),
    path("feedback/", views.FeedbackListView.as_view(), name="feedback"),
    path("feedback/<int:pk>/reply/", views.FeedbackReplyView.as_view(), name="feedback_reply"),
    path("activity/", views.ActivityLogView.as_view(), name="activity"),
]
