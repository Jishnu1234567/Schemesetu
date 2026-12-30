"""Shared scheme forms and submission-processing helpers (FR8, FR10)."""
from django import forms
from django.utils.text import slugify

from common.models import Department, District, SchemeCategory
from schemes.eligibility import (
    ELIGIBILITY_FIELDS, FIELD_CHOICES, NUMERIC_OPERATORS, OPERATOR_CHOICES,
)
from schemes.models import EligibilityCriterion, Scheme, SchemeDocument


class StyledFormMixin:
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            css = field.widget.attrs.get("class", "")
            field.widget.attrs["class"] = (css + " form-control").strip()


class SchemeCoreForm(StyledFormMixin, forms.Form):
    """Core fields of a scheme, shared by officer submissions and admin edits."""

    title = forms.CharField(max_length=200)
    department = forms.ModelChoiceField(queryset=Department.objects.filter(is_active=True))
    category = forms.ModelChoiceField(queryset=SchemeCategory.objects.all())
    districts = forms.ModelMultipleChoiceField(
        queryset=District.objects.all(), required=False,
        help_text="Leave unselected to apply to all 14 Kerala districts.",
    )
    short_description = forms.CharField(max_length=300, required=False)
    benefits = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}))
    eligibility_summary = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False)
    application_procedure = forms.CharField(widget=forms.Textarea(attrs={"rows": 3}), required=False)
    official_link = forms.URLField(
        required=False,
        help_text="Official government application website (external link only).",
    )

    def clean_official_link(self):
        from urllib.parse import urlparse

        link = self.cleaned_data.get("official_link", "").strip()
        if link and urlparse(link).scheme not in ("http", "https"):
            raise forms.ValidationError("Enter a valid http:// or https:// website address.")
        return link


def core_initial_from_scheme(scheme):
    return {
        "title": scheme.title,
        "department": scheme.department_id,
        "category": scheme.category_id,
        "districts": list(scheme.districts.values_list("id", flat=True)),
        "short_description": scheme.short_description,
        "benefits": scheme.benefits,
        "eligibility_summary": scheme.eligibility_summary,
        "application_procedure": scheme.application_procedure,
        "official_link": scheme.official_link,
    }


def core_initial_from_proposed(proposed):
    return {
        "title": proposed.get("title", ""),
        "department": proposed.get("department_id"),
        "category": proposed.get("category_id"),
        "districts": proposed.get("district_ids", []),
        "short_description": proposed.get("short_description", ""),
        "benefits": proposed.get("benefits", ""),
        "eligibility_summary": proposed.get("eligibility_summary", ""),
        "application_procedure": proposed.get("application_procedure", ""),
        "official_link": proposed.get("official_link", ""),
    }


def rows_from_scheme(scheme):
    criteria = [
        {
            "field": c.field, "operator": c.operator,
            "value": c.value, "description": c.description,
        }
        for c in scheme.criteria.all()
    ]
    documents = [
        {
            "name": d.name, "description": d.description,
            "is_mandatory": d.is_mandatory,
        }
        for d in scheme.documents.all()
    ]
    return criteria, documents


def rows_from_proposed(proposed):
    return proposed.get("criteria", []), proposed.get("documents", [])


def parse_dynamic_rows(post_data):
    """Read repeating criterion/document rows submitted by the scheme editor form."""
    errors = []
    criteria = []
    fields = post_data.getlist("criterion_field")
    operators = post_data.getlist("criterion_operator")
    values = post_data.getlist("criterion_value")
    notes = post_data.getlist("criterion_description")
    for idx, field_name in enumerate(fields):
        field_name = (field_name or "").strip()
        operator = (operators[idx] if idx < len(operators) else "").strip()
        value = (values[idx] if idx < len(values) else "").strip()
        note = (notes[idx] if idx < len(notes) else "").strip()
        if not any([field_name, operator, value, note]):
            continue
        if field_name not in ELIGIBILITY_FIELDS:
            errors.append(f"Criterion row {idx + 1}: invalid field.")
            continue
        if operator not in OPERATOR_CHOICES_DICT:
            errors.append(f"Criterion row {idx + 1}: invalid operator.")
            continue
        if not value:
            errors.append(f"Criterion row {idx + 1}: value is required.")
            continue
        if operator in NUMERIC_OPERATORS:
            try:
                float(value)
            except ValueError:
                errors.append(f"Criterion row {idx + 1}: value must be a number for '{operator}'.")
                continue
        criteria.append({"field": field_name, "operator": operator, "value": value, "description": note})

    documents = []
    doc_names = post_data.getlist("document_name")
    doc_notes = post_data.getlist("document_description")
    for idx, name in enumerate(doc_names):
        name = (name or "").strip()
        note = (doc_notes[idx] if idx < len(doc_notes) else "").strip()
        mandatory = post_data.get(f"document_mandatory_{idx}") == "on"
        if not name and not note:
            continue
        if not name:
            errors.append(f"Document row {idx + 1}: document name is required.")
            continue
        documents.append({"name": name, "description": note, "is_mandatory": mandatory})

    seen_criteria = set()
    for c in criteria:
        key = (c["field"], c["operator"], c["value"])
        if key in seen_criteria:
            errors.append(f"Duplicate criterion: {c['field']} {c['operator']} {c['value']}.")
        seen_criteria.add(key)

    seen_docs = set()
    for d in documents:
        key = d["name"].casefold()
        if key in seen_docs:
            errors.append(f"Duplicate document name: {d['name']}.")
        seen_docs.add(key)

    return criteria, documents, errors


OPERATOR_CHOICES_DICT = dict(OPERATOR_CHOICES)


def build_proposed_data(form, criteria, documents):
    cleaned = form.cleaned_data
    return {
        "title": cleaned["title"].strip(),
        "department_id": cleaned["department"].pk,
        "category_id": cleaned["category"].pk,
        "district_ids": [d.pk for d in cleaned["districts"]],
        "short_description": cleaned["short_description"].strip(),
        "benefits": cleaned["benefits"].strip(),
        "eligibility_summary": cleaned["eligibility_summary"].strip(),
        "application_procedure": cleaned["application_procedure"].strip(),
        "official_link": cleaned["official_link"].strip(),
        "criteria": criteria,
        "documents": documents,
    }


def proposed_display(proposed):
    """Resolve IDs into readable names for review templates."""
    department = Department.objects.filter(pk=proposed.get("department_id")).first()
    category = SchemeCategory.objects.filter(pk=proposed.get("category_id")).first()
    districts = District.objects.filter(pk__in=proposed.get("district_ids", []))
    return {
        "department": department.name if department else "-",
        "category": category.name if category else "-",
        "districts": ", ".join(d.name for d in districts) if districts else "All Kerala",
    }


def unique_slug(title, exclude_pk=None):
    base = slugify(title)[:200] or "scheme"
    slug = base
    counter = 2
    qs = Scheme.objects.all()
    if exclude_pk:
        qs = qs.exclude(pk=exclude_pk)
    while qs.filter(slug=slug).exists():
        slug = f"{base[:190]}-{counter}"
        counter += 1
    return slug


def apply_proposed_data(scheme, proposed, reviewer, remarks=""):
    """Apply an approved proposal to a Scheme and replace its criteria/documents."""
    from django.utils import timezone

    scheme.title = proposed["title"]
    scheme.slug = unique_slug(scheme.title, exclude_pk=scheme.pk)
    scheme.department_id = proposed["department_id"]
    scheme.category_id = proposed["category_id"]
    scheme.short_description = proposed.get("short_description", "")
    scheme.benefits = proposed["benefits"]
    scheme.eligibility_summary = proposed.get("eligibility_summary", "")
    scheme.application_procedure = proposed.get("application_procedure", "")
    scheme.official_link = proposed.get("official_link", "")
    scheme.status = Scheme.Status.PUBLISHED
    scheme.reviewed_by = reviewer
    scheme.review_remarks = remarks
    scheme.published_at = timezone.now()
    scheme.save()
    scheme.districts.set(proposed.get("district_ids", []))

    scheme.criteria.all().delete()
    for item in proposed.get("criteria", []):
        EligibilityCriterion.objects.create(scheme=scheme, **item)

    scheme.documents.all().delete()
    for item in proposed.get("documents", []):
        SchemeDocument.objects.create(scheme=scheme, **item)
    return scheme
