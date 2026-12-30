"""Tests for role-based restrictions and administrator management functions."""
from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from adminpanel.forms import AdminUserForm
from common.models import Department, Notification, SchemeCategory
from schemes.models import Scheme


class AdminAndRoleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin = User.objects.create_user(
            username="admin", password="Pass@12345", role=User.Role.ADMIN, is_staff=True, is_superuser=True
        )
        cls.officer = User.objects.create_user(username="officer", password="Pass@12345", role=User.Role.OFFICER)
        cls.citizen = User.objects.create_user(username="citizen", password="Pass@12345", role=User.Role.CITIZEN)
        cls.dept = Department.objects.create(name="Health Department")
        cls.cat = SchemeCategory.objects.create(name="Healthcare")
        cls.scheme = Scheme.objects.create(
            title="Health Support", slug="health-support", department=cls.dept, category=cls.cat,
            benefits="Medical aid", status=Scheme.Status.PUBLISHED,
        )

    def test_role_access_restrictions(self):
        self.client.force_login(self.citizen)
        for name in ("officer:dashboard", "officer:submission_create", "adminpanel:dashboard", "adminpanel:users"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)
        self.client.force_login(self.officer)
        for name in ("adminpanel:dashboard", "adminpanel:users", "adminpanel:schemes"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 403, name)
        self.assertEqual(self.client.get(reverse("officer:dashboard")).status_code, 200)
        self.client.force_login(self.admin)
        self.assertEqual(self.client.get(reverse("adminpanel:dashboard")).status_code, 200)
        self.assertEqual(self.client.get(reverse("officer:dashboard")).status_code, 200)

    def test_admin_manages_departments_categories_notifications_users(self):
        self.client.force_login(self.admin)
        self.assertEqual(self.client.post(reverse("adminpanel:department_create"), {
            "name": "Agriculture Department", "description": "", "is_active": "on",
        }).status_code, 302)
        self.assertTrue(Department.objects.filter(name="Agriculture Department").exists())
        self.assertEqual(self.client.post(reverse("adminpanel:category_create"), {
            "name": "Housing", "description": "",
        }).status_code, 302)
        self.assertTrue(SchemeCategory.objects.filter(name="Housing").exists())
        self.assertEqual(self.client.post(reverse("adminpanel:notification_create"), {
            "title": "New Scheme Published", "message": "Check the catalogue",
            "target": Notification.Target.ALL, "is_active": "on",
        }).status_code, 302)
        self.assertTrue(Notification.objects.filter(title="New Scheme Published").exists())

        resp = self.client.post(reverse("adminpanel:user_edit", args=[self.citizen.pk]), {
            "first_name": "Updated", "last_name": "Citizen", "email": "c@example.com",
            "phone": "", "role": User.Role.OFFICER, "district": "", "is_active": "on",
        })
        self.assertEqual(resp.status_code, 302)
        self.citizen.refresh_from_db()
        self.assertEqual(self.citizen.role, User.Role.OFFICER)

        form = AdminUserForm(data={
            "first_name": "System", "last_name": "Admin", "email": "", "phone": "",
            "role": User.Role.CITIZEN, "district": "", "is_active": "on",
        }, instance=self.admin, request_user=self.admin)
        self.assertFalse(form.is_valid())
        self.assertIn("__all__", form.errors)

    def test_admin_direct_scheme_edit_updates_criteria_and_documents(self):
        self.client.force_login(self.admin)
        resp = self.client.post(reverse("adminpanel:scheme_edit", args=[self.scheme.pk]), {
            "title": "Health Support Updated",
            "department": str(self.dept.pk),
            "category": str(self.cat.pk),
            "districts": [],
            "short_description": "Updated",
            "benefits": "Medical aid updated",
            "eligibility_summary": "",
            "application_procedure": "",
            "official_link": "https://example.gov.in/",
            "criterion_field": ["age"],
            "criterion_operator": ["gte"],
            "criterion_value": ["18"],
            "criterion_description": [""],
            "document_name": ["Aadhaar Card"],
            "document_description": [""],
            "document_mandatory_0": "on",
        })
        self.assertEqual(resp.status_code, 302)
        self.scheme.refresh_from_db()
        self.assertEqual(self.scheme.title, "Health Support Updated")
        self.assertEqual(self.scheme.criteria.count(), 1)
        self.assertEqual(self.scheme.documents.count(), 1)

        self.client.post(reverse("adminpanel:scheme_toggle", args=[self.scheme.pk]))
        self.scheme.refresh_from_db()
        self.assertEqual(self.scheme.status, Scheme.Status.UNPUBLISHED)
