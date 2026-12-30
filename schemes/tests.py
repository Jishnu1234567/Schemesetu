"""Tests for eligibility assessment, discovery and officer/admin submission workflow."""
from datetime import date

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from accounts.models import CitizenProfile, User
from common.models import Department, District, SchemeCategory
from schemes.eligibility import assess_scheme, evaluate_criterion
from schemes.models import EligibilityCriterion, Scheme, SchemeDocument, SchemeSubmission


class BaseData(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.district = District.objects.create(name="Ernakulam")
        cls.other_district = District.objects.create(name="Kozhikode")
        cls.dept = Department.objects.create(name="Social Justice Department")
        cls.category = SchemeCategory.objects.create(name="Social Security")
        cls.admin = User.objects.create_user(
            username="admin", password="Pass@12345", role=User.Role.ADMIN, is_staff=True, is_superuser=True
        )
        cls.officer = User.objects.create_user(
            username="officer", password="Pass@12345", role=User.Role.OFFICER
        )
        cls.citizen = User.objects.create_user(
            username="citizen", password="Pass@12345", role=User.Role.CITIZEN
        )
        cls.profile = CitizenProfile.objects.create(
            user=cls.citizen,
            date_of_birth=date(1960, 1, 1),
            gender=CitizenProfile.Gender.FEMALE,
            annual_income=80000,
            category=CitizenProfile.Category.OBC,
            occupation="Farmer",
            district=cls.district,
        )

    def make_scheme(self, title="Test Scheme", status=Scheme.Status.PUBLISHED, districts=None):
        scheme = Scheme.objects.create(
            title=title,
            slug=title.lower().replace(" ", "-"),
            department=self.dept,
            category=self.category,
            benefits="Monthly assistance",
            eligibility_summary="Age and income limits apply",
            application_procedure="Apply online",
            official_link="https://example.gov.in/apply",
            status=status,
            published_at=timezone.now() if status == Scheme.Status.PUBLISHED else None,
            submitted_by=self.officer,
        )
        if districts:
            scheme.districts.set(districts)
        return scheme


class EligibilityEngineTests(BaseData):
    def test_numeric_and_text_operators(self):
        self.assertEqual(evaluate_criterion("age", "gte", "60", 66)[0], "PASS")
        self.assertEqual(evaluate_criterion("age", "lte", "60", 66)[0], "FAIL")
        self.assertEqual(evaluate_criterion("annual_income", "lte", "100000", 80000)[0], "PASS")
        self.assertEqual(evaluate_criterion("gender", "eq", "female", "Female")[0], "PASS")
        self.assertEqual(evaluate_criterion("category", "in", "SC,ST,OBC", "OBC")[0], "PASS")
        self.assertEqual(evaluate_criterion("district", "neq", "Kozhikode", "Ernakulam")[0], "PASS")
        self.assertEqual(evaluate_criterion("age", "lte", "60", None)[0], "MISSING")

    def test_scheme_match_needs_info_and_no_match(self):
        scheme = self.make_scheme()
        EligibilityCriterion.objects.create(scheme=scheme, field="age", operator="gte", value="60")
        EligibilityCriterion.objects.create(scheme=scheme, field="annual_income", operator="lte", value="100000")
        self.assertEqual(assess_scheme(scheme, self.profile)["status"], "MATCHED")

        EligibilityCriterion.objects.create(scheme=scheme, field="category", operator="eq", value="SC")
        self.assertEqual(assess_scheme(scheme, self.profile)["status"], "NOT_MATCHED")

        empty_profile = CitizenProfile.objects.create(user=User.objects.create_user(username="c2", password="Pass@12345"))
        self.assertEqual(assess_scheme(scheme, empty_profile)["status"], "NEEDS_INFO")

    def test_scheme_without_criteria_matches(self):
        self.assertEqual(assess_scheme(self.make_scheme(), self.profile)["status"], "MATCHED")


class SchemeDiscoveryTests(BaseData):
    def test_only_published_schemes_listed_and_filters_work(self):
        pub = self.make_scheme("Senior Pension")
        pub.districts.set([self.district])
        self.make_scheme("Draft Scheme", status=Scheme.Status.PENDING)
        SchemeDocument.objects.create(scheme=pub, name="Aadhaar Card")

        resp = self.client.get(reverse("schemes:list"))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(list(resp.context["schemes"]), [pub])

        resp = self.client.get(reverse("schemes:list"), {"q": "pension"})
        self.assertEqual(list(resp.context["schemes"]), [pub])
        resp = self.client.get(reverse("schemes:list"), {"category": str(self.category.pk)})
        self.assertEqual(list(resp.context["schemes"]), [pub])
        resp = self.client.get(reverse("schemes:list"), {"department": str(self.dept.pk)})
        self.assertEqual(list(resp.context["schemes"]), [pub])
        resp = self.client.get(reverse("schemes:list"), {"district": str(self.district.pk)})
        self.assertEqual(list(resp.context["schemes"]), [pub])
        resp = self.client.get(reverse("schemes:list"), {"district": str(self.other_district.pk)})
        self.assertEqual(list(resp.context["schemes"]), [])

        detail = self.client.get(pub.get_absolute_url())
        self.assertContains(detail, "Aadhaar Card")
        self.assertContains(detail, "https://example.gov.in/apply")

    def test_eligibility_page_requires_citizen(self):
        url = reverse("schemes:eligibility")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.officer)
        self.assertEqual(self.client.get(url).status_code, 403)
        self.client.force_login(self.citizen)
        self.assertEqual(self.client.get(url).status_code, 200)


class SubmissionWorkflowTests(BaseData):
    def form_payload(self, title="New Demo Scheme", existing_scheme=""):
        return {
            "title": title,
            "department": str(self.dept.pk),
            "category": str(self.category.pk),
            "districts": [str(self.district.pk)],
            "short_description": "Short info",
            "benefits": "Benefits text",
            "eligibility_summary": "Summary",
            "application_procedure": "Procedure",
            "official_link": "https://example.gov.in/apply",
            "criterion_field": ["age"],
            "criterion_operator": ["gte"],
            "criterion_value": ["18"],
            "criterion_description": [""],
            "document_name": ["Aadhaar Card"],
            "document_description": ["Identity proof"],
            "document_mandatory_0": "on",
            "existing_scheme": existing_scheme,
        }

    def test_officer_submit_admin_reject_revise_and_approve(self):
        self.client.force_login(self.officer)
        resp = self.client.post(reverse("officer:submission_create"), self.form_payload())
        self.assertEqual(resp.status_code, 302)
        sub = SchemeSubmission.objects.get()
        self.assertEqual(sub.status, SchemeSubmission.Status.PENDING)
        self.assertFalse(Scheme.objects.filter(title="New Demo Scheme").exists())

        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("adminpanel:submission_review", args=[sub.pk]),
            {"decision": "reject", "review_remarks": "Please add more details"},
        )
        self.assertEqual(resp.status_code, 302)
        sub.refresh_from_db()
        self.assertEqual(sub.status, SchemeSubmission.Status.REJECTED)
        self.assertEqual(sub.review_remarks, "Please add more details")

        self.client.force_login(self.officer)
        payload = self.form_payload(title="New Demo Scheme Revised")
        resp = self.client.post(reverse("officer:submission_revise", args=[sub.pk]), payload)
        self.assertEqual(resp.status_code, 302)
        sub.refresh_from_db()
        self.assertEqual(sub.status, SchemeSubmission.Status.PENDING)

        self.client.force_login(self.admin)
        resp = self.client.post(
            reverse("adminpanel:submission_review", args=[sub.pk]),
            {"decision": "approve", "review_remarks": "Looks good"},
        )
        self.assertEqual(resp.status_code, 302)
        sub.refresh_from_db()
        self.assertEqual(sub.status, SchemeSubmission.Status.APPROVED)
        scheme = Scheme.objects.get(title="New Demo Scheme Revised")
        self.assertEqual(scheme.status, Scheme.Status.PUBLISHED)
        self.assertEqual(scheme.criteria.count(), 1)
        self.assertEqual(scheme.documents.count(), 1)
        self.assertEqual(self.client.get(reverse("schemes:list")).status_code, 200)
        self.assertContains(self.client.get(reverse("schemes:list")), "New Demo Scheme Revised")

    def test_update_proposal_does_not_change_published_scheme_until_approved(self):
        original = self.make_scheme("Original Title")
        payload = self.form_payload(title="Updated Title", existing_scheme=str(original.pk))
        self.client.force_login(self.officer)
        self.assertEqual(self.client.post(reverse("officer:submission_create"), payload).status_code, 302)
        original.refresh_from_db()
        self.assertEqual(original.title, "Original Title")

        sub = SchemeSubmission.objects.get()
        self.client.force_login(self.admin)
        self.client.post(reverse("adminpanel:submission_review", args=[sub.pk]), {"decision": "approve"})
        original.refresh_from_db()
        self.assertEqual(original.title, "Updated Title")
