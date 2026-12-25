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




