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

    if current_time <= attendance.clock_in:
        raise ValidationError(
            "Clock-out time must be after clock-in time."
        )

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

    current_time = timezone.now()

    if current_time < attendance.clock_in:
        raise ValidationError(
            "Break start time cannot be before clock-in time."
        )

    break_record = Break.objects.create(
        attendance_session=attendance,
        break_start=current_time,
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

    current_time = timezone.now()

    if current_time <= break_record.break_start:
        raise ValidationError(
            "Break end time must be after break start time."
        )

    break_record.break_end = current_time

    break_record.save(
        update_fields=["break_end"]
    )

    return break_record


def calculate_working_minutes(attendance):
    """
    Calculate total working minutes after deducting breaks.

    Incomplete attendance sessions return None.

    Reject breaks outside attendance and overlapping break intervals.
    """

    if attendance.clock_out is None:
        return None

    total_seconds = (
        attendance.clock_out - attendance.clock_in
    ).total_seconds()

    if total_seconds <= 0:
        raise ValidationError(
            "Invalid attendance duration."
        )

    total_break_seconds = 0
    previous_break_end = None

    breaks = attendance.breaks.all().order_by("break_start")

    for break_record in breaks:

        if break_record.break_end is None:
            return None

        if (
            break_record.break_start < attendance.clock_in
            or break_record.break_end > attendance.clock_out
        ):
            raise ValidationError(
                "Break must be within the attendance session."
            )

        if break_record.break_end <= break_record.break_start:
            raise ValidationError(
                "Break end must be after break start."
            )

        if (
            previous_break_end is not None
            and break_record.break_start < previous_break_end
        ):
            raise ValidationError(
                "Break periods must not overlap."
            )

        total_break_seconds += (
            break_record.break_end - break_record.break_start
        ).total_seconds()

        previous_break_end = break_record.break_end

    working_seconds = total_seconds - total_break_seconds

    if working_seconds < 0:
        raise ValidationError(
            "Invalid break duration."
        )

    return int(working_seconds // 60)