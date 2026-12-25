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