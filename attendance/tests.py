from datetime import datetime, timezone as dt_timezone
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from django.db import close_old_connections
from django.test import TestCase, TransactionTestCase

from rest_framework.test import APIClient

from accounts.models import User, Team
from attendance.models import AttendanceSession, Break
from attendance.services import calculate_working_minutes


class AttendanceAPITests(TestCase):

    def setUp(self):
        self.client = APIClient()

        self.team = Team.objects.create(
            name="Development Team"
        )

        self.employee = User.objects.create_user(
            username="employee_test",
            password="TestPassword123!",
            role="EMPLOYEE",
            team=self.team,
        )

        self.manager = User.objects.create_user(
            username="manager_test",
            password="TestPassword123!",
            role="MANAGER",
            team=self.team,
        )

        self.client.force_authenticate(
            user=self.employee
        )

    def test_employee_can_clock_in(self):
        response = self.client.post(
            "/api/attendance/clock-in/"
        )

        self.assertEqual(response.status_code, 201)

        self.assertEqual(
            AttendanceSession.objects.filter(
                employee=self.employee
            ).count(),
            1,
        )

    def test_duplicate_clock_in_is_prevented(self):
        self.client.post(
            "/api/attendance/clock-in/"
        )

        response = self.client.post(
            "/api/attendance/clock-in/"
        )

        self.assertEqual(response.status_code, 400)

    def test_employee_can_clock_out(self):
        clock_in_response = self.client.post(
            "/api/attendance/clock-in/"
        )

        self.assertEqual(clock_in_response.status_code, 201)

        import time
        time.sleep(0.05)

        response = self.client.post(
            "/api/attendance/clock-out/"
        )

        self.assertEqual(response.status_code, 200)

        attendance = AttendanceSession.objects.get(
            employee=self.employee
        )

        self.assertIsNotNone(attendance.clock_out)

        self.assertEqual(
            attendance.status,
            AttendanceSession.Status.COMPLETED,
        )

        self.assertGreater(
            attendance.clock_out,
            attendance.clock_in,
        )

    def test_clock_out_without_clock_in_is_prevented(self):
        response = self.client.post(
            "/api/attendance/clock-out/"
        )

        self.assertEqual(response.status_code, 400)

    def test_employee_can_start_and_end_break(self):
        clock_in_response = self.client.post(
            "/api/attendance/clock-in/"
        )

        self.assertEqual(clock_in_response.status_code, 201)

        start_response = self.client.post(
            "/api/attendance/break-start/"
        )

        self.assertEqual(start_response.status_code, 201)

        import time
        time.sleep(0.05)

        end_response = self.client.post(
            "/api/attendance/break-end/"
        )

        self.assertEqual(end_response.status_code, 200)

        self.assertEqual(
            Break.objects.filter(
                attendance_session__employee=self.employee
            ).count(),
            1,
        )

        break_record = Break.objects.get(
            attendance_session__employee=self.employee
        )

        self.assertIsNotNone(break_record.break_end)

        self.assertGreater(
            break_record.break_end,
            break_record.break_start,
        )

    def test_duplicate_break_start_is_prevented(self):
        self.client.post(
            "/api/attendance/clock-in/"
        )

        self.client.post(
            "/api/attendance/break-start/"
        )

        response = self.client.post(
            "/api/attendance/break-start/"
        )

        self.assertEqual(response.status_code, 400)

    def test_clock_out_with_active_break_is_prevented(self):
        self.client.post(
            "/api/attendance/clock-in/"
        )

        self.client.post(
            "/api/attendance/break-start/"
        )

        response = self.client.post(
            "/api/attendance/clock-out/"
        )

        self.assertEqual(response.status_code, 400)

        attendance = AttendanceSession.objects.get(
            employee=self.employee
        )

        self.assertIsNone(attendance.clock_out)

    def test_manager_cannot_use_employee_attendance_endpoints(self):
        self.client.force_authenticate(
            user=self.manager
        )

        endpoints = [
            "/api/attendance/clock-in/",
            "/api/attendance/clock-out/",
            "/api/attendance/break-start/",
            "/api/attendance/break-end/",
        ]

        for endpoint in endpoints:
            with self.subTest(endpoint=endpoint):
                response = self.client.post(endpoint)

                self.assertEqual(response.status_code, 403)

    def test_break_start_without_clock_in_is_prevented(self):
        response = self.client.post(
            "/api/attendance/break-start/"
        )

        self.assertEqual(response.status_code, 400)

    def test_break_end_without_active_break_is_prevented(self):
        self.client.post(
            "/api/attendance/clock-in/"
        )

        response = self.client.post(
            "/api/attendance/break-end/"
        )

        self.assertEqual(response.status_code, 400)

    def test_overnight_attendance_is_supported(self):

        clock_in_time = datetime(
            2026, 12, 24, 22, 0,
            tzinfo=dt_timezone.utc,
        )

        break_start_time = datetime(
            2026, 12, 25, 1, 0,
            tzinfo=dt_timezone.utc,
        )

        break_end_time = datetime(
            2026, 12, 25, 1, 30,
            tzinfo=dt_timezone.utc,
        )

        clock_out_time = datetime(
            2026, 12, 25, 6, 0,
            tzinfo=dt_timezone.utc,
        )

        # Clock in at 10 PM.
        with patch(
            "attendance.services.timezone.now",
            return_value=clock_in_time,
        ):
            clock_in_response = self.client.post(
                "/api/attendance/clock-in/"
            )

        self.assertEqual(clock_in_response.status_code, 201)

        # Start break at 1 AM the following day.
        with patch(
            "attendance.services.timezone.now",
            return_value=break_start_time,
        ):
            break_start_response = self.client.post(
                "/api/attendance/break-start/"
            )

        self.assertEqual(break_start_response.status_code, 201)

        # End break at 1:30 AM.
        with patch(
            "attendance.services.timezone.now",
            return_value=break_end_time,
        ):
            break_end_response = self.client.post(
                "/api/attendance/break-end/"
            )

        self.assertEqual(break_end_response.status_code, 200)

        # Clock out at 6 AM.
        with patch(
            "attendance.services.timezone.now",
            return_value=clock_out_time,
        ):
            clock_out_response = self.client.post(
                "/api/attendance/clock-out/"
            )

        self.assertEqual(clock_out_response.status_code, 200)

        attendance = AttendanceSession.objects.get(
            employee=self.employee
        )

        # Confirm that the session crosses midnight.
        self.assertEqual(
            attendance.clock_in.date(),
            clock_in_time.date(),
        )

        self.assertEqual(
            attendance.clock_out.date(),
            clock_out_time.date(),
        )

        self.assertEqual(
            attendance.status,
            AttendanceSession.Status.COMPLETED,
        )

        # Total duration: 8 hours.
        # Break duration: 30 minutes.
        # Working duration: 450 minutes.
        self.assertEqual(
            calculate_working_minutes(attendance),
            450,
        )


class ConcurrentClockInTests(TransactionTestCase):

    def setUp(self):
        self.team = Team.objects.create(
            name="Concurrency Test Team"
        )

        self.employee = User.objects.create_user(
            username="concurrent_employee",
            password="TestPassword123!",
            role="EMPLOYEE",
            team=self.team,
        )

    def make_clock_in_request(self, barrier, employee_id):
        close_old_connections()

        try:
            employee = User.objects.get(
                pk=employee_id
            )

            client = APIClient()

            client.force_authenticate(
                user=employee
            )

            # Make both requests start at approximately
            # the same time.
            barrier.wait(timeout=10)

            response = client.post(
                "/api/attendance/clock-in/"
            )

            return response.status_code

        finally:
            close_old_connections()

    def test_simultaneous_clock_in_creates_only_one_session(self):

        barrier = Barrier(2)

        employee_id = self.employee.pk

        with ThreadPoolExecutor(max_workers=2) as executor:

            future_one = executor.submit(
                self.make_clock_in_request,
                barrier,
                employee_id,
            )

            future_two = executor.submit(
                self.make_clock_in_request,
                barrier,
                employee_id,
            )

            status_one = future_one.result(timeout=20)
            status_two = future_two.result(timeout=20)

        # One request should succeed and the other
        # should be rejected.
        self.assertEqual(
            sorted([status_one, status_two]),
            [201, 400],
        )

        # Only one attendance session should exist.
        self.assertEqual(
            AttendanceSession.objects.filter(
                employee_id=employee_id
            ).count(),
            1,
        )

        # Exactly one active session should exist.
        self.assertEqual(
            AttendanceSession.objects.filter(
                employee_id=employee_id,
                clock_out__isnull=True,
            ).count(),
            1,
        )