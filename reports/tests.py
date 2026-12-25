import csv
from datetime import timedelta
from io import StringIO

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from rest_framework.test import APIClient

from accounts.models import User, Team
from attendance.models import AttendanceSession, Break


class AttendanceReportTests(TestCase):

    def setUp(self):
        self.client = APIClient()

        # Create two teams
        self.team_a = Team.objects.create(name="Development")
        self.team_b = Team.objects.create(name="QA")

        # Create manager
        self.manager = User.objects.create_user(
            username="manager1",
            password="testpass123",
            role=User.Role.MANAGER,
            team=self.team_a,
            first_name="Test",
            last_name="Manager",
        )

        # Create employees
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

        self.today = timezone.now()

        # Employee 1: completed attendance
        self.attendance1 = AttendanceSession.objects.create(
            employee=self.employee1,
            clock_in=self.today - timedelta(days=1, hours=9),
            clock_out=self.today - timedelta(days=1, hours=1),
            status=AttendanceSession.Status.COMPLETED,
        )

        # Add a 1-hour break
        Break.objects.create(
            attendance_session=self.attendance1,
            break_start=self.today - timedelta(days=1, hours=5),
            break_end=self.today - timedelta(days=1, hours=4),
        )

        # Employee 1: incomplete attendance
        self.attendance2 = AttendanceSession.objects.create(
            employee=self.employee1,
            clock_in=self.today,
            clock_out=None,
            status=AttendanceSession.Status.IN_PROGRESS,
        )

        # Employee 2: completed attendance
        self.attendance3 = AttendanceSession.objects.create(
            employee=self.employee2,
            clock_in=self.today - timedelta(days=1, hours=9),
            clock_out=self.today - timedelta(days=1, hours=1),
            status=AttendanceSession.Status.COMPLETED,
        )

        # Employee 3: another team's attendance
        self.attendance4 = AttendanceSession.objects.create(
            employee=self.employee3,
            clock_in=self.today - timedelta(hours=8),
            clock_out=self.today - timedelta(hours=2),
            status=AttendanceSession.Status.COMPLETED,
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

        self.assertNotIn(
            self.attendance4.id,
            returned_ids,
        )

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

        selected_date = self.today.date().isoformat()

        response = self.client.get(
            "/api/reports/employee/history/",
            {"start_date": selected_date, "end_date": selected_date},
        )

        self.assertEqual(response.status_code, 200)

        returned_ids = {
            record["id"] for record in response.data
        }

        self.assertEqual(
            returned_ids,
            {self.attendance2.id},
        )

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

        self.assertTrue(
            incomplete_record["missing_clock_out"]
        )

        self.assertIsNone(
            incomplete_record["working_minutes"]
        )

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

        csv_content = response.content.decode("utf-8")
        rows = list(csv.reader(StringIO(csv_content)))

        # Check CSV header
        self.assertEqual(
            rows[0],
            [
                "Employee",
                "Clock In",
                "Clock Out",
                "Status",
                "Working Minutes",
                "Missing Clock Out",
                "Break Count",
            ],
        )

        # Two attendance records belong to employee1
        self.assertEqual(len(rows) - 1, 2)

        # CSV must not contain another employee's records
        employee_names = [row[0] for row in rows[1:]]

        self.assertTrue(
            all(name == "John Employee" for name in employee_names)
        )

        # Verify completed attendance working minutes:
        # 8 hours total - 1 hour break = 420 minutes
        completed_row = next(
            row for row in rows[1:]
            if row[3] == "COMPLETED"
        )

        self.assertEqual(completed_row[4], "420")
        self.assertEqual(completed_row[5], "False")
        self.assertEqual(completed_row[6], "1")

        # Verify incomplete attendance
        incomplete_row = next(
            row for row in rows[1:]
            if row[3] == "IN_PROGRESS"
        )

        self.assertEqual(incomplete_row[4], "")
        self.assertEqual(incomplete_row[5], "True")