# Attendance and Timesheet Reconciliation

## Technical Assessment Documentation

**Project:** Attendance and Timesheet Reconciliation System  
**Backend:** Django REST Framework  
**Frontend:** Angular  
**Database:** PostgreSQL

---

## Table of Contents

1. Project Overview and Setup
2. API Documentation
3. Entity Relationship Diagram
4. Test Coverage and Acceptance Evidence

---


<div style='page-break-before: always;'></div>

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


<div style='page-break-before: always;'></div>

# Attendance and Timesheet Reconciliation – API Documentation

## 1. Overview

This document describes the REST API for the Attendance and Timesheet Reconciliation application.

The backend is built using Django and Django REST Framework. Authentication is handled using JSON Web Tokens (JWT).

### Base URL

```text
http://127.0.0.1:8000/api/
```

### Authentication

Protected endpoints require a valid JWT access token.

Include the following HTTP header:

```http
Authorization: Bearer <access_token>
```

### Content Type

For JSON requests:

```http
Content-Type: application/json
```

CSV export endpoints return:

```http
Content-Type: text/csv; charset=utf-8
```

---

## 2. Authentication APIs

### 2.1 Login

**Endpoint**

```http
POST /api/auth/login/
```

**Request body**

```json
{
  "username": "employee1",
  "password": "password"
}
```

**Successful response**

```json
{
  "refresh": "<refresh_token>",
  "access": "<access_token>"
}
```

Use the access token for subsequent authenticated requests.

### 2.2 Refresh Access Token

**Endpoint**

```http
POST /api/auth/refresh/
```

**Request body**

```json
{
  "refresh": "<refresh_token>"
}
```

Returns a new access token when the refresh token is valid.

### 2.3 Get Current User

**Endpoint**

```http
GET /api/auth/me/
```

**Authentication:** Required.

**Successful response**

```json
{
  "id": 1,
  "username": "employee1",
  "first_name": "Normal",
  "last_name": "Employee",
  "full_name": "Normal Employee",
  "email": "employee@example.com",
  "role": "EMPLOYEE",
  "team": "Development"
}
```

The `team` value is `null` if the user is not assigned to a team.

---

## 3. Attendance APIs

All attendance endpoints require an authenticated employee account.

### 3.1 Clock In

**Endpoint**

```http
POST /api/attendance/clock-in/
```

Starts a new attendance session using the server timestamp.

**Request body**

No request body is required.

**Successful response – 201 Created**

```json
{
  "message": "Clock-in successful.",
  "attendance": {
    "id": 1,
    "employee": 1,
    "employee_name": "Normal Employee",
    "clock_in": "2026-12-24T03:30:00Z",
    "clock_out": null,
    "status": "IN_PROGRESS",
    "working_minutes": null,
    "breaks": [],
    "created_at": "2026-12-24T03:30:00Z",
    "updated_at": "2026-12-24T03:30:00Z"
  }
}
```

**Validation**

- An employee cannot have multiple open attendance sessions.
- A new clock-in is rejected if an active attendance session already exists.
- Clock-in timestamps are generated by the server.

### 3.2 Start Break

**Endpoint**

```http
POST /api/attendance/break-start/
```

Starts a break within the employee's active attendance session.

**Request body**

No request body is required.

**Successful response – 201 Created**

```json
{
  "message": "Break started successfully.",
  "break": {
    "id": 1,
    "break_start": "2026-12-24T07:30:00Z",
    "break_end": null,
    "created_at": "2026-12-24T07:30:00Z"
  }
}
```

**Validation**

- The employee must have an active attendance session.
- Only one open break is allowed per attendance session.
- Starting another break while an existing break is open is rejected.

### 3.3 End Break

**Endpoint**

```http
POST /api/attendance/break-end/
```

Ends the employee's active break.

**Request body**

No request body is required.

**Successful response – 200 OK**

```json
{
  "message": "Break ended successfully.",
  "break": {
    "id": 1,
    "break_start": "2026-12-24T07:30:00Z",
    "break_end": "2026-12-24T08:30:00Z",
    "created_at": "2026-12-24T07:30:00Z"
  }
}
```

**Validation**

- An active attendance session must exist.
- An active break must exist.
- Ending a break without starting one is rejected.

### 3.4 Clock Out

**Endpoint**

```http
POST /api/attendance/clock-out/
```

Completes the employee's active attendance session.

**Request body**

No request body is required.

**Successful response – 200 OK**

```json
{
  "message": "Clock-out successful.",
  "attendance": {
    "id": 1,
    "employee": 1,
    "employee_name": "Normal Employee",
    "clock_in": "2026-12-24T03:30:00Z",
    "clock_out": "2026-12-24T11:30:00Z",
    "status": "COMPLETED",
    "working_minutes": 420,
    "breaks": [
      {
        "id": 1,
        "break_start": "2026-12-24T07:30:00Z",
        "break_end": "2026-12-24T08:30:00Z",
        "created_at": "2026-12-24T07:30:00Z"
      }
    ],
    "created_at": "2026-12-24T03:30:00Z",
    "updated_at": "2026-12-24T11:30:00Z"
  }
}
```

**Validation**

- An active attendance session must exist.
- Clock-out is rejected if there is no active attendance session.
- The employee must end any active break before clocking out.

---

## 4. Correction Request APIs

Employees can request corrections to their completed attendance records.

Managers can review correction requests belonging to employees in their own team.

### 4.1 Submit a Correction Request

**Endpoint**

```http
POST /api/corrections/employee/
```

**Access:** Employee only.

**Request body**

```json
{
  "attendance_session": 1,
  "proposed_clock_in": "2026-12-24T03:15:00Z",
  "proposed_clock_out": "2026-12-24T11:30:00Z",
  "reason": "My recorded clock-in time was incorrect."
}
```

**Successful response – 201 Created**

```json
{
  "message": "Correction request submitted successfully.",
  "correction": {
    "id": 1,
    "attendance_session": 1,
    "attendance_id": 1,
    "requested_by": 1,
    "employee_name": "Normal Employee",
    "original_clock_in": "2026-12-24T03:30:00Z",
    "original_clock_out": "2026-12-24T11:30:00Z",
    "proposed_clock_in": "2026-12-24T03:15:00Z",
    "proposed_clock_out": "2026-12-24T11:30:00Z",
    "reason": "My recorded clock-in time was incorrect.",
    "status": "PENDING",
    "reviewed_by": null,
    "reviewed_at": null,
    "manager_comment": "",
    "created_at": "2026-12-24T12:00:00Z",
    "updated_at": "2026-12-24T12:00:00Z"
  }
}
```

**Validation**

- Employees can only request corrections for their own attendance.
- Corrections can only be requested for completed attendance.
- Clock-out must be later than clock-in.
- A correction reason is required.
- Only one pending correction request is allowed per attendance session.

### 4.2 View Employee Correction Requests

**Endpoint**

```http
GET /api/corrections/employee/
```

**Access:** Employee only.

Returns correction requests submitted by the authenticated employee.

### 4.3 View Pending Team Corrections

**Endpoint**

```http
GET /api/corrections/manager/pending/
```

**Access:** Manager only.

Returns pending correction requests submitted by employees belonging to the manager's team.

Managers without an assigned team receive an error response.

### 4.4 Approve or Reject a Correction

**Endpoint**

```http
POST /api/corrections/manager/{correction_id}/review/
```

**Access:** Manager only.

**Approve request**

```json
{
  "action": "APPROVE",
  "comment": "Verified and approved."
}
```

**Reject request**

```json
{
  "action": "REJECT",
  "comment": "The submitted correction could not be verified."
}
```

The comment is optional and limited to 500 characters.

**Successful response – 200 OK**

The response contains:

- A success message.
- The updated correction request.
- Its review status.
- The reviewing manager.
- Review timestamp.
- Manager comment.

**Approval behaviour**

When a manager approves a correction:

1. The proposed timestamps are validated.
2. Existing breaks are checked against the proposed attendance interval.
3. Original attendance timestamps are preserved.
4. Effective attendance timestamps are updated.
5. Attendance status becomes `COMPLETED`.
6. The correction status becomes `APPROVED`.
7. An audit event records the before-and-after attendance values.

**Rejection behaviour**

When a manager rejects a correction:

1. The correction status becomes `REJECTED`.
2. Attendance timestamps remain unchanged.
3. The manager and review timestamp are recorded.
4. An audit event records the review.

**Security and validation**

- Managers cannot review their own correction requests.
- Managers cannot review correction requests belonging to another team.
- A correction request cannot be reviewed more than once.
- Invalid review actions are rejected.
- Approval is rejected if proposed timestamps conflict with existing breaks.

---

## 5. Reporting APIs

Reports provide attendance history, team attendance information, daily working-time summaries, and CSV exports.

### 5.1 Employee Attendance History

**Endpoint**

```http
GET /api/reports/employee/history/
```

**Access:** Employee only.

Returns attendance records belonging to the authenticated employee.

### 5.2 Manager Team Attendance

**Endpoint**

```http
GET /api/reports/manager/team/
```

**Access:** Manager only.

Returns attendance records belonging to employees in the manager's team.

A manager without an assigned team cannot access the team report.

### 5.3 Attendance Report Filters

The employee history and manager team report endpoints support the following query parameters.

| Parameter | Description | Example |
|---|---|---|
| `start_date` | Include records from this date | `2026-12-01` |
| `end_date` | Include records up to this date | `2026-12-25` |
| `status` | Filter by attendance status | `COMPLETED` |

**Example**

```http
GET /api/reports/manager/team/?start_date=2026-12-01&end_date=2026-12-25&status=COMPLETED
```

Date filters use the attendance clock-in date.

Invalid date formats, reversed date ranges, and unsupported status values are rejected.

### 5.4 Report Response Fields

Each attendance report record contains:

| Field | Description |
|---|---|
| `id` | Attendance session ID |
| `employee` | Employee ID |
| `employee_name` | Employee's full name |
| `original_clock_in` | Original clock-in timestamp |
| `original_clock_out` | Original clock-out timestamp |
| `effective_clock_in` | Current effective clock-in timestamp |
| `effective_clock_out` | Current effective clock-out timestamp |
| `clock_in` | Current attendance clock-in |
| `clock_out` | Current attendance clock-out |
| `status` | Attendance status |
| `working_minutes` | Working minutes for the session |
| `daily_working_minutes` | Total working minutes for that employee's local attendance date |
| `has_incomplete_session` | Indicates whether that day contains an incomplete session |
| `breaks` | Break start and end timestamps |
| `missing_clock_out` | Indicates whether clock-out is missing |
| `correction_status` | Latest correction request status, or null |

An incomplete session does not contribute zero working minutes. Its working-minute value is `null`.

### 5.5 CSV Export

**Endpoint**

```http
GET /api/reports/export/
```

**Access:** Employee and Manager.

Supports the same date and status filters as the report endpoints.

**Example**

```http
GET /api/reports/export/?start_date=2026-12-01&end_date=2026-12-25
```

**Response**

Returns a downloadable CSV file named:

```text
attendance_report.csv
```

**CSV columns**

1. Employee
2. Original Clock In
3. Original Clock Out
4. Effective Clock In
5. Effective Clock Out
6. Status
7. Working Minutes
8. Daily Working Minutes
9. Has Incomplete Session
10. Missing Clock Out
11. Break Count
12. Correction Status

The CSV export uses the same report serialization and filtering logic as the reporting APIs.

---

## 6. Attendance Status Values

| Status | Description |
|---|---|
| `IN_PROGRESS` | Attendance session is currently open. |
| `COMPLETED` | Attendance session has been clocked out. |
| `INCOMPLETE` | Represents an incomplete attendance status. |

An attendance session without a clock-out timestamp has no calculated working-minute total.

---

## 7. Correction Status Values

| Status | Description |
|---|---|
| `PENDING` | Waiting for manager review. |
| `APPROVED` | Manager approved the correction. |
| `REJECTED` | Manager rejected the correction. |

---

## 8. Permission Matrix

| Operation | Employee | Manager |
|---|---|---|
| Clock in | Own attendance | Not permitted |
| Start break | Own attendance | Not permitted |
| End break | Own attendance | Not permitted |
| Clock out | Own attendance | Not permitted |
| View own attendance history | Yes | No |
| View team attendance report | No | Own team |
| Export attendance report | Own records | Own team |
| Submit correction | Own attendance | Not permitted |
| View employee correction requests | Own requests | Not permitted |
| View pending team corrections | Not permitted | Own team |
| Approve or reject corrections | Not permitted | Own team, excluding own requests |

All protected endpoints require authentication.

---

## 9. Working-Time Calculation

Working time is calculated using:

```text
Working Minutes = Attendance Duration - Total Break Duration
```

Example:

```text
Clock In:       09:00
Clock Out:      17:00
Total Duration:  8 hours

Break Start:    12:00
Break End:      12:30
Total Break:    30 minutes

Working Time:   7 hours 30 minutes
Working Minutes: 450
```

The calculation returns complete minutes by rounding down any remaining seconds.

An attendance session without a clock-out timestamp returns `null` for working minutes.

---

## 10. Timezone Policy

The application uses the following Django configuration:

```python
TIME_ZONE = "Asia/Colombo"
USE_TZ = True
```

Policy:

- Server-generated timestamps are timezone-aware.
- Timestamps are handled consistently using UTC.
- The configured local timezone is Asia/Colombo.
- Frontend date/time displays use the local timezone.
- Overnight attendance sessions are assigned to the local calendar date of their clock-in.
- Original attendance timestamps are retained when corrections are approved.

---

## 11. Business Rules and Data Integrity

The application enforces the following rules:

1. An employee can have only one open attendance session.
2. An attendance session can have only one open break.
3. Clock-out must be later than clock-in.
4. Break-end must be later than break-start.
5. Breaks must fall within the attendance interval when working time is calculated.
6. Employees must close an active break before clocking out.
7. Employees cannot correct another employee's attendance.
8. Managers cannot review their own correction requests.
9. Managers can only review requests from their own team.
10. Approved corrections preserve original attendance timestamps.
11. Correction reviews create audit events containing before-and-after attendance data.
12. Incomplete attendance is not treated as zero working minutes.

Database constraints and transactional service operations are used to protect attendance and correction data integrity.

---

## 12. Common HTTP Status Codes

| HTTP Status | Meaning |
|---|---|
| `200 OK` | Request completed successfully. |
| `201 Created` | Resource created successfully. |
| `400 Bad Request` | Invalid input or business-rule validation failure. |
| `401 Unauthorized` | Authentication missing or invalid. |
| `403 Forbidden` | Authenticated user does not have permission. |
| `404 Not Found` | Requested resource does not exist, where applicable. |

Validation responses contain error details describing the rejected request.

---

## 13. Main API Endpoint Summary

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/login/` | Authenticate user |
| POST | `/api/auth/refresh/` | Refresh access token |
| GET | `/api/auth/me/` | Retrieve authenticated user |
| POST | `/api/attendance/clock-in/` | Start attendance |
| POST | `/api/attendance/break-start/` | Start break |
| POST | `/api/attendance/break-end/` | End break |
| POST | `/api/attendance/clock-out/` | Complete attendance |
| GET | `/api/corrections/employee/` | View own correction requests |
| POST | `/api/corrections/employee/` | Submit correction request |
| GET | `/api/corrections/manager/pending/` | View pending team corrections |
| POST | `/api/corrections/manager/{correction_id}/review/` | Approve or reject correction |
| GET | `/api/reports/employee/history/` | View employee attendance history |
| GET | `/api/reports/manager/team/` | View team attendance report |
| GET | `/api/reports/export/` | Export attendance report as CSV |

---

## 14. Notes and Limitations

- The API uses server-generated timestamps for attendance operations.
- The application does not allow employees to directly modify attendance timestamps through clock-in or clock-out requests.
- Correction requests are the supported mechanism for requesting attendance changes.
- The audit event records correction review activity and before-and-after attendance values.
- This document describes the implemented API endpoints and business rules.

<div style='page-break-before: always;'></div>

# Entity Relationship Diagram

## Attendance and Timesheet Reconciliation System

The system uses the following entities:

- **Team** - Represents an employee team.
- **User (Employee / Manager)** - Custom Django user with a role and optional team assignment.
- **AttendanceSession** - Stores an employee's clock-in and clock-out timestamps, original timestamps, and attendance status.
- **Break** - Stores break periods belonging to an attendance session.
- **CorrectionRequest** - Stores employee requests to correct attendance timestamps and manager review details.
- **AuditEvent** - Records manager approval or rejection actions, including before-and-after data.

## Entity Relationship Diagram

```mermaid
erDiagram
    TEAM o|--o{ USER : assigned_to
    USER ||--o{ ATTENDANCE_SESSION : records
    ATTENDANCE_SESSION ||--o{ BREAK : contains
    ATTENDANCE_SESSION ||--o{ CORRECTION_REQUEST : has
    USER ||--o{ CORRECTION_REQUEST : submits
    USER o|--o{ CORRECTION_REQUEST : reviews
    CORRECTION_REQUEST ||--o{ AUDIT_EVENT : generates
    USER ||--o{ AUDIT_EVENT : performs

    TEAM {
        bigint id PK
        varchar name
    }

    USER {
        bigint id PK
        varchar username
        varchar role
        bigint team_id FK
    }

    ATTENDANCE_SESSION {
        bigint id PK
        bigint employee_id FK
        datetime clock_in
        datetime clock_out
        datetime original_clock_in
        datetime original_clock_out
        varchar status
        datetime created_at
        datetime updated_at
    }

    BREAK {
        bigint id PK
        bigint attendance_session_id FK
        datetime break_start
        datetime break_end
        datetime created_at
    }

    CORRECTION_REQUEST {
        bigint id PK
        bigint attendance_session_id FK
        bigint requested_by_id FK
        bigint reviewed_by_id FK
        datetime proposed_clock_in
        datetime proposed_clock_out
        text reason
        varchar status
        datetime reviewed_at
        text manager_comment
        datetime created_at
        datetime updated_at
    }

    AUDIT_EVENT {
        bigint id PK
        bigint correction_request_id FK
        bigint performed_by_id FK
        varchar action
        json before_data
        json after_data
        text description
        datetime created_at
    }
```

## Relationship Notes

1. A team can contain multiple users. A user may optionally belong to a team.
2. A user can have multiple attendance sessions.
3. An attendance session can contain multiple break records.
4. An attendance session can have multiple correction requests over time, but only one pending request at a time.
5. A user submits correction requests for their own attendance.
6. A correction request may have a reviewer after it has been reviewed. The reviewer is optional until a review takes place.
7. A correction request can have multiple audit events. Approval and rejection actions generate audit records containing before-and-after information.
8. Original attendance timestamps are retained when an approved correction changes the effective timestamps.
9. An attendance session cannot be deleted while it is referenced by a correction request because the correction relationship uses protected deletion.
10. An audit event cannot be deleted while its referenced correction request exists because the audit relationship also uses protected deletion.

## Important Constraints

- An employee can have only one open attendance session at a time.
- An attendance session can have only one open break at a time.
- Clock-out must be later than clock-in.
- Break end must be later than break start.
- A correction request must have a proposed clock-out later than its proposed clock-in.
- Only one pending correction request is allowed per attendance session.
- A manager cannot approve or reject their own attendance correction.
- Managers can review correction requests only within their assigned team.
- Employees can submit correction requests only for their own attendance sessions.

## Attendance Status Policy

The attendance model defines the following statuses:

- `IN_PROGRESS` - The attendance session is open and has not been clocked out.
- `COMPLETED` - The attendance session has been clocked out.
- `INCOMPLETE` - A status choice defined by the model for incomplete attendance records.

In the current workflow, a session without a clock-out remains open with `IN_PROGRESS` status and a `NULL` clock-out timestamp. Reports identify these sessions as incomplete using the `missing_clock_out` and `has_incomplete_session` fields. The workflow does not automatically assign the `INCOMPLETE` status.

## Timestamp Policy

Django uses `USE_TZ = True` to handle timezone-aware datetime values.

The configured application timezone defaults to `Asia/Colombo` through the `TIME_ZONE` setting.

Attendance and break timestamps are handled as timezone-aware values and stored in UTC. They are converted to the configured local timezone when displayed in the application and reports.

## Working Time Calculation

Working time is calculated using:

**Working Minutes = Attendance Duration - Break Duration**

- Attendance duration is calculated from clock-in to clock-out.
- Break durations are excluded from working time.
- Break periods are not counted more than once.
- Open attendance sessions without a clock-out are identified as incomplete and are not treated as completed zero-hour records.

## Overnight Attendance Policy

An overnight attendance session is assigned to the calendar date on which the employee clocked in.

For example, an attendance session from 10:00 PM on December 23 to 6:00 AM on December 24 is reported under December 23.

The original timestamps are retained, and the session duration is calculated across the date boundary.

<div style='page-break-before: always;'></div>

# Test Coverage and Requirement Mapping

## 1. Overview

The Attendance and Timesheet Reconciliation backend is tested using Django's automated testing framework and Django REST Framework's API test client.

The current automated test suite contains **65 tests** covering authentication, attendance operations, concurrency, demo data, correction workflows, permissions, reporting, and CSV exports.

## 2. Requirement-to-Test Mapping

| Assessment Requirement | Implementation Area | Tests |
|---|---|---|
| Employee authentication using JWT | Accounts | `test_login_returns_access_and_refresh_tokens`, `test_refresh_returns_new_access_token`, `test_login_rejects_invalid_password` |
| Reject unauthenticated requests | Accounts | `test_protected_api_rejects_unauthenticated_request`, `test_current_user_returns_authenticated_user_details`, `test_current_user_rejects_unauthenticated_request` |
| Employee clock-in | Attendance | `test_employee_can_clock_in` |
| Prevent duplicate clock-in | Attendance | `test_duplicate_clock_in_is_prevented`, `test_simultaneous_clock_in_creates_only_one_session` |
| Employee clock-out | Attendance | `test_employee_can_clock_out` |
| Reject clock-out without clock-in | Attendance | `test_clock_out_without_clock_in_is_prevented` |
| Start and end breaks | Attendance | `test_employee_can_start_and_end_break` |
| Prevent duplicate active breaks | Attendance | `test_duplicate_break_start_is_prevented` |
| Prevent clock-out during an active break | Attendance | `test_clock_out_with_active_break_is_prevented` |
| Reject break start without clock-in | Attendance | `test_break_start_without_clock_in_is_prevented` |
| Reject break end without an active break | Attendance | `test_break_end_without_active_break_is_prevented` |
| Restrict attendance operations to employees | Attendance | `test_manager_cannot_use_employee_attendance_endpoints` |
| Support overnight attendance and calculate working minutes | Attendance | `test_overnight_attendance_is_supported` |
| Reject overlapping breaks | Attendance | `test_overlapping_breaks_are_rejected` |
| Reject breaks outside attendance intervals | Attendance | `test_break_outside_attendance_is_rejected` |
| Allow adjacent non-overlapping breaks | Attendance | `test_adjacent_breaks_are_allowed` |
| Create demo data | Attendance (Demo Data) | `test_seed_command_creates_demo_data` |
| Ensure demo seeding is repeatable | Attendance (Demo Data) | `test_seed_command_is_idempotent` |
| Preserve incomplete attendance without clock-out | Attendance (Demo Data) | `test_incomplete_attendance_has_no_clock_out` |
| Submit an attendance correction | Corrections | `test_employee_can_submit_correction` |
| Prevent corrections to another employee's records | Corrections | `test_employee_cannot_submit_correction_for_another_employee` |
| Manager approves a correction through the service | Corrections | `test_manager_can_approve_correction` |
| Manager rejects a correction through the service | Corrections | `test_manager_can_reject_correction` |
| Verify correction approval through the API | Corrections | `test_manager_can_approve_correction_through_api` |
| Verify correction rejection through the API | Corrections | `test_manager_can_reject_correction_through_api` |
| Prevent duplicate pending corrections | Corrections | `test_duplicate_pending_correction_is_prevented` |
| Prevent duplicate correction approval | Corrections | `test_duplicate_approval_is_prevented` |
| Validate proposed correction timestamps | Corrections | `test_database_rejects_invalid_proposed_times` |
| Validate breaks against corrected attendance intervals | Corrections | `test_approval_rejects_break_outside_proposed_session`, `test_approval_rejects_open_break` |
| Prevent cross-team correction reviews | Corrections | `test_manager_cannot_review_another_team_correction`, `test_other_team_manager_cannot_review_correction_through_api` |
| Prevent managers reviewing their own corrections | Corrections | `test_manager_cannot_review_own_correction` |
| Restrict correction review to managers | Corrections | `test_employee_cannot_access_manager_review_endpoint` |
| Restrict employee correction history | Corrections | `test_employee_can_only_view_own_correction_history` |
| Validate manager review comments | Corrections | `test_manager_review_rejects_non_string_comment`, `test_manager_review_rejects_comment_over_500_characters` |
| Restrict employee attendance history | Reports | `test_employee_can_only_view_own_attendance` |
| Restrict manager dashboard to their team | Reports | `test_manager_can_only_view_team_attendance` |
| Prevent employees accessing manager dashboard | Reports | `test_employee_cannot_access_manager_dashboard` |
| Prevent managers accessing employee history | Reports | `test_manager_cannot_access_employee_history` |
| Filter reports by date | Reports | `test_date_filter_returns_matching_records` |
| Filter reports by attendance status | Reports | `test_status_filter_returns_matching_records` |
| Reject invalid date filters | Reports | `test_invalid_date_filter_returns_error` |
| Reject reversed date ranges | Reports | `test_reversed_date_range_returns_error` |
| Flag missing clock-outs | Reports | `test_missing_clock_out_is_flagged` |
| Report correction status | Reports | `test_report_without_correction_has_null_correction_status`, `test_report_shows_latest_correction_status` |
| Calculate daily working minutes | Reports | `test_daily_working_minutes_are_calculated` |
| Sum multiple sessions in a day | Reports | `test_multiple_sessions_are_added_to_daily_total` |
| Flag incomplete sessions in daily summaries | Reports | `test_daily_total_flags_incomplete_session`, `test_incomplete_only_day_has_no_daily_working_minutes` |
| Export attendance data as CSV | Reports | `test_csv_export_contains_report_data` |
| Include correction status in CSV | Reports | `test_csv_export_includes_correction_status` |
| Use configured local timezone in reports | Reports | `test_report_timestamps_use_colombo_timezone` |
| Ensure CSV matches employee history | Reports | `test_csv_export_matches_employee_history` |
| Restrict manager CSV export to team records | Reports | `test_manager_csv_export_contains_only_team_records` |
| Filter manager reports by date | Reports | `test_manager_date_filter_returns_matching_team_records` |
| Filter manager reports by status | Reports | `test_manager_status_filter_returns_matching_team_records` |
| Assign overnight reports to clock-in date | Reports | `test_overnight_session_is_reported_under_clock_in_date` |

## 3. Test Distribution

| Test Module | Number of Tests |
|---|---:|
| Accounts | 6 |
| Attendance (including demo data) | 18 |
| Corrections | 18 |
| Reports | 23 |
| **Total** | **65** |

## 4. Running the Tests

Run the complete backend test suite:

```powershell
python manage.py test
```

Run individual modules:

```powershell
python manage.py test accounts
python manage.py test attendance
python manage.py test corrections
python manage.py test reports
```

## 5. Additional Verification

### Concurrency

The attendance tests include a concurrent clock-in test using separate database connections and simultaneous requests.

The test verifies that simultaneous clock-in requests do not create multiple open attendance sessions for the same employee.

### Demo Data

Demo data seeding tests verify that the command creates the required demonstration users and attendance records and can be rerun without intentionally creating duplicates.

### Corrections and Audit

Correction tests verify:

- Employee correction submission.
- Employee ownership restrictions.
- Manager approval and rejection.
- API-level approval and rejection.
- Preservation of original attendance timestamps.
- Audit event creation.
- Duplicate-review prevention.
- Team restrictions and self-review prevention.
- Validation of correction timestamps and existing breaks.
- Manager review comment validation.

### Reporting and CSV

Reporting tests verify:

- Employee and manager access restrictions.
- Date-range and status filters.
- Daily working-minute calculations.
- Incomplete attendance identification.
- Overnight reporting by clock-in date.
- Configured local timezone handling.
- CSV export consistency with report data.
- Manager CSV export team restrictions.

## 6. Latest Test Result

The complete backend test suite was successfully executed on 25 December 2026.

```text
Found 65 test(s).
Creating test database for alias 'default'...
System check identified no issues (0 silenced).
Ran 65 tests in 78.824s

OK
Destroying test database for alias 'default'...
```

**Result: All 65 automated tests passed in the recorded test run.**

## 7. Acceptance Test Evidence

The following evidence is based on the automated test implementations and the successful full backend test run recorded on 25 December 2026.

| Test ID | Preconditions | Action / Input | Expected Result | Actual Result | Result |
|---|---|---|---|---|---|
| ATT-01 | Employee has no open attendance session. | Submit two simultaneous clock-in requests using separate database connections. | One request succeeds; the other is rejected. Only one attendance session and one open session exist. | Responses were HTTP 201 and HTTP 400. Database assertions confirmed exactly one attendance session and one open session. | PASS |
| ATT-02 | Employee already has an open attendance session. | Submit another clock-in request. | Duplicate clock-in is rejected. | HTTP 400 response verified by `test_duplicate_clock_in_is_prevented`. | PASS |
| ATT-03 | Employee has no active attendance session. | Submit a clock-out request. | Clock-out is rejected with a client error. | HTTP 400 response verified by `test_clock_out_without_clock_in_is_prevented`. | PASS |
| ATT-04 | Employee has an active attendance session but no open break. | Submit a break-end request. | Break-end is rejected. | HTTP 400 response verified by `test_break_end_without_active_break_is_prevented`. | PASS |
| COR-01 | A correction request is pending and a manager is authorized to review it. | Approve the correction twice. | First approval succeeds; duplicate approval is rejected. | Second review raises `ValidationError`, verified by `test_duplicate_approval_is_prevented`. | PASS |
| COR-02 | A valid pending correction exists. | Manager approves the correction through the API. | Effective timestamps are updated, original timestamps remain unchanged, and an approval audit event is created. | API response, updated attendance values, preserved original timestamp, and audit event are verified by `test_manager_can_approve_correction_through_api`. | PASS |
| REP-01 | Employee has attendance history with completed records. | Request employee history and CSV export using the same status filter. | CSV record count and relevant attendance fields match the API history. | Record count, effective timestamps, working minutes, daily totals, incomplete flag, status, and correction status are compared by `test_csv_export_matches_employee_history`. | PASS |
| REP-02 | Employee has an incomplete attendance session without a clock-out. | Request employee attendance history. | Working minutes and daily working minutes remain null; the incomplete and missing-clock-out flags are true. | All four values are verified by `test_incomplete_only_day_has_no_daily_working_minutes`. | PASS |

### Test Execution

Run the complete automated backend test suite:

```powershell
python manage.py test
```

### Manual Verification

The frontend workflows were also manually checked during development, including employee attendance, break handling, correction submission, manager approval/rejection, report filters, incomplete-session display, and CSV export.

These manual checks are separate from the automated test results above.

### Failed or Unfinished Tests

No failures were reported in the recorded full backend test run. The automated suite completed with all 65 tests passing.





