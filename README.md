# SchemeSetu

**Government Welfare Scheme Discovery, Eligibility Assessment and Application Assistance Management System** (Kerala — 14 districts)

Web application built with **Python + Django + MySQL**, with **HTML, CSS, JavaScript and Bootstrap** frontend.

## Scope (per SRS)

- **Citizen:** register/login, manage profile, discover schemes (keyword/category/department/district), check eligibility against predefined criteria, view benefits/conditions/procedure/document checklist/official application link, save schemes, record own application progress, view notifications, submit feedback/enquiries.
- **Department Officer:** add new schemes and update existing schemes (benefits, criteria, documents, procedure, official link), submit for administrator approval, view review remarks and revise/resubmit.
- **Administrator:** approve/reject submissions before publication, manage published schemes & eligibility criteria, manage users/departments/categories, post notifications, respond to feedback/enquiries, monitor activity log.

**Not included:** automatic application submission, live status retrieval from external government portals, document file uploads, email/SMS gateways, official eligibility decisions. Eligibility results are assessments only.

## Setup

1. Install dependencies:
   ```powershell
   pip install -r requirements.txt
   ```
2. Create the MySQL database (if it does not already exist):
   ```sql
   CREATE DATABASE schemesetu_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
3. Copy `.env.example` to `.env` and set your MySQL credentials (`DB_USER`, `DB_PASSWORD`, etc.).
4. Apply migrations and load demo data:
   ```powershell
   python manage.py migrate
   python manage.py seed_schemesetu
   ```
5. Run the development server:
   ```powershell
   python manage.py runserver
   ```
   Open `http://127.0.0.1:8000/`.

### Demo accounts (created by `seed_schemesetu`)

| Username | Password | Role |
|---|---|---|
| `admin` | `Schemesetu@123` | Administrator |
| `officer` | `Schemesetu@123` | Department Officer |
| `citizen` | `Schemesetu@123` | Citizen (profile pre-filled) |

Demo schemes are labelled **(Sample)** and exist only for development/testing.

## Tests

```powershell
python manage.py test --settings=schemesetu.test_settings
```
This runs the suite on an in-memory SQLite test database, so no MySQL credentials are needed for testing.
To run `python manage.py test` directly against MySQL, the configured DB user must also have permission to create `test_schemesetu_db`.

## Project layout

```
schemesetu/   Django project settings and root URLs
accounts/     Custom User with roles + CitizenProfile (FR1)
common/       Districts, Departments, Categories, Notifications, ActivityLog, role mixins
schemes/      Scheme catalogue, EligibilityCriterion, SchemeDocument, SchemeSubmission,
              eligibility engine and officer submission views (FR2-FR5, FR8)
citizen/      SavedScheme, ApplicationProgress, FeedbackEnquiry, citizen views (FR6, FR7, FR9)
adminpanel/   Approval workflow, user/department/scheme/notification/feedback management (FR9, FR10)
templates/    Bootstrap templates
static/       Custom CSS and dynamic row editor JS
```
