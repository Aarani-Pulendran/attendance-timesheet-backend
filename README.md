# Attendance and Timesheet Reconciliation System - Backend

A Django REST Framework backend for managing employee attendance, breaks, timesheet reports, and attendance correction requests with manager approval and audit tracking.

## 1. Technology Stack

| Technology | Version / Purpose |
|---|---|
| Python | 3.12.7 |
| Django | 6.1.4 |
| Django REST Framework | 3.18.3 |
| PostgreSQL | 18.4 |
| Django REST Framework SimpleJWT | 5.5.1 |
| django-cors-headers | 4.9.0 |
| python-dotenv | 1.2.4 |

## 2. Core Features

### Authentication and Roles
- JWT-based authentication.
- Employee and Manager roles.
- Role-based API access control.
- Team-based manager access restrictions.

### Attendance Management
- Employee clock-in and clock-out.
- Break start and break end.
- Server-generated timestamps.
- Prevention of duplicate active attendance sessions.
- Prevention of multiple open breaks.
- Validation before clock-out.
- Support for overnight attendance sessions.
- Incomplete attendance identification when employees forget to clock out.

### Attendance Corrections
- Employees can submit correction requests for their own attendance records.
- Correction requests include the original attendance reference, proposed timestamps, and a reason.
- Managers can approve or reject correction requests.
- Employees cannot approve their own requests.
- Managers can only review requests belonging to their team.
- Original attendance timestamps are preserved after corrections.
- Approved corrections update effective attendance timestamps.
- Approval and rejection actions are recorded through audit events.
- Audit records retain before-and-after values for correction reviews.

### Reports and Export
- Employee attendance history.
- Manager team attendance reports.
- Date-range and status filtering.
- Daily working-minute summaries.
- Break information and break counts.
- Incomplete attendance identification.
- Missing clock-out identification.
- Correction status information.
- CSV export using the same report filtering and serialization logic.

## 3. Project Structure

```text
attendance-timesheet-backend/
|
|-- accounts/
|   |-- migrations/
|   |-- models.py
|   |-- permissions.py
|   |-- tests.py
|
|-- attendance/
|   |-- management/
|   |   |-- commands/
|   |       |-- seed_demo_data.py
|   |-- migrations/
|   |-- models.py
|   |-- serializers.py
|   |-- services.py
|   |-- tests.py
|   |-- test_seed_demo_data.py
|   |-- urls.py
|   |-- views.py
|
|-- corrections/
|   |-- migrations/
|   |-- models.py
|   |-- serializers.py
|   |-- services.py
|   |-- tests.py
|   |-- urls.py
|   |-- views.py
|
|-- reports/
|   |-- serializers.py
|   |-- services.py
|   |-- tests.py
|   |-- urls.py
|   |-- views.py
|
|-- config/
|   |-- settings.py
|   |-- urls.py
|
|-- .env.example
|-- .gitignore
|-- API_DOCUMENTATION.md
|-- ERD.md
|-- TEST_COVERAGE.md
|-- manage.py
|-- requirements.txt
|-- README.md
```

## 4. Prerequisites

Install the following before running the backend:

- Python 3.12.7
- PostgreSQL 18.4
- Git

Make sure PostgreSQL is running and accessible from your development environment.

## 5. Installation and Setup

### Step 1: Clone the repository

```bash
git clone <BACKEND_REPOSITORY_URL>
cd attendance-timesheet-backend
```

### Step 2: Create a virtual environment

```bash
python -m venv venv
```

Activate it on Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```bash
python -m pip install -r requirements.txt
```

### Step 4: Configure environment variables

Create a `.env` file in the project root using `.env.example` as a template.

Configure the following values:

```dotenv
DJANGO_SECRET_KEY=your-secure-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
TIME_ZONE=Asia/Colombo

CORS_ALLOWED_ORIGINS=http://localhost:4200

DB_NAME=attendance_db
DB_USER=attendance_user
DB_PASSWORD=your_database_password
DB_HOST=localhost
DB_PORT=5432
```

Use your own PostgreSQL credentials.

Do not commit `.env` or production secrets to GitHub.

### Step 5: Create the PostgreSQL database

Make sure PostgreSQL is installed and its database server is running.

Open the PostgreSQL SQL Shell (`psql`) or another PostgreSQL client and execute:

```sql
CREATE USER attendance_user WITH PASSWORD 'your_database_password';

CREATE DATABASE attendance_db OWNER attendance_user;

GRANT ALL PRIVILEGES ON DATABASE attendance_db TO attendance_user;
```

Replace `your_database_password` with the password configured in your `.env` file.

Update the following environment variables to match your PostgreSQL configuration:

```dotenv
DB_NAME=attendance_db
DB_USER=attendance_user
DB_PASSWORD=your_database_password
DB_HOST=localhost
DB_PORT=5432
```

If the database or user already exists, reuse the existing configuration instead of creating duplicates.

Ensure the PostgreSQL server is running before applying migrations.

### Step 6: Apply migrations

```bash
python manage.py migrate
```

### Step 7: Create demo data

```bash
python manage.py seed_demo_data
```

This command creates or verifies the demo team, demo users, and sample attendance records.

### Step 8: Start the development server

```bash
python manage.py runserver
```

Backend base URL:

```text
http://127.0.0.1:8000/
```

## 6. Demo Accounts

The seed command creates the following demo accounts when they do not already exist.

### Manager

| Username | Password | Role |
|---|---|---|
| demo_manager | DemoManager@123 | Manager |

### Employees

| Username | Password | Role |
|---|---|---|
| demo_normal | DemoEmployee@123 | Employee |
| demo_overnight | DemoEmployee@123 | Employee |
| demo_incomplete | DemoEmployee@123 | Employee |

All demo users belong to the `Demo Development` team.

**Important:** These are demonstration credentials for local development only. Change or disable them before any public deployment.

The seed command sets passwords only when creating new users. It does not reset existing passwords.

## 7. Sample Attendance Scenarios

The seed command provides three demonstration scenarios:

| Employee | Scenario | Attendance |
|---|---|---|
| demo_normal | Normal attendance | 09:00-17:00 with a one-hour break |
| demo_overnight | Overnight attendance | 22:00-06:00 with a 30-minute break |
| demo_incomplete | Incomplete attendance | 08:00 with no clock-out |

The seed command is designed to be safely rerun without intentionally creating duplicate demo records.

## 8. API Overview

All API endpoints are available under:

```text
http://127.0.0.1:8000/api/
```

### Authentication

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/auth/login/` | Obtain JWT access and refresh tokens |
| POST | `/api/auth/refresh/` | Refresh an access token |
| GET | `/api/auth/me/` | Retrieve the authenticated user profile and role |

Protected endpoints require:

```http
Authorization: Bearer <access_token>
```

### Attendance

| Method | Endpoint | Description |
|---|---|---|
| POST | `/api/attendance/clock-in/` | Record employee clock-in |
| POST | `/api/attendance/clock-out/` | Record employee clock-out |
| POST | `/api/attendance/break-start/` | Start a break |
| POST | `/api/attendance/break-end/` | End an active break |

Attendance timestamps are generated by the backend. Employees cannot supply arbitrary clock-in or clock-out timestamps through these operations.

### Corrections

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/corrections/employee/` | View employee correction requests |
| POST | `/api/corrections/employee/` | Submit a correction request |
| GET | `/api/corrections/manager/pending/` | View pending team correction requests |
| POST | `/api/corrections/manager/<correction_id>/review/` | Approve or reject a correction |

### Reports

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/reports/employee/history/` | Retrieve the authenticated employee's attendance history |
| GET | `/api/reports/manager/team/` | Retrieve attendance reports for the manager's team |
| GET | `/api/reports/export/` | Export filtered attendance reports as CSV |

Report endpoints support the applicable date-range and status filters.

The employee report endpoint restricts records to the authenticated employee. The manager report endpoint restricts records to the manager's assigned team.

Refer to `API_DOCUMENTATION.md` for request parameters, response formats, authentication requirements, permissions, and examples.

## 9. Attendance Calculation and Timezone Policy

### Timestamp Handling
- Attendance timestamps are generated by the backend server.
- Timestamps are stored using timezone-aware datetime values.
- Django timezone support is enabled.
- The configured local timezone is `Asia/Colombo`.
- API timestamps are handled as timezone-aware values.

### Working-Time Calculation

Working minutes are calculated using:

```text
Working Minutes = Attendance Duration - Total Break Duration
```

For example:

```text
Clock-in:       09:00
Clock-out:      17:00
Total duration:  8 hours
Break duration:  1 hour

Working time:    7 hours (420 minutes)
```

### Overnight Attendance Policy

Overnight sessions are associated with their clock-in date for daily reporting.

For example:

```text
Clock-in:  22:00 (December 23)
Clock-out: 06:00 (December 24)
```

The session is included in the December 23 daily report.

### Incomplete Attendance

An attendance session without a clock-out remains open with an `IN_PROGRESS` status and a `NULL` clock-out timestamp.

Reports identify these sessions using the `missing_clock_out` and `has_incomplete_session` fields.

They are:
- Flagged as missing a clock-out.
- Identified as incomplete in daily reports.
- Excluded from completed working-minute totals.
- Returned with `null` working minutes instead of a misleading zero-hour duration.

The model also defines an `INCOMPLETE` status choice, but the current attendance workflow does not automatically assign this status.

### Correction Policy

Correction approvals update effective attendance timestamps while preserving the original attendance timestamps.

Audit events record correction review actions, including before-and-after values.

## 10. Running Tests

Run the complete backend test suite:

```bash
python manage.py test
```

Run individual application tests:

```bash
python manage.py test accounts
python manage.py test attendance
python manage.py test corrections
python manage.py test reports
```

The backend test suite currently contains **65 automated tests** covering authentication, attendance operations, concurrency, correction workflows, reporting, CSV export, and demo-data seeding.

### Latest Full Test Result

**Test execution date:** 25 December 2026

```text
Found 65 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
Ran 65 tests in 78.824s

OK
Destroying test database for alias 'default'...
```

All 65 tests passed in the recorded test run.

### Additional Project Checks

Run the following commands to verify the project:

```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python -m pip check
git diff --check
```

These checks help identify Django configuration issues, missing migrations, dependency conflicts, and whitespace errors in Git changes.

Refer to `TEST_COVERAGE.md` for the requirement-to-test mapping and detailed test execution evidence.

## 11. Demo Data and Database Reset

The `seed_demo_data` command is designed to be idempotent. Running it again does not intentionally create duplicate demo users or attendance records.

To start with a fresh, empty local demonstration environment:

1. Back up any data you need to keep.
2. Create a fresh PostgreSQL database or reset the existing development database.
3. Update the `.env` database settings if necessary.
4. Apply migrations:

```bash
python manage.py migrate
```

5. Run the demo-data command:

```bash
python manage.py seed_demo_data
```

**Warning:** Resetting or dropping a database permanently removes its existing data. Do not reset a database containing important information.

## 12. Documentation

| File | Description |
|---|---|
| `README.md` | Project overview, setup, configuration, and testing |
| `API_DOCUMENTATION.md` | API endpoints, request/response examples, and permissions |
| `ERD.md` | Database entity relationship diagram and model relationships |
| `TEST_COVERAGE.md` | Requirement-to-test mapping and test execution evidence |

## 13. Security Considerations

- JWT authentication protects API endpoints.
- Role-based permissions separate employee and manager operations.
- Employees can access only their own attendance and correction records.
- Managers can access only their assigned team's records.
- Employees cannot approve their own correction requests.
- Database constraints protect against duplicate open attendance sessions and breaks.
- Original attendance timestamps are retained when corrections are approved.
- Audit events record correction review actions and relevant before-and-after values.
- Environment variables are used for sensitive configuration.
- Demo credentials are intended for local development only.

This project is intended as a local technical assessment prototype. Production deployment would require additional security hardening, production-grade configuration, monitoring, and operational controls.

## 14. AI Assistance Disclosure

AI assistance was used during development to support implementation, debugging, code review, test design, and documentation.

The final implementation, testing, and verification were performed as part of the project development process.

---

**Project:** Attendance and Timesheet Reconciliation System
**Backend:** Django REST Framework
**Database:** PostgreSQL
