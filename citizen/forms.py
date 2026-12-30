"""Forms for saved schemes, citizen-entered application progress and feedback."""
from django import forms

from citizen.models import ApplicationProgress, FeedbackEnquiry
from schemes.models import Scheme


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = (css + " form-control").strip()


class ApplicationProgressForm(StyledFormMixin, forms.ModelForm):
    scheme = forms.ModelChoiceField(queryset=Scheme.objects.published(), empty_label="Select a scheme")

    class Meta:
        model = ApplicationProgress
        fields = ("scheme", "reference_no", "status", "notes")
        widgets = {"notes": forms.Textarea(attrs={"rows": 3})}

    def __init__(self, *args, citizen=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.citizen = citizen
        if citizen:
            self.fields["scheme"].queryset = Scheme.objects.published()

    def clean_scheme(self):
        scheme = self.cleaned_data["scheme"]
        if self.citizen:
            duplicate = ApplicationProgress.objects.filter(citizen=self.citizen, scheme=scheme)
            if self.instance.pk:
                duplicate = duplicate.exclude(pk=self.instance.pk)
            if duplicate.exists():
                raise forms.ValidationError(
                    "You already have a progress record for this scheme. Edit it from your list instead."
                )
        return scheme


class FeedbackForm(StyledFormMixin, forms.ModelForm):
    class Meta:
        model = FeedbackEnquiry
        fields = ("type", "subject", "message")
        widgets = {"message": forms.Textarea(attrs={"rows": 4})}
