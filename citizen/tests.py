"""Tests for saved schemes, citizen-entered application progress, feedback and notifications."""
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from citizen.models import ApplicationProgress, FeedbackEnquiry, SavedScheme
from common.models import District, Notification
from schemes.models import Department, Scheme, SchemeCategory


class CitizenModuleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.district = District.objects.create(name="Ernakulam")
        cls.other_district = District.objects.create(name="Kozhikode")
        dept = Department.objects.create(name="Test Department")
        cat = SchemeCategory.objects.create(name="Test Category")
        cls.scheme = Scheme.objects.create(
            title="Pension Scheme", slug="pension-scheme", department=dept, category=cat,
            benefits="Assistance", status=Scheme.Status.PUBLISHED,
        )
        cls.citizen = User.objects.create_user(
            username="citizen", password="Pass@12345", role=User.Role.CITIZEN, district=cls.district
        )
        cls.other_citizen = User.objects.create_user(username="other", password="Pass@12345", role=User.Role.CITIZEN)
        cls.admin = User.objects.create_user(username="admin", password="Pass@12345", role=User.Role.ADMIN)

    def test_saved_scheme_toggle_and_privacy(self):
        self.client.force_login(self.citizen)
        url = reverse("citizen:saved_toggle", args=[self.scheme.pk])
        self.assertEqual(self.client.post(url).status_code, 302)
        self.assertTrue(SavedScheme.objects.filter(citizen=self.citizen, scheme=self.scheme).exists())
        self.assertContains(self.client.get(reverse("citizen:saved")), "Pension Scheme")
        self.client.post(url)
        self.assertFalse(SavedScheme.objects.exists())

        self.client.force_login(self.other_citizen)
        self.assertEqual(SavedScheme.objects.filter(citizen=self.other_citizen).count(), 0)

    def test_application_progress_owner_only(self):
        self.client.force_login(self.citizen)
        resp = self.client.post(reverse("citizen:application_create"), {
            "scheme": self.scheme.pk,
            "reference_no": "REF-123",
            "status": ApplicationProgress.Status.SUBMITTED,
            "notes": "Applied on official site",
        })
        self.assertEqual(resp.status_code, 302)
        progress = ApplicationProgress.objects.get()
        self.assertEqual(progress.citizen, self.citizen)
        self.assertContains(self.client.get(reverse("citizen:applications")), "REF-123")

        self.client.force_login(self.other_citizen)
        self.assertEqual(self.client.get(reverse("citizen:application_edit", args=[progress.pk])).status_code, 403)
        self.assertEqual(self.client.post(reverse("citizen:application_delete", args=[progress.pk])).status_code, 403)

    def test_feedback_and_notification_targeting(self):
        self.client.force_login(self.citizen)
        resp = self.client.post(reverse("citizen:feedback_create"), {
            "type": FeedbackEnquiry.Type.ENQUIRY,
            "subject": "Documents question",
            "message": "Which income certificate is accepted?",
        })
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(FeedbackEnquiry.objects.filter(citizen=self.citizen).count(), 1)
        self.assertContains(self.client.get(reverse("citizen:feedback")), "Documents question")

        Notification.objects.create(title="All Notice", message="For everyone", target=Notification.Target.ALL)
        Notification.objects.create(
            title="District Notice", message="For Ernakulam", target=Notification.Target.DISTRICT,
            district=self.district,
        )
        Notification.objects.create(
            title="Other District Notice", message="For Kozhikode", target=Notification.Target.DISTRICT,
            district=self.other_district,
        )
        Notification.objects.create(
            title="Private Notice", message="For citizen", target=Notification.Target.CITIZEN,
            citizen=self.citizen,
        )
        resp = self.client.get(reverse("citizen:notifications"))
        self.assertContains(resp, "All Notice")
        self.assertContains(resp, "District Notice")
        self.assertContains(resp, "Private Notice")
        self.assertNotContains(resp, "Other District Notice")
