import csv
from datetime import datetime, timedelta
from io import StringIO

from django.test import TestCase
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, Team
from attendance.models import AttendanceSession, Break
from corrections.models import CorrectionRequest


class AttendanceReportTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.team_a = Team.objects.create(name="Development")
        self.team_b = Team.objects.create(name="QA")

        self.manager = User.objects.create_user(
            username="manager1",
            password="testpass123",
            role=User.Role.MANAGER,
            team=self.team_a,
            first_name="Test",
            last_name="Manager",
        )

        self.employee1 = User.objects.create_user(
            username="employee1",
            password="testpass123",
            role=User.Role.EMPLOYEE,
            team=self.team_a,
            first_name="John",
            last_name="Employee",
        )

        self.employee2 = User.objects.create_user(
            username="employee2",
            password="testpass123",
            role=User.Role.EMPLOYEE,
            team=self.team_a,
            first_name="Jane",
            last_name="Employee",
        )

        self.employee3 = User.objects.create_user(
            username="employee3",
            password="testpass123",
            role=User.Role.EMPLOYEE,
            team=self.team_b,
            first_name="David",
            last_name="Employee",
        )

        self.today = timezone.localtime(timezone.now()).replace(
    hour=12,
    minute=0,
    second=0,
    microsecond=0,
)

        self.attendance1 = AttendanceSession.objects.create(
            employee=self.employee1,
            clock_in=self.today - timedelta(days=1, hours=9),
            clock_out=self.today - timedelta(days=1, hours=1),
            status=AttendanceSession.Status.COMPLETED,
        )

        Break.objects.create(
            attendance_session=self.attendance1,
            break_start=self.today - timedelta(days=1, hours=5),
            break_end=self.today - timedelta(days=1, hours=4),
        )

        self.attendance2 = AttendanceSession.objects.create(
            employee=self.employee1,
            clock_in=self.today,
            clock_out=None,
            status=AttendanceSession.Status.IN_PROGRESS,
        )

        self.attendance3 = AttendanceSession.objects.create(
            employee=self.employee2,
            clock_in=self.today - timedelta(days=1, hours=9),
            clock_out=self.today - timedelta(days=1, hours=1),
            status=AttendanceSession.Status.COMPLETED,
        )

        self.attendance4 = AttendanceSession.objects.create(
            employee=self.employee3,
            clock_in=self.today - timedelta(hours=8),
            clock_out=self.today - timedelta(hours=2),
            status=AttendanceSession.Status.COMPLETED,
        )

    def create_correction(self, attendance, status):
        return CorrectionRequest.objects.create(
            attendance_session=attendance,
            requested_by=attendance.employee,
            proposed_clock_in=attendance.clock_in - timedelta(minutes=15),
            proposed_clock_out=attendance.clock_out + timedelta(minutes=15),
            reason="Correct attendance timestamps",
            status=status,
        )

    def test_employee_can_only_view_own_attendance(self):
        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/"
        )

        self.assertEqual(response.status_code, 200)

        returned_ids = {
            record["id"] for record in response.data
        }

        self.assertEqual(
            returned_ids,
            {self.attendance1.id, self.attendance2.id},
        )

    def test_manager_can_only_view_team_attendance(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.get(
            "/api/reports/manager/team/"
        )

        self.assertEqual(response.status_code, 200)

        returned_ids = {
            record["id"] for record in response.data
        }

        self.assertEqual(
            returned_ids,
            {
                self.attendance1.id,
                self.attendance2.id,
                self.attendance3.id,
            },
        )

        self.assertNotIn(self.attendance4.id, returned_ids)

    def test_employee_cannot_access_manager_dashboard(self):
        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/manager/team/"
        )

        self.assertEqual(response.status_code, 403)

    def test_manager_cannot_access_employee_history(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.get(
            "/api/reports/employee/history/"
        )

        self.assertEqual(response.status_code, 403)

    def test_date_filter_returns_matching_records(self):
        self.client.force_authenticate(user=self.employee1)

        selected_date = timezone.localdate(
            self.attendance2.clock_in
        ).isoformat()

        response = self.client.get(
            "/api/reports/employee/history/",
            {
                "start_date": selected_date,
                "end_date": selected_date,
            },
        )

        self.assertEqual(response.status_code, 200)

        returned_ids = {
            record["id"] for record in response.data
        }

        self.assertEqual(returned_ids, {self.attendance2.id})

    def test_status_filter_returns_matching_records(self):
        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/",
            {"status": "COMPLETED"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)

        self.assertEqual(
            response.data[0]["id"],
            self.attendance1.id,
        )

    def test_invalid_date_filter_returns_error(self):
        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/",
            {"start_date": "invalid-date"},
        )

        self.assertEqual(response.status_code, 400)

    def test_reversed_date_range_returns_error(self):
        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/",
            {
                "start_date": "2026-12-25",
                "end_date": "2026-12-20",
            },
        )

        self.assertEqual(response.status_code, 400)

    def test_missing_clock_out_is_flagged(self):
        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/"
        )

        self.assertEqual(response.status_code, 200)

        incomplete_record = next(
            record
            for record in response.data
            if record["id"] == self.attendance2.id
        )

        self.assertTrue(incomplete_record["missing_clock_out"])
        self.assertIsNone(incomplete_record["working_minutes"])
        self.assertTrue(incomplete_record["has_incomplete_session"])

    def test_report_without_correction_has_null_correction_status(self):
        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/"
        )

        record = next(
            item
            for item in response.data
            if item["id"] == self.attendance1.id
        )

        self.assertIsNone(record["correction_status"])

    def test_report_shows_latest_correction_status(self):
        self.create_correction(
            self.attendance1,
            CorrectionRequest.Status.REJECTED,
        )

        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/"
        )

        record = next(
            item
            for item in response.data
            if item["id"] == self.attendance1.id
        )

        self.assertEqual(
            record["correction_status"],
            CorrectionRequest.Status.REJECTED,
        )

    def test_daily_working_minutes_are_calculated(self):
        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/"
        )

        self.assertEqual(response.status_code, 200)

        record = next(
            item
            for item in response.data
            if item["id"] == self.attendance1.id
        )

        self.assertEqual(record["working_minutes"], 420)
        self.assertEqual(record["daily_working_minutes"], 420)
        self.assertFalse(record["has_incomplete_session"])

    def test_multiple_sessions_are_added_to_daily_total(self):
        local_start = timezone.localtime(self.attendance1.clock_in)

        second_clock_in = local_start.replace(
            hour=18,
            minute=0,
            second=0,
            microsecond=0,
        )

        second_clock_out = second_clock_in + timedelta(hours=2)

        second_session = AttendanceSession.objects.create(
            employee=self.employee1,
            clock_in=second_clock_in,
            clock_out=second_clock_out,
            status=AttendanceSession.Status.COMPLETED,
        )

        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/"
        )

        self.assertEqual(response.status_code, 200)

        record = next(
            item
            for item in response.data
            if item["id"] == second_session.id
        )

        self.assertEqual(record["working_minutes"], 120)
        self.assertEqual(record["daily_working_minutes"], 540)

    def test_daily_total_flags_incomplete_session(self):
        local_start = timezone.localtime(self.today)

        completed_clock_in = local_start - timedelta(hours=3)
        completed_clock_out = local_start - timedelta(hours=1)

        AttendanceSession.objects.create(
            employee=self.employee1,
            clock_in=completed_clock_in,
            clock_out=completed_clock_out,
            status=AttendanceSession.Status.COMPLETED,
        )

        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/"
        )

        self.assertEqual(response.status_code, 200)

        record = next(
            item
            for item in response.data
            if item["id"] == self.attendance2.id
        )

        self.assertTrue(record["missing_clock_out"])
        self.assertTrue(record["has_incomplete_session"])
        self.assertIsNone(record["working_minutes"])
        self.assertEqual(record["daily_working_minutes"], 120)

    def test_csv_export_contains_report_data(self):
        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/export/"
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response["Content-Type"],
            "text/csv; charset=utf-8",
        )

        rows = list(
            csv.reader(
                StringIO(response.content.decode("utf-8"))
            )
        )

        self.assertEqual(
            rows[0],
            [
                "Employee",
                "Original Clock In",
                "Original Clock Out",
                "Effective Clock In",
                "Effective Clock Out",
                "Status",
                "Working Minutes",
                "Daily Working Minutes",
                "Has Incomplete Session",
                "Missing Clock Out",
                "Break Count",
                "Correction Status",
            ],
        )

        self.assertEqual(len(rows) - 1, 2)

        employee_names = [row[0] for row in rows[1:]]

        self.assertTrue(
            all(name == "John Employee" for name in employee_names)
        )

        completed_row = next(
            row for row in rows[1:]
            if row[5] == "COMPLETED"
        )

        self.assertEqual(completed_row[6], "420")
        self.assertEqual(completed_row[7], "420")
        self.assertEqual(completed_row[8], "False")
        self.assertEqual(completed_row[9], "False")
        self.assertEqual(completed_row[10], "1")
        self.assertEqual(completed_row[11], "")

        incomplete_row = next(
            row for row in rows[1:]
            if row[5] == "IN_PROGRESS"
        )

        self.assertEqual(incomplete_row[6], "")
        self.assertEqual(incomplete_row[8], "True")
        self.assertEqual(incomplete_row[9], "True")
        self.assertEqual(incomplete_row[10], "0")
        self.assertEqual(incomplete_row[11], "")

    def test_csv_export_includes_correction_status(self):
        self.create_correction(
            self.attendance1,
            CorrectionRequest.Status.PENDING,
        )

        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/export/"
        )

        self.assertEqual(response.status_code, 200)

        rows = list(
            csv.reader(
                StringIO(response.content.decode("utf-8"))
            )
        )

        completed_row = next(
            row for row in rows[1:]
            if row[5] == "COMPLETED"
        )

        self.assertEqual(
            completed_row[11],
            CorrectionRequest.Status.PENDING,
        )

    def test_report_timestamps_use_colombo_timezone(self):
        self.client.force_authenticate(user=self.employee1)

        response = self.client.get(
            "/api/reports/employee/history/"
        )

        self.assertEqual(response.status_code, 200)

        record = next(
            item
            for item in response.data
            if item["id"] == self.attendance1.id
        )

        self.assertTrue(
            record["effective_clock_in"].endswith("+05:30")
        )

        self.assertTrue(
            record["effective_clock_out"].endswith("+05:30")
        )

        self.assertEqual(len(record["breaks"]), 1)

        self.assertTrue(
            record["breaks"][0]["break_start"].endswith("+05:30")
        )

        self.assertTrue(
            record["breaks"][0]["break_end"].endswith("+05:30")
        )

    def test_csv_export_matches_employee_history(self):
        self.client.force_authenticate(user=self.employee1)

        filters = {"status": "COMPLETED"}

        history_response = self.client.get(
            "/api/reports/employee/history/",
            filters,
        )

        export_response = self.client.get(
            "/api/reports/export/",
            filters,
        )

        self.assertEqual(history_response.status_code, 200)
        self.assertEqual(export_response.status_code, 200)

        rows = list(
            csv.reader(
                StringIO(export_response.content.decode("utf-8"))
            )
        )

        self.assertEqual(
            len(rows) - 1,
            len(history_response.data),
        )

        csv_record = rows[1]
        api_record = history_response.data[0]

        self.assertEqual(
            csv_record[3],
            api_record["effective_clock_in"],
        )

        self.assertEqual(
            csv_record[4],
            api_record["effective_clock_out"],
        )

        self.assertEqual(
            int(csv_record[6]),
            api_record["working_minutes"],
        )

        self.assertEqual(
            int(csv_record[7]),
            api_record["daily_working_minutes"],
        )

        self.assertEqual(
            csv_record[8] == "True",
            api_record["has_incomplete_session"],
        )

        self.assertEqual(
            csv_record[5],
            api_record["status"],
        )

        self.assertEqual(
            csv_record[11],
            api_record["correction_status"] or "",
        )

    def test_manager_csv_export_contains_only_team_records(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.get(
            "/api/reports/export/"
        )

        self.assertEqual(response.status_code, 200)

        rows = list(
            csv.reader(
                StringIO(response.content.decode("utf-8"))
            )
        )

        employee_names = {
            row[0] for row in rows[1:]
        }

        self.assertEqual(
            employee_names,
            {"John Employee", "Jane Employee"},
        )

        self.assertNotIn("David Employee", employee_names)

    def test_incomplete_only_day_has_no_daily_working_minutes(self):
        incomplete_session = AttendanceSession.objects.create(
            employee=self.employee2,
            clock_in=self.today,
            clock_out=None,
            status=AttendanceSession.Status.IN_PROGRESS,
        )

        self.client.force_authenticate(user=self.employee2)

        history_response = self.client.get(
            "/api/reports/employee/history/"
        )

        self.assertEqual(history_response.status_code, 200)

        record = next(
            item
            for item in history_response.data
            if item["id"] == incomplete_session.id
        )

        self.assertIsNone(record["working_minutes"])
        self.assertIsNone(record["daily_working_minutes"])
        self.assertTrue(record["has_incomplete_session"])
        self.assertTrue(record["missing_clock_out"])

        export_response = self.client.get(
            "/api/reports/export/"
        )

        self.assertEqual(export_response.status_code, 200)

        rows = list(
            csv.reader(
                StringIO(export_response.content.decode("utf-8"))
            )
        )

        incomplete_row = next(
            row for row in rows[1:]
            if row[5] == "IN_PROGRESS"
        )

        self.assertEqual(incomplete_row[6], "")
        self.assertEqual(incomplete_row[7], "")
        self.assertEqual(incomplete_row[8], "True")
        self.assertEqual(incomplete_row[9], "True")

    def test_manager_date_filter_returns_matching_team_records(self):
        self.client.force_authenticate(user=self.manager)

        selected_date = timezone.localdate(
            self.attendance1.clock_in
        ).isoformat()

        response = self.client.get(
            "/api/reports/manager/team/",
            {
                "start_date": selected_date,
                "end_date": selected_date,
            },
        )

        self.assertEqual(response.status_code, 200)

        returned_ids = {
            record["id"] for record in response.data
        }

        self.assertEqual(
            returned_ids,
            {self.attendance1.id, self.attendance3.id},
        )

    def test_manager_status_filter_returns_matching_team_records(self):
        self.client.force_authenticate(user=self.manager)

        response = self.client.get(
            "/api/reports/manager/team/",
            {"status": "COMPLETED"},
        )

        self.assertEqual(response.status_code, 200)

        returned_ids = {
            record["id"] for record in response.data
        }

        self.assertEqual(
            returned_ids,
            {self.attendance1.id, self.attendance3.id},
        )

    def test_overnight_session_is_reported_under_clock_in_date(self):
        overnight_start = timezone.make_aware(
            datetime(2026, 12, 23, 22, 0),
        )

        overnight_end = timezone.make_aware(
            datetime(2026, 12, 24, 6, 0),
        )

        overnight_session = AttendanceSession.objects.create(
            employee=self.employee1,
            clock_in=overnight_start,
            clock_out=overnight_end,
            status=AttendanceSession.Status.COMPLETED,
        )

        self.client.force_authenticate(user=self.employee1)

        start_date = timezone.localtime(
            overnight_start
        ).date().isoformat()

        end_date = timezone.localtime(
            overnight_end
        ).date().isoformat()

        response = self.client.get(
            "/api/reports/employee/history/",
            {
                "start_date": start_date,
                "end_date": start_date,
            },
        )

        self.assertEqual(response.status_code, 200)

        returned_ids = {
            record["id"] for record in response.data
        }

        self.assertIn(overnight_session.id, returned_ids)

        response_next_day = self.client.get(
            "/api/reports/employee/history/",
            {
                "start_date": end_date,
                "end_date": end_date,
            },
        )

        self.assertEqual(response_next_day.status_code, 200)

        next_day_ids = {
            record["id"] for record in response_next_day.data
        }

        self.assertNotIn(overnight_session.id, next_day_ids)