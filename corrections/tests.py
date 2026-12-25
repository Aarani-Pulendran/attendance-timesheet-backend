from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError

from rest_framework.test import APIClient

from accounts.models import User, Team
from attendance.models import AttendanceSession
from corrections.models import CorrectionRequest, AuditEvent
from corrections.services import review_correction


class CorrectionRequestTests(TestCase):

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

        self.other_team = Team.objects.create(
            name="QA Team"
        )

        self.other_manager = User.objects.create_user(
            username="other_manager",
            password="TestPassword123!",
            role="MANAGER",
            team=self.other_team,
        )

        self.start_time = timezone.now() - timedelta(hours=9)
        self.end_time = timezone.now() - timedelta(hours=1)

        self.attendance = AttendanceSession.objects.create(
            employee=self.employee,
            clock_in=self.start_time,
            clock_out=self.end_time,
            status=AttendanceSession.Status.COMPLETED,
        )

        self.correction = CorrectionRequest.objects.create(
            attendance_session=self.attendance,
            requested_by=self.employee,
            proposed_clock_in=(
                self.start_time - timedelta(minutes=30)
            ),
            proposed_clock_out=self.end_time,
            reason="Forgot to clock in.",
        )

    def test_employee_can_submit_correction(self):

        # Create another attendance without a pending correction.
        attendance = AttendanceSession.objects.create(
            employee=self.employee,
            clock_in=self.start_time - timedelta(days=1),
            clock_out=self.end_time - timedelta(days=1),
            status=AttendanceSession.Status.COMPLETED,
        )

        self.client.force_authenticate(
            user=self.employee
        )

        response = self.client.post(
            "/api/corrections/employee/",
            {
                "attendance_session": attendance.id,
                "proposed_clock_in": (
                    self.start_time - timedelta(minutes=15)
                ).isoformat(),
                "proposed_clock_out": self.end_time.isoformat(),
                "reason": "Forgot to clock in.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 201)

    def test_manager_can_approve_correction(self):

        review_correction(
            correction_id=self.correction.id,
            manager=self.manager,
            action="APPROVE",
            comment="Approved.",
        )

        self.correction.refresh_from_db()
        self.attendance.refresh_from_db()

        self.assertEqual(
            self.correction.status,
            CorrectionRequest.Status.APPROVED,
        )

        self.assertEqual(
            self.attendance.clock_in,
            self.correction.proposed_clock_in,
        )

        self.assertTrue(
            AuditEvent.objects.filter(
                correction_request=self.correction,
                action=AuditEvent.Action.CORRECTION_APPROVED,
            ).exists()
        )

    def test_manager_can_reject_correction(self):

        original_clock_in = self.attendance.clock_in

        review_correction(
            correction_id=self.correction.id,
            manager=self.manager,
            action="REJECT",
            comment="Rejected.",
        )

        self.correction.refresh_from_db()
        self.attendance.refresh_from_db()

        self.assertEqual(
            self.correction.status,
            CorrectionRequest.Status.REJECTED,
        )

        self.assertEqual(
            self.attendance.clock_in,
            original_clock_in,
        )

        self.assertTrue(
            AuditEvent.objects.filter(
                correction_request=self.correction,
                action=AuditEvent.Action.CORRECTION_REJECTED,
            ).exists()
        )

    def test_duplicate_approval_is_prevented(self):

        review_correction(
            correction_id=self.correction.id,
            manager=self.manager,
            action="APPROVE",
        )

        with self.assertRaises(ValidationError):

            review_correction(
                correction_id=self.correction.id,
                manager=self.manager,
                action="APPROVE",
            )

    def test_manager_cannot_review_another_team_correction(self):

        with self.assertRaises(ValidationError):

            review_correction(
                correction_id=self.correction.id,
                manager=self.other_manager,
                action="APPROVE",
            )

    def test_manager_cannot_review_own_correction(self):

        manager_attendance = AttendanceSession.objects.create(
            employee=self.manager,
            clock_in=self.start_time,
            clock_out=self.end_time,
            status=AttendanceSession.Status.COMPLETED,
        )

        manager_correction = CorrectionRequest.objects.create(
            attendance_session=manager_attendance,
            requested_by=self.manager,
            proposed_clock_in=(
                self.start_time - timedelta(minutes=30)
            ),
            proposed_clock_out=self.end_time,
            reason="Testing self approval.",
        )

        with self.assertRaises(ValidationError):

            review_correction(
                correction_id=manager_correction.id,
                manager=self.manager,
                action="APPROVE",
            )