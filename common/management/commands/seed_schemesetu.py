"""Load master data and clearly-labelled demo data for development/testing.

Usage: python manage.py seed_schemesetu
Safe to re-run: existing records are reused, not duplicated.
"""
from datetime import date

from django.core.management.base import BaseCommand
from django.utils import timezone

from accounts.models import CitizenProfile, User
from citizen.models import ApplicationProgress, FeedbackEnquiry, SavedScheme
from common.models import (
    ActivityLog, Department, District, Notification, SchemeCategory, log_activity,
)
from schemes.forms import apply_proposed_data
from schemes.models import Scheme, SchemeSubmission

DISTRICTS = [
    "Thiruvananthapuram", "Kollam", "Pathanamthitta", "Alappuzha", "Kottayam",
    "Idukki", "Ernakulam", "Thrissur", "Palakkad", "Malappuram",
    "Kozhikode", "Wayanad", "Kannur", "Kasaragod",
]

CATEGORIES = [
    ("Education", "Scholarships and education support"),
    ("Healthcare", "Medical and health assistance"),
    ("Housing", "Housing and shelter support"),
    ("Agriculture", "Farmer and crop support"),
    ("Employment", "Employment and self-employment support"),
    ("Social Security", "Pensions and social assistance"),
    ("Women & Child", "Women and child welfare"),
    ("SC / ST & Minority Welfare", "Community-specific welfare schemes"),
]

DEPARTMENTS = [
    "Social Justice Department",
    "Department of Higher Education",
    "Health & Family Welfare Department",
    "Housing & Urban Development Department",
    "Agriculture Department",
    "Labour & Skills Department",
    "Women & Child Development Department",
    "Local Self Government Department",
]


class Command(BaseCommand):
    help = "Seed districts, categories, departments, demo accounts and sample schemes"

    def handle(self, *args, **options):
        districts = {name: District.objects.get_or_create(name=name)[0] for name in DISTRICTS}
        categories = {name: SchemeCategory.objects.get_or_create(name=name, defaults={"description": desc})[0]
                      for name, desc in CATEGORIES}
        departments = {name: Department.objects.get_or_create(name=name)[0] for name in DEPARTMENTS}

        admin, _ = User.objects.get_or_create(
            username="admin",
            defaults={
                "first_name": "System", "last_name": "Administrator",
                "email": "admin@schemesetu.local", "role": User.Role.ADMIN,
                "is_staff": True, "is_superuser": True, "district": districts["Ernakulam"],
            },
        )
        admin.set_password("Schemesetu@123")
        admin.save()

        officer, _ = User.objects.get_or_create(
            username="officer",
            defaults={
                "first_name": "Demo", "last_name": "Officer",
                "email": "officer@schemesetu.local", "role": User.Role.OFFICER,
                "district": districts["Ernakulam"],
            },
        )
        officer.set_password("Schemesetu@123")
        officer.save()

        citizen, _ = User.objects.get_or_create(
            username="citizen",
            defaults={
                "first_name": "Demo", "last_name": "Citizen",
                "email": "citizen@schemesetu.local", "role": User.Role.CITIZEN,
                "phone": "9876543210", "district": districts["Ernakulam"],
            },
        )
        citizen.set_password("Schemesetu@123")
        citizen.save()
        CitizenProfile.objects.update_or_create(
            user=citizen,
            defaults={
                "date_of_birth": date(1985, 6, 15),
                "gender": CitizenProfile.Gender.FEMALE,
                "annual_income": 140000,
                "category": CitizenProfile.Category.OBC,
                "occupation": "Self-employed",
                "district": districts["Ernakulam"],
                "address": "Sample address, Ernakulam, Kerala",
            },
        )

        samples = [
            {
                "title": "Kerala State Pension Scheme (Sample)",
                "department": "Social Justice Department", "category": "Social Security",
                "districts": [],
                "short_description": "Sample demo entry illustrating an old-age pension scheme.",
                "benefits": "Monthly pension assistance for eligible senior citizens (sample text).",
                "eligibility_summary": "Applicants must meet the age and income conditions listed below.",
                "application_procedure": "Apply through the official state service portal using the link on this page.",
                "official_link": "https://sevasindhu.kerala.gov.in/",
                "criteria": [
                    {"field": "age", "operator": "gte", "value": "60", "description": ""},
                    {"field": "annual_income", "operator": "lte", "value": "100000", "description": ""},
                ],
                "documents": [
                    {"name": "Aadhaar Card", "description": "Identity proof", "is_mandatory": True},
                    {"name": "Income Certificate", "description": "Issued by Revenue Department", "is_mandatory": True},
                    {"name": "Bank Passbook", "description": "Account details for pension credit", "is_mandatory": True},
                ],
            },
            {
                "title": "Merit Scholarship for Higher Studies (Sample)",
                "department": "Department of Higher Education", "category": "Education",
                "districts": [],
                "short_description": "Sample demo entry illustrating an education scholarship.",
                "benefits": "Financial assistance for tuition and study expenses (sample text).",
                "eligibility_summary": "Based on age, annual family income and academic record.",
                "application_procedure": "Register on the official scholarship portal and submit the required documents.",
                "official_link": "https://scholarships.gov.in/",
                "criteria": [
                    {"field": "age", "operator": "lte", "value": "25", "description": ""},
                    {"field": "annual_income", "operator": "lte", "value": "250000", "description": ""},
                ],
                "documents": [
                    {"name": "Aadhaar Card", "description": "", "is_mandatory": True},
                    {"name": "Income Certificate", "description": "", "is_mandatory": True},
                    {"name": "Marksheet", "description": "Latest qualifying examination", "is_mandatory": True},
                ],
            },
            {
                "title": "Women Entrepreneur Support Scheme (Sample)",
                "department": "Women & Child Development Department", "category": "Women & Child",
                "districts": [],
                "short_description": "Sample demo entry illustrating a women-focused support scheme.",
                "benefits": "Startup guidance and financial assistance for women entrepreneurs (sample text).",
                "eligibility_summary": "For women in the working-age group.",
                "application_procedure": "Submit the application on the official state portal.",
                "official_link": "https://sevasindhu.kerala.gov.in/",
                "criteria": [
                    {"field": "gender", "operator": "eq", "value": "Female", "description": ""},
                    {"field": "age", "operator": "gte", "value": "18", "description": ""},
                    {"field": "age", "operator": "lte", "value": "60", "description": ""},
                ],
                "documents": [
                    {"name": "Aadhaar Card", "description": "", "is_mandatory": True},
                    {"name": "Business Plan", "description": "Brief proposal", "is_mandatory": False},
                    {"name": "Bank Passbook", "description": "", "is_mandatory": True},
                ],
            },
            {
                "title": "Housing Assistance for Low-Income Families (Sample)",
                "department": "Housing & Urban Development Department", "category": "Housing",
                "districts": [],
                "short_description": "Sample demo entry illustrating a housing support scheme.",
                "benefits": "Assistance for construction or purchase of a home (sample text).",
                "eligibility_summary": "Household income must be within the stated limit.",
                "application_procedure": "Apply via the official housing scheme website.",
                "official_link": "https://www.kerala.gov.in/",
                "criteria": [
                    {"field": "annual_income", "operator": "lte", "value": "150000", "description": ""},
                ],
                "documents": [
                    {"name": "Ration Card", "description": "", "is_mandatory": True},
                    {"name": "Income Certificate", "description": "", "is_mandatory": True},
                    {"name": "Land Records", "description": "", "is_mandatory": False},
                ],
            },
            {
                "title": "Farmers Crop Support Scheme (Sample)",
                "department": "Agriculture Department", "category": "Agriculture",
                "districts": ["Palakkad", "Thrissur"],
                "short_description": "Sample district-specific scheme for demonstration of district filters.",
                "benefits": "Crop input and cultivation support (sample text).",
                "eligibility_summary": "Applicable in selected districts for farmers.",
                "application_procedure": "Contact the local Agriculture Office or use the official portal.",
                "official_link": "https://www.kerala.gov.in/",
                "criteria": [
                    {"field": "occupation", "operator": "eq", "value": "Farmer", "description": ""},
                ],
                "documents": [
                    {"name": "Land Records", "description": "", "is_mandatory": True},
                    {"name": "Aadhaar Card", "description": "", "is_mandatory": True},
                ],
            },
            {
                "title": "SC / ST Community Welfare Support (Sample)",
                "department": "Social Justice Department", "category": "SC / ST & Minority Welfare",
                "districts": [],
                "short_description": "Sample demo entry illustrating category-based eligibility (in operator).",
                "benefits": "Community welfare and development assistance (sample text).",
                "eligibility_summary": "For citizens belonging to SC or ST categories.",
                "application_procedure": "Apply on the official state welfare portal.",
                "official_link": "https://sevasindhu.kerala.gov.in/",
                "criteria": [
                    {"field": "category", "operator": "in", "value": "SC,ST", "description": ""},
                ],
                "documents": [
                    {"name": "Caste Certificate", "description": "", "is_mandatory": True},
                    {"name": "Aadhaar Card", "description": "", "is_mandatory": True},
                    {"name": "Income Certificate", "description": "", "is_mandatory": False},
                ],
            },
        ]

        for item in samples:
            title = item["title"]
            scheme = Scheme.objects.filter(title=title).first()
            proposed = {
                "title": title,
                "department_id": departments[item["department"]].pk,
                "category_id": categories[item["category"]].pk,
                "district_ids": [districts[d].pk for d in item["districts"]],
                "short_description": item["short_description"],
                "benefits": item["benefits"],
                "eligibility_summary": item["eligibility_summary"],
                "application_procedure": item["application_procedure"],
                "official_link": item["official_link"],
                "criteria": item["criteria"],
                "documents": item["documents"],
            }
            if scheme is None:
                scheme = Scheme(submitted_by=officer)
            apply_proposed_data(scheme, proposed, admin, "Seed demo data")

        pending_title = "Digital Literacy Training Support (Sample Submission)"
        if not SchemeSubmission.objects.filter(proposed_data__title=pending_title).exists():
            SchemeSubmission.objects.create(
                scheme=None,
                change_type=SchemeSubmission.ChangeType.NEW,
                proposed_data={
                    "title": pending_title,
                    "department_id": departments["Labour & Skills Department"].pk,
                    "category_id": categories["Employment"].pk,
                    "district_ids": [],
                    "short_description": "Sample pending submission awaiting administrator approval.",
                    "benefits": "Training and certification support (sample text).",
                    "eligibility_summary": "For citizens interested in digital skills training.",
                    "application_procedure": "Apply via the official portal after approval.",
                    "official_link": "https://www.kerala.gov.in/",
                    "criteria": [{"field": "age", "operator": "gte", "value": "18", "description": ""}],
                    "documents": [{"name": "Aadhaar Card", "description": "", "is_mandatory": True}],
                },
                status=SchemeSubmission.Status.PENDING,
                submitted_by=officer,
            )

        Notification.objects.get_or_create(
            title="Welcome to SchemeSetu (Demo Notice)",
            defaults={
                "message": "Sample schemes have been loaded for demonstration. Check your eligibility after completing your profile.",
                "target": Notification.Target.ALL,
                "created_by": admin,
            },
        )
        SavedScheme.objects.get_or_create(citizen=citizen, scheme=Scheme.objects.get(
            title="Women Entrepreneur Support Scheme (Sample)"
        ))
        ApplicationProgress.objects.get_or_create(
            citizen=citizen,
            scheme=Scheme.objects.get(title="Housing Assistance for Low-Income Families (Sample)"),
            defaults={
                "reference_no": "DEMO-REF-1001",
                "status": ApplicationProgress.Status.SUBMITTED,
                "notes": "Sample citizen-entered progress entry.",
            },
        )
        FeedbackEnquiry.objects.get_or_create(
            citizen=citizen,
            subject="Sample enquiry about document requirements",
            defaults={
                "type": FeedbackEnquiry.Type.ENQUIRY,
                "message": "This is a sample enquiry for demonstration.",
            },
        )
        if not ActivityLog.objects.exists():
            log_activity(admin, "Loaded demo seed data", "14 districts, 8 categories, 6 sample schemes")

        self.stdout.write(self.style.SUCCESS(
            "Seed complete. Demo logins (password: Schemesetu@123): admin / officer / citizen"
        ))
