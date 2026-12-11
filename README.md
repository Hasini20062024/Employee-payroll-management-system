<<<<<<< HEAD
# Employee Payroll Management System (PayrollPro)

PayrollPro is a web application for organizing employee information and payroll-related work in one place. Administrators manage company records and payroll workflows, while employees can access their own work and pay information.

## Contents

- [Overview](#overview)
- [Features](#features)
- [User roles](#user-roles)
- [Technology stack](#technology-stack)
- [Screenshots](#screenshots)
- [Project structure](#project-structure)
- [Local installation](#local-installation)
- [Environment variables](#environment-variables)
- [Database](#database)
- [Run the application](#run-the-application)
- [Deployment](#deployment)
- [Testing](#testing)
- [Security](#security)
- [Future improvements](#future-improvements)
- [License](#license)

## Overview

Payroll and employee records are often spread across separate documents and manual processes. PayrollPro brings common employee, attendance, leave, and payroll tasks into an organized web interface. This helps administrators review related information together and gives employees a place to view their own records and submit requests.

## Features

- **Accounts and employee records:** Company registration, administrator and employee accounts, employee profiles, onboarding, department/designation fields, and email-based password recovery.
- **Attendance and work requests:** Location-based check-in/check-out, shift assignments, attendance corrections, overtime, leave requests, and work-from-home requests.
- **Payroll:** Salary structures, payroll preparation and review, attendance-related pay adjustments, approved overtime, and downloadable PDF payslips.
- **Reports and organization:** Payroll and employee reports, CSV/Excel exports, holiday calendar, announcements, notifications, document/onboarding reminders, and audit history.
- **Employee tools:** Personal profile, attendance and leave history, document submission, and access to personal payslips.
- **Optional integrations:** Google sign-in and a Gemini-powered assistant are implemented, but require their corresponding environment configuration.

For more detail, see the [feature guide](docs/FEATURES.md).

## User roles

PayrollPro has two application roles:

- **Administrator:** Manages company and employee records, onboarding, attendance and leave settings, payroll, overtime and leave reviews, and reports.
- **Employee:** Views personal information, records attendance, submits leave or work-from-home requests and documents, and views personal payslips.

Employee self-registration is available. The first company administrator is created through company registration; a Django superuser is not required for that.

## Technology stack

| Area | Technologies |
| --- | --- |
| Frontend | Static HTML, CSS, and JavaScript; no frontend build step |
| Backend | Python 3.12+ and Django 6.1.x, with Django REST Framework |
| Database | PostgreSQL, accessed through `psycopg` and `dj-database-url` |
| Authentication | Django session authentication and CSRF protection; optional Google OAuth |
| Deployment | Manually configured Render Web Service with Neon PostgreSQL |
| Supporting tools | WhiteNoise, ReportLab, OpenPyXL, `requests`, and MapLibre GL JS for attendance maps |

## Screenshots

There are no suitable application screenshots in the repository yet. Reviewed, non-sensitive screenshots can be added later under `docs/screenshots/` and linked here.

## Project structure

```text
Employee_Payroll_Management_System/
├── backend/
│   ├── accounts/       # Accounts, company, attendance, leave, and employee workflows
│   ├── assistant/      # Optional AI assistant
│   ├── config/         # Django settings and URL configuration
│   ├── payroll/        # Salary, payroll, and payslip functionality
│   ├── workforce/      # Shifts and overtime
│   ├── .env.example    # Safe environment-variable template
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── css/
│   ├── js/
│   └── *.html          # Application pages
├── docs/
│   ├── DEPLOYMENT_RENDER.md
│   └── FEATURES.md
└── render.yaml         # Empty services list; does not provision Render resources
```

## Local installation

The backend uses PostgreSQL in local development. Install PostgreSQL and make sure its service is running before starting the application.

In PowerShell, clone the repository and install the Python dependencies:

```powershell
git clone https://github.com/Nimisha-Budati/Employee_Payroll_Management_System.git
cd Employee_Payroll_Management_System
py -m venv .venv
.\.venv\Scripts\Activate.ps1
py -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
notepad backend\.env
```

In `backend\.env`, keep development mode enabled and set the local PostgreSQL connection values for your machine. The example file has no production credentials; set `DB_PASSWORD` if your local PostgreSQL installation requires one.

Create the local database if it does not already exist:

```powershell
createdb -U postgres employee_payroll
```

If `createdb` is not available in your PowerShell session, create a database named `employee_payroll` using pgAdmin instead. If you change the database name or user, update the matching `DB_*` values in `backend\.env`.

## Environment variables

Django loads `backend\.env` for local development. Use [`backend/.env.example`](backend/.env.example) as the reference and keep your actual `backend\.env` file private.

### Core settings

| Variable | When it is needed | Purpose |
| --- | --- | --- |
| `DJANGO_SECRET_KEY` | Required in production | Django cryptographic signing key. Do not share or commit it. |
| `DJANGO_DEBUG` | Always set appropriately | Enables development behavior locally; must be disabled in production. |
| `DJANGO_ALLOWED_HOSTS` | Required in production | Comma-separated hostnames Django is allowed to serve. |
| `DATABASE_URL` | Production; optional locally | Database connection URL. When set, it takes precedence over the individual `DB_*` settings. |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | When `DATABASE_URL` is not used | PostgreSQL connection details, commonly used for local development. |

### Optional integrations and settings

- **Database and web security:** `DB_SSL_REQUIRE`, `DB_CONN_MAX_AGE`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `DJANGO_SECURE_SSL_REDIRECT`, `DJANGO_HSTS_SECONDS`, and `DJANGO_LOG_LEVEL`.
- **Email:** `EMAIL_BACKEND`, `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, and `EMAIL_USE_TLS`. These settings configure password-reset email delivery; keep email passwords private.
- **Google sign-in:** `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`, and `FRONTEND_URL`.
- **AI assistant:** `GEMINI_API_KEY`, `GEMINI_MODEL`, `GEMINI_TIMEOUT_SECONDS`, and `AI_MAX_REQUESTS_PER_HOUR`. Gemini-generated responses require a key; other application features do not.
- **Application defaults:** `COMPANY_NAME`, `PAYROLL_WORKING_WEEKDAYS`, and `PAYROLL_STANDARD_DAILY_HOURS`.

Only configure optional integrations that you intend to use. Never put secrets in frontend JavaScript or commit them to the repository.

## Database

PostgreSQL is used both locally and in production. The current production database is hosted on Neon. Locally, configure either `DATABASE_URL` or the individual `DB_*` values in `backend\.env`.

After creating your **local development database**, apply its schema:

```powershell
py backend\manage.py migrate
```

These instructions are for local development only. Do not point local setup or test commands at a production database.

## Run the application

From the repository root, start the Django API in one PowerShell window:

```powershell
py backend\manage.py runserver 127.0.0.1:8000
```

Start the static frontend in a second PowerShell window:

```powershell
py -m http.server 5500 --directory frontend --bind 127.0.0.1
```

Open [http://127.0.0.1:5500/index.html](http://127.0.0.1:5500/index.html). Choose **Register a company** to create a company and its first administrator, then sign in with that locally created account. Employees can create employee accounts through the sign-in page.

To access Django's separate admin site, create an optional local superuser after migrations:

```powershell
py backend\manage.py createsuperuser
```

Then visit [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/). This account is for Django admin and is not needed to create the first PayrollPro company administrator.

`collectstatic` is not needed for this local frontend setup. To run it locally for a production-like static-file check:

```powershell
py backend\manage.py collectstatic --noinput
```

## Deployment

The current deployment uses a manually created Render Free Web Service and a Neon PostgreSQL database. The frontend is served as static files through WhiteNoise. `render.yaml` contains `services: []` and does not create or manage the Render service or database.

Production settings and secrets are supplied through the Render service's environment configuration. Its build command is:

```text
pip install -r backend/requirements.txt && python backend/manage.py collectstatic --noinput
```

Its start command is:

```text
gunicorn --chdir backend config.wsgi:application --bind 0.0.0.0:$PORT
```

The build does **not** run database migrations. Migrations are handled separately using the documented manual procedure. Uploaded media is stored on the service's filesystem, which is not persistent on Render Free.

The application can run reminders when dashboards are opened or when triggered manually. The repository's `render.yaml` does not define a recurring scheduler.

See the [Render and Neon deployment guide](docs/DEPLOYMENT_RENDER.md) for the current commands and deployment procedure.

## Testing

Run the Django test suite from the repository root:

```powershell
py backend\manage.py test
```

The test runner needs a database that can create a test database. Make sure `backend\.env` points to a local development PostgreSQL database before running tests; do not use production database settings. No test result or test count is claimed here.

## Security

- Production `DEBUG` is disabled by default, and production requires an explicit secret key and allowed hosts.
- Production settings include HTTPS and secure-cookie protections.
- Keep secrets in environment variables or the private local `backend\.env`; the repository's `.gitignore` protects `.env` files.
- Never commit `.env` files, passwords, API keys, tokens, or production database URLs.
- Review the deployment guide before changing production settings or handling uploaded employee documents.

## Future improvements

These are ideas for future work, not claims about existing features:

- Add persistent object storage for uploaded documents and other media.
- Configure a durable scheduled runner for the existing reminder functionality.
- Expand automated browser and accessibility testing.

## License

No `LICENSE` file is currently included in the repository, so reuse and distribution terms have not been specified.
=======
# Employee-payroll-management-system
PayrollPro is a web application for organizing employee information and payroll-related work in one place. Administrators manage company records and payroll workflows, while employees can access their own work and pay information.
>>>>>>> 1332ae18458944e0c79be2b20f5de59e832f0be8
