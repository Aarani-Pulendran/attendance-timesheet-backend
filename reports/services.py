from django.db.models import Q
from django.utils import timezone

from attendance.models import AttendanceSession
from attendance.services import calculate_working_minutes


def calculate_daily_summaries(attendance_records):
    """
    Calculate daily working minutes for each employee.

    Sessions are grouped by their local clock-in date.
    Incomplete sessions are flagged and are not counted as zero minutes.
    """

    records = list(attendance_records)

    if not records:
        return records, {}

    employee_dates = {
        (record.employee_id, timezone.localdate(record.clock_in))
        for record in records
    }

    query_filter = Q()

    for employee_id, attendance_date in employee_dates:
        query_filter |= Q(
            employee_id=employee_id,
            clock_in__date=attendance_date,
        )

    daily_sessions = (
        AttendanceSession.objects
        .filter(query_filter)
        .prefetch_related("breaks")
        .order_by("clock_in")
    )

    summaries = {
        key: {
            "daily_working_minutes": None,
            "has_incomplete_session": False,
        }
        for key in employee_dates
    }

    for session in daily_sessions:
        key = (
            session.employee_id,
            timezone.localdate(session.clock_in),
        )

        working_minutes = calculate_working_minutes(session)

        if working_minutes is None:
            summaries[key]["has_incomplete_session"] = True
        else:
            if summaries[key]["daily_working_minutes"] is None:
                summaries[key]["daily_working_minutes"] = 0

            summaries[key]["daily_working_minutes"] += working_minutes

    return records, summaries