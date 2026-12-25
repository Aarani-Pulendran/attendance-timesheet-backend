from io import StringIO

from django.core.management import call_command
from django.test import TestCase

from accounts.models import User
from attendance.models import AttendanceSession, Break


class SeedDemoDataTests(TestCase):

    def run_seed_command(self):
        output = StringIO()
        call_command("seed_demo_data", stdout=output)
        return output.getvalue()

    def test_seed_command_creates_demo_data(self):
        output = self.run_seed_command()

        self.assertIn(
            "Demo data created/verified successfully!",
            output,
        )

        self.assertEqual(
            User.objects.filter(username__startswith="demo_").count(),
            4,
        )

        self.assertEqual(
            AttendanceSession.objects.filter(
                employee__username__startswith="demo_"
            ).count(),
            3,
        )

        self.assertEqual(
            Break.objects.filter(
                attendance_session__employee__username__startswith="demo_"
            ).count(),
            2,
        )

    def test_seed_command_is_idempotent(self):
        self.run_seed_command()

        initial_users = User.objects.filter(
            username__startswith="demo_"
        ).count()

        initial_sessions = AttendanceSession.objects.filter(
            employee__username__startswith="demo_"
        ).count()

        initial_breaks = Break.objects.filter(
            attendance_session__employee__username__startswith="demo_"
        ).count()

        self.run_seed_command()

        self.assertEqual(
            User.objects.filter(username__startswith="demo_").count(),
            initial_users,
        )

        self.assertEqual(
            AttendanceSession.objects.filter(
                employee__username__startswith="demo_"
            ).count(),
            initial_sessions,
        )

        self.assertEqual(
            Break.objects.filter(
                attendance_session__employee__username__startswith="demo_"
            ).count(),
            initial_breaks,
        )

    def test_incomplete_attendance_has_no_clock_out(self):
        self.run_seed_command()

        incomplete_session = AttendanceSession.objects.get(
            employee__username="demo_incomplete"
        )

        self.assertIsNone(incomplete_session.clock_out)
        self.assertEqual(
            incomplete_session.status,
            AttendanceSession.Status.INCOMPLETE,
        )
