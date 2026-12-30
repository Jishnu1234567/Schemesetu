"""Registration and profile forms (FR1)."""
from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from accounts.models import CitizenProfile, User
from common.models import District


class StyledFormMixin:
    """Apply Bootstrap classes consistently to all form widgets."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = (css + " form-control").strip()


class CitizenRegistrationForm(StyledFormMixin, UserCreationForm):
    first_name = forms.CharField(max_length=150, required=True)
    last_name = forms.CharField(max_length=150, required=False)
    email = forms.EmailField(required=True)
    phone = forms.CharField(max_length=15, required=False)
    district = forms.ModelChoiceField(
        queryset=District.objects.all(), required=False, empty_label="Select district"
    )

    class Meta:
        model = User
        fields = ("username", "first_name", "last_name", "email", "phone", "district", "password1", "password2")

    def save(self, commit=True):
        user = super().save(commit=False)
        user.role = User.Role.CITIZEN
        user.email = self.cleaned_data["email"]
        user.phone = self.cleaned_data.get("phone", "")
        user.district = self.cleaned_data.get("district")
        if commit:
            user.save()
            CitizenProfile.objects.create(user=user, district=user.district)
        return user


class LoginForm(StyledFormMixin, AuthenticationForm):
    pass


class UserUpdateForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "phone", "district")


class CitizenProfileForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = CitizenProfile
        fields = (
            "date_of_birth", "gender", "annual_income", "category",
            "occupation", "district", "address",
        )
        widgets = {"date_of_birth": forms.DateInput(attrs={"type": "date"})}

    def clean_annual_income(self):
        value = self.cleaned_data.get("annual_income")
        if value is not None and value < 0:
            raise forms.ValidationError("Annual income cannot be negative.")
        return value

    def clean_date_of_birth(self):
        from datetime import date

        value = self.cleaned_data.get("date_of_birth")
        if value and value > date.today():
            raise forms.ValidationError("Date of birth cannot be in the future.")
        return value
