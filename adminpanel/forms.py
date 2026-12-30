"""Administrative forms (FR9, FR10)."""
from django import forms

from accounts.models import User
from citizen.models import FeedbackEnquiry
from common.models import Department, Notification, SchemeCategory


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = field.widget.attrs.get("class", "")
            widget = field.widget
            if isinstance(widget, forms.CheckboxInput):
                field.widget.attrs["class"] = (css + " form-check-input").strip()
            else:
                field.widget.attrs["class"] = (css + " form-control").strip()


class DepartmentForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Department
        fields = ("name", "description", "is_active")


class CategoryForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = SchemeCategory
        fields = ("name", "description")


class AdminUserForm(StyledFormMixin, forms.ModelForm):
    def __init__(self, *args, request_user=None, **kwargs):
        self.request_user = request_user
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned = super().clean()
        if self.request_user and self.instance.pk == self.request_user.pk:
            if cleaned.get("role") != User.Role.ADMIN or not cleaned.get("is_active"):
                raise forms.ValidationError("You cannot remove your own administrator access.")
        return cleaned

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone", "role", "district", "is_active")


class NotificationForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = Notification
        fields = ("title", "message", "target", "district", "citizen", "is_active")
        widgets = {"message": forms.Textarea(attrs={"rows": 4})}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["citizen"].queryset = User.objects.filter(role=User.Role.CITIZEN)

    def clean(self):
        cleaned = super().clean()
        target = cleaned.get("target")
        if target == Notification.Target.DISTRICT and not cleaned.get("district"):
            self.add_error("district", "Select a district for district-targeted notifications.")
        if target == Notification.Target.CITIZEN and not cleaned.get("citizen"):
            self.add_error("citizen", "Select a citizen for citizen-targeted notifications.")
        return cleaned


class FeedbackReplyForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = FeedbackEnquiry
        fields = ("status", "admin_reply")
        widgets = {"admin_reply": forms.Textarea(attrs={"rows": 4})}
