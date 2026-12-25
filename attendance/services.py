from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from .models import AttendanceSession, Break


@transaction.atomic
def clock_in(employee):
    """
    Create a new attendance session using the server timestamp.

    Preserve the first recorded clock-in timestamp.
    """

    employee.__class__.objects.select_for_update().get(
        pk=employee.pk
    )

    if AttendanceSession.objects.filter(
        employee=employee,
        clock_out__isnull=True
    ).exists():
        raise ValidationError(
            "You already have an active attendance session."
        )

    current_time = timezone.now()

    attendance = AttendanceSession.objects.create(
        employee=employee,
        clock_in=current_time,
        original_clock_in=current_time,
        status=AttendanceSession.Status.IN_PROGRESS,
    )

    return attendance


@transaction.atomic
def clock_out(employee):
    """
    Complete the employee's active attendance session.

    Preserve the first recorded clock-out timestamp.
    """

    attendance = (
        AttendanceSession.objects
        .select_for_update()
        .filter(
            employee=employee,
            clock_out__isnull=True
        )
        .first()
    )

    if attendance is None:
        raise ValidationError(
            "No active attendance session found."
        )

    if attendance.breaks.filter(
        break_end__isnull=True
    ).exists():
        raise ValidationError(
            "Please end your break before clocking out."
        )

    current_time = timezone.now()

    attendance.clock_out = current_time

    if attendance.original_clock_out is None:
        attendance.original_clock_out = current_time

    attendance.status = AttendanceSession.Status.COMPLETED

    attendance.save(
        update_fields=[
            "clock_out",
            "original_clock_out",
            "status",
            "updated_at",
        ]
    )

    return attendance


@transaction.atomic
def break_start(employee):
    """
    Start a break within the active attendance session.
    """

    attendance = (
        AttendanceSession.objects
        .select_for_update()
        .filter(
            employee=employee,
            clock_out__isnull=True
        )
        .first()
    )

    if attendance is None:
        raise ValidationError(
            "Please clock in before starting a break."
        )

    if attendance.breaks.filter(
        break_end__isnull=True
    ).exists():
        raise ValidationError(
            "You already have an active break."
        )

    break_record = Break.objects.create(
        attendance_session=attendance,
        break_start=timezone.now(),
    )

    return break_record


@transaction.atomic
def break_end(employee):
    """
    End the employee's active break.
    """

    attendance = (
        AttendanceSession.objects
        .select_for_update()
        .filter(
            employee=employee,
            clock_out__isnull=True
        )
        .first()
    )

    if attendance is None:
        raise ValidationError(
            "No active attendance session found."
        )

    break_record = (
        attendance.breaks
        .select_for_update()
        .filter(break_end__isnull=True)
        .first()
    )

    if break_record is None:
        raise ValidationError(
            "No active break found."
        )

    break_record.break_end = timezone.now()

    break_record.save(
        update_fields=["break_end"]
    )

    return break_record


def calculate_working_minutes(attendance):
    """
    Calculate total working minutes after deducting breaks.

    Incomplete attendance sessions return None.
    """

    if attendance.clock_out is None:
        return None

    total_seconds = (
        attendance.clock_out - attendance.clock_in
    ).total_seconds()

    total_break_seconds = 0

    for break_record in attendance.breaks.all():

        if break_record.break_end is None:
            return None

        if (
            break_record.break_start < attendance.clock_in
            or break_record.break_end > attendance.clock_out
        ):
            raise ValidationError(
                "Break must be within the attendance session."
            )

        total_break_seconds += (
            break_record.break_end - break_record.break_start
        ).total_seconds()

    working_seconds = total_seconds - total_break_seconds

    if working_seconds < 0:
        raise ValidationError(
            "Invalid break duration."
        )

    return int(working_seconds // 60)