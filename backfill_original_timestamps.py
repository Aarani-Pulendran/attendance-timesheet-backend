from django.db import transaction
from django.utils.dateparse import parse_datetime

from attendance.models import AttendanceSession
from corrections.models import CorrectionRequest, AuditEvent


with transaction.atomic():
    updated = []

    for session in AttendanceSession.objects.select_for_update().all():

        original_in = session.original_clock_in
        original_out = session.original_clock_out

        approved = CorrectionRequest.objects.filter(
            attendance_session=session,
            status=CorrectionRequest.Status.APPROVED,
        ).order_by("reviewed_at").first()

        if approved:
            audit = AuditEvent.objects.filter(
                correction_request=approved,
                action=AuditEvent.Action.CORRECTION_APPROVED,
            ).order_by("created_at").first()

            if audit:
                before = audit.before_data

                original_in = (
                    parse_datetime(before["clock_in"])
                    if before.get("clock_in")
                    else original_in
                )

                original_out = (
                    parse_datetime(before["clock_out"])
                    if before.get("clock_out")
                    else original_out
                )

        original_in = original_in or session.clock_in
        original_out = original_out or session.clock_out

        if (
            session.original_clock_in != original_in
            or session.original_clock_out != original_out
        ):
            session.original_clock_in = original_in
            session.original_clock_out = original_out

            session.save(update_fields=[
                "original_clock_in",
                "original_clock_out",
            ])

            updated.append(session.id)

    print("Updated attendance IDs:", updated)
    print("Backfill completed successfully.")
