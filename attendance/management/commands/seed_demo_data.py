from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User, Team
from attendance.models import AttendanceSession, Break


class Command(BaseCommand):
    help = "Create demo teams, users, and attendance records."

    @transaction.atomic
    def handle(self, *args, **options):
        current_date = timezone.localdate()
        current_tz = timezone.get_current_timezone()

        def make_datetime(day, hour, minute=0):
            naive_datetime = datetime.combine(
                day,
                time(hour, minute),
            )
            return timezone.make_aware(
                naive_datetime,
                current_tz,
            )

        # Create teams.
        development, _ = Team.objects.get_or_create(
            name="Demo Development"
        )

        # Create demo manager.
        manager, manager_created = User.objects.get_or_create(
            username="demo_manager",
            defaults={
                "first_name": "Demo",
                "last_name": "Manager",
                "email": "manager@example.com",
                "role": User.Role.MANAGER,
                "team": development,
            },
        )

        if manager_created:
            manager.set_password("DemoManager@123")
            manager.save()

        # Create demo employees.
        employees = {}

        employee_details = [
            ("demo_normal", "Normal", "Employee"),
            ("demo_overnight", "Overnight", "Employee"),
            ("demo_incomplete", "Incomplete", "Employee"),
        ]

        for username, first_name, last_name in employee_details:
            employee, created = User.objects.get_or_create(
                username=username,
                defaults={
                    "first_name": first_name,
                    "last_name": last_name,
                    "email": f"{username}@example.com",
                    "role": User.Role.EMPLOYEE,
                    "team": development,
                },
            )

            if created:
                employee.set_password("DemoEmployee@123")
                employee.save()

            employees[username] = employee

        # Scenario 1: Normal attendance.
        normal_employee = employees["demo_normal"]

        normal_clock_in = make_datetime(
            current_date - timedelta(days=1),
            9,
        )
        normal_clock_out = make_datetime(
            current_date - timedelta(days=1),
            17,
        )

        normal_session, normal_created = (
            AttendanceSession.objects.get_or_create(
                employee=normal_employee,
                clock_in=normal_clock_in,
                defaults={
                    "clock_out": normal_clock_out,
                    "original_clock_in": normal_clock_in,
                    "original_clock_out": normal_clock_out,
                    "status": AttendanceSession.Status.COMPLETED,
                },
            )
        )

        if normal_created:
            Break.objects.create(
                attendance_session=normal_session,
                break_start=make_datetime(
                    current_date - timedelta(days=1),
                    13,
                ),
                break_end=make_datetime(
                    current_date - timedelta(days=1),
                    14,
                ),
            )

        # Scenario 2: Overnight attendance.
        overnight_employee = employees["demo_overnight"]

        overnight_date = current_date - timedelta(days=2)

        overnight_clock_in = make_datetime(
            overnight_date,
            22,
        )
        overnight_clock_out = make_datetime(
            overnight_date + timedelta(days=1),
            6,
        )

        overnight_session, overnight_created = (
            AttendanceSession.objects.get_or_create(
                employee=overnight_employee,
                clock_in=overnight_clock_in,
                defaults={
                    "clock_out": overnight_clock_out,
                    "original_clock_in": overnight_clock_in,
                    "original_clock_out": overnight_clock_out,
                    "status": AttendanceSession.Status.COMPLETED,
                },
            )
        )

        if overnight_created:
            Break.objects.create(
                attendance_session=overnight_session,
                break_start=make_datetime(
                    overnight_date + timedelta(days=1),
                    2,
                ),
                break_end=make_datetime(
                    overnight_date + timedelta(days=1),
                    2,
                    30,
                ),
            )

        # Scenario 3: Incomplete attendance.
        incomplete_employee = employees["demo_incomplete"]

        incomplete_clock_in = make_datetime(
            current_date,
            8,
        )

        incomplete_session = (
            AttendanceSession.objects.filter(
                employee=incomplete_employee,
                clock_out__isnull=True,
            ).first()
        )

        if incomplete_session is None:
            incomplete_session = AttendanceSession.objects.create(
                employee=incomplete_employee,
                clock_in=incomplete_clock_in,
                original_clock_in=incomplete_clock_in,
                status=AttendanceSession.Status.INCOMPLETE,
            )

        self.stdout.write(
            self.style.SUCCESS(
                "Demo data created/verified successfully!"
            )
        )

        self.stdout.write("Team: Demo Development")
        self.stdout.write("Manager: demo_manager")
        self.stdout.write("Employees:")
        self.stdout.write(" - demo_normal")
        self.stdout.write(" - demo_overnight")
        self.stdout.write(" - demo_incomplete")

        self.stdout.write(
            "Normal attendance: 09:00 - 17:00, 1-hour break"
        )
        self.stdout.write(
            "Overnight attendance: 22:00 - 06:00, 30-minute break"
        )
        self.stdout.write(
            "Incomplete attendance: 08:00, no clock-out"
        )