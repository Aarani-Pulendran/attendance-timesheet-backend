from datetime import timedelta

from django.test import TestCase
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction

from rest_framework.test import APIClient

from accounts.models import User, Team
from attendance.models import AttendanceSession, Break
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

        attendance = AttendanceSession.objects.create(
            employee=self.employee,
            clock_in=self.start_time - timedelta(days=1),
            clock_out=self.end_time - timedelta(days=1),
            status=AttendanceSession.Status.COMPLETED,
        )

        self.client.force_authenticate(user=self.employee)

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

    def test_employee_cannot_submit_correction_for_another_employee(self):

        another_employee = User.objects.create_user(
            username="another_employee",
            password="TestPassword123!",
            role="EMPLOYEE",
            team=self.team,
        )

        another_attendance = AttendanceSession.objects.create(
            employee=another_employee,
            clock_in=self.start_time - timedelta(days=1),
            clock_out=self.end_time - timedelta(days=1),
            status=AttendanceSession.Status.COMPLETED,
        )

        self.client.force_authenticate(user=self.employee)

        response = self.client.post(
            "/api/corrections/employee/",
            {
                "attendance_session": another_attendance.id,
                "proposed_clock_in": (
                    self.start_time - timedelta(minutes=15)
                ).isoformat(),
                "proposed_clock_out": self.end_time.isoformat(),
                "reason": "Testing unauthorized correction.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.assertFalse(
            CorrectionRequest.objects.filter(
                attendance_session=another_attendance,
                requested_by=self.employee,
            ).exists()
        )

    def test_manager_can_approve_correction(self):

        original_clock_in = self.attendance.clock_in
        original_clock_out = self.attendance.clock_out

        proposed_clock_in = self.correction.proposed_clock_in
        proposed_clock_out = self.correction.proposed_clock_out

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

        self.assertEqual(self.attendance.clock_in, proposed_clock_in)
        self.assertEqual(self.attendance.clock_out, proposed_clock_out)

        self.assertEqual(
            self.attendance.original_clock_in,
            original_clock_in,
        )

        self.assertEqual(
            self.attendance.original_clock_out,
            original_clock_out,
        )

        audit_event = AuditEvent.objects.get(
            correction_request=self.correction,
            action=AuditEvent.Action.CORRECTION_APPROVED,
        )

        self.assertEqual(audit_event.performed_by, self.manager)

        self.assertEqual(
            audit_event.before_data["effective_clock_in"],
            original_clock_in.isoformat(),
        )

        self.assertEqual(
            audit_event.before_data["effective_clock_out"],
            original_clock_out.isoformat(),
        )

        self.assertIsNone(
            audit_event.before_data["original_clock_in"]
        )

        self.assertIsNone(
            audit_event.before_data["original_clock_out"]
        )

        self.assertEqual(
            audit_event.after_data["original_clock_in"],
            original_clock_in.isoformat(),
        )

        self.assertEqual(
            audit_event.after_data["original_clock_out"],
            original_clock_out.isoformat(),
        )

        self.assertEqual(
            audit_event.after_data["effective_clock_in"],
            proposed_clock_in.isoformat(),
        )

        self.assertEqual(
            audit_event.after_data["effective_clock_out"],
            proposed_clock_out.isoformat(),
        )

        self.assertEqual(
            audit_event.after_data["status"],
            AttendanceSession.Status.COMPLETED,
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

    def test_duplicate_pending_correction_is_prevented(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CorrectionRequest.objects.create(
                    attendance_session=self.attendance,
                    requested_by=self.employee,
                    proposed_clock_in=(
                        self.start_time - timedelta(minutes=15)
                    ),
                    proposed_clock_out=self.end_time,
                    reason="Another pending correction.",
                )

        self.assertEqual(
            CorrectionRequest.objects.filter(
                attendance_session=self.attendance,
                status=CorrectionRequest.Status.PENDING,
            ).count(),
            1,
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

    def test_database_rejects_invalid_proposed_times(self):

        with self.assertRaises(IntegrityError):

            with transaction.atomic():

                CorrectionRequest.objects.filter(
                    pk=self.correction.pk
                ).update(
                    proposed_clock_out=(
                        self.correction.proposed_clock_in
                        - timedelta(minutes=1)
                    )
                )

        self.attendance.refresh_from_db()
        self.correction.refresh_from_db()

        self.assertEqual(
            self.attendance.clock_in,
            self.start_time,
        )

        self.assertEqual(
            self.attendance.clock_out,
            self.end_time,
        )

        self.assertEqual(
            self.correction.proposed_clock_out,
            self.end_time,
        )

        self.assertFalse(
            AuditEvent.objects.filter(
                correction_request=self.correction,
            ).exists()
        )

    def test_approval_rejects_break_outside_proposed_session(self):

        Break.objects.create(
            attendance_session=self.attendance,
            break_start=self.start_time + timedelta(minutes=15),
            break_end=self.start_time + timedelta(minutes=30),
        )

        self.correction.proposed_clock_in = (
            self.start_time + timedelta(minutes=20)
        )

        self.correction.save(
            update_fields=["proposed_clock_in"]
        )

        with self.assertRaises(ValidationError):

            review_correction(
                correction_id=self.correction.id,
                manager=self.manager,
                action="APPROVE",
            )

        self.attendance.refresh_from_db()

        self.assertEqual(
            self.attendance.clock_in,
            self.start_time,
        )

        self.assertFalse(
            AuditEvent.objects.filter(
                correction_request=self.correction,
            ).exists()
        )

    def test_approval_rejects_open_break(self):

        Break.objects.create(
            attendance_session=self.attendance,
            break_start=self.start_time + timedelta(hours=2),
            break_end=None,
        )

        with self.assertRaises(ValidationError):

            review_correction(
                correction_id=self.correction.id,
                manager=self.manager,
                action="APPROVE",
            )

        self.attendance.refresh_from_db()

        self.assertEqual(
            self.attendance.clock_in,
            self.start_time,
        )

        self.assertFalse(
            AuditEvent.objects.filter(
                correction_request=self.correction,
            ).exists()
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

    def test_employee_cannot_access_manager_review_endpoint(self):

        self.client.force_authenticate(user=self.employee)

        response = self.client.post(
            f"/api/corrections/manager/{self.correction.id}/review/",
            {
                "action": "APPROVE",
                "comment": "Unauthorized approval attempt.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 403)

        self.correction.refresh_from_db()

        self.assertEqual(
            self.correction.status,
            CorrectionRequest.Status.PENDING,
        )

        self.assertFalse(
            AuditEvent.objects.filter(
                correction_request=self.correction,
            ).exists()
        )

    def test_employee_can_only_view_own_correction_history(self):

        another_employee = User.objects.create_user(
            username="history_employee",
            password="TestPassword123!",
            role="EMPLOYEE",
            team=self.team,
        )

        another_attendance = AttendanceSession.objects.create(
            employee=another_employee,
            clock_in=self.start_time - timedelta(days=1),
            clock_out=self.end_time - timedelta(days=1),
            status=AttendanceSession.Status.COMPLETED,
        )

        another_correction = CorrectionRequest.objects.create(
            attendance_session=another_attendance,
            requested_by=another_employee,
            proposed_clock_in=(
                self.start_time - timedelta(days=1, minutes=30)
            ),
            proposed_clock_out=(
                self.end_time - timedelta(days=1)
            ),
            reason="Another employee's correction.",
        )

        self.client.force_authenticate(user=self.employee)

        response = self.client.get(
            "/api/corrections/employee/"
        )

        self.assertEqual(response.status_code, 200)

        returned_ids = {
            item["id"] for item in response.data
        }

        self.assertIn(self.correction.id, returned_ids)
        self.assertNotIn(another_correction.id, returned_ids)

    def test_other_team_manager_cannot_review_correction_through_api(self):

        self.client.force_authenticate(user=self.other_manager)

        response = self.client.post(
            f"/api/corrections/manager/{self.correction.id}/review/",
            {
                "action": "APPROVE",
                "comment": "Attempted cross-team approval.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)

        self.correction.refresh_from_db()

        self.assertEqual(
            self.correction.status,
            CorrectionRequest.Status.PENDING,
        )

        self.assertFalse(
            AuditEvent.objects.filter(
                correction_request=self.correction,
            ).exists()
        )

    def test_manager_review_rejects_non_string_comment(self):

        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            f"/api/corrections/manager/{self.correction.id}/review/",
            {
                "action": "APPROVE",
                "comment": 12345,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("comment", response.data)

        self.correction.refresh_from_db()

        self.assertEqual(
            self.correction.status,
            CorrectionRequest.Status.PENDING,
        )

        self.assertFalse(
            AuditEvent.objects.filter(
                correction_request=self.correction,
            ).exists()
        )

    def test_manager_review_rejects_comment_over_500_characters(self):

        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            f"/api/corrections/manager/{self.correction.id}/review/",
            {
                "action": "APPROVE",
                "comment": "A" * 501,
            },
            format="json",
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn("comment", response.data)

        self.correction.refresh_from_db()

        self.assertEqual(
            self.correction.status,
            CorrectionRequest.Status.PENDING,
        )

        self.assertFalse(
            AuditEvent.objects.filter(
                correction_request=self.correction,
            ).exists()
        )

    # API-level successful manager review tests

    def test_manager_can_approve_correction_through_api(self):

        original_clock_in = self.attendance.clock_in
        proposed_clock_in = self.correction.proposed_clock_in

        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            f"/api/corrections/manager/{self.correction.id}/review/",
            {
                "action": "APPROVE",
                "comment": "Approved through API.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["correction"]["status"],
            CorrectionRequest.Status.APPROVED,
        )

        self.attendance.refresh_from_db()
        self.correction.refresh_from_db()

        self.assertEqual(
            self.attendance.clock_in,
            proposed_clock_in,
        )

        self.assertEqual(
            self.attendance.original_clock_in,
            original_clock_in,
        )

        self.assertTrue(
            AuditEvent.objects.filter(
                correction_request=self.correction,
                action=AuditEvent.Action.CORRECTION_APPROVED,
                performed_by=self.manager,
            ).exists()
        )

    def test_manager_can_reject_correction_through_api(self):

        original_clock_in = self.attendance.clock_in

        self.client.force_authenticate(user=self.manager)

        response = self.client.post(
            f"/api/corrections/manager/{self.correction.id}/review/",
            {
                "action": "REJECT",
                "comment": "Rejected through API.",
            },
            format="json",
        )

        self.assertEqual(response.status_code, 200)

        self.assertEqual(
            response.data["correction"]["status"],
            CorrectionRequest.Status.REJECTED,
        )

        self.attendance.refresh_from_db()
        self.correction.refresh_from_db()

        self.assertEqual(
            self.attendance.clock_in,
            original_clock_in,
        )

        self.assertTrue(
            AuditEvent.objects.filter(
                correction_request=self.correction,
                action=AuditEvent.Action.CORRECTION_REJECTED,
                performed_by=self.manager,
            ).exists()
        )