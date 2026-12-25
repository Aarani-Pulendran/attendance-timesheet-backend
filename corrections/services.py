from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from attendance.models import AttendanceSession
from .models import CorrectionRequest, AuditEvent


@transaction.atomic
def review_correction(correction_id, manager, action, comment=""):
    """
    Approve or reject an employee attendance correction.
    """

    # Lock the correction request to prevent duplicate reviews.
    correction = (
        CorrectionRequest.objects
        .select_for_update()
        .select_related(
            "attendance_session",
            "requested_by",
        )
        .filter(id=correction_id)
        .first()
    )

    if correction is None:
        raise ValidationError("Correction request not found.")

    if correction.status != CorrectionRequest.Status.PENDING:
        raise ValidationError(
            "This correction request has already been reviewed."
        )

    attendance = (
        AttendanceSession.objects
        .select_for_update()
        .get(id=correction.attendance_session_id)
    )

    # Prevent employees from approving their own requests.
    if correction.requested_by_id == manager.id:
        raise ValidationError(
            "You cannot review your own correction request."
        )

    # Ensure the manager belongs to the employee's team.
    if (
        manager.team_id is None
        or manager.team_id != correction.requested_by.team_id
    ):
        raise ValidationError(
            "You are not authorized to review this correction."
        )

    before_data = {
        "clock_in": attendance.clock_in.isoformat(),
        "clock_out": (
            attendance.clock_out.isoformat()
            if attendance.clock_out else None
        ),
        "status": attendance.status,
    }

    if action == "APPROVE":

        proposed_clock_in = correction.proposed_clock_in
        proposed_clock_out = correction.proposed_clock_out

        if proposed_clock_out <= proposed_clock_in:
            raise ValidationError(
                "Proposed clock-out must be later than clock-in."
            )

        # Ensure existing breaks remain within the proposed session.
        breaks = attendance.breaks.all()

        for break_record in breaks:
            if (
                break_record.break_start < proposed_clock_in
                or break_record.break_end is None
                or break_record.break_end > proposed_clock_out
            ):
                raise ValidationError(
                    "Proposed attendance times conflict with existing breaks."
                )

        attendance.clock_in = proposed_clock_in
        attendance.clock_out = proposed_clock_out
        attendance.status = AttendanceSession.Status.COMPLETED

        attendance.save(
            update_fields=[
                "clock_in",
                "clock_out",
                "status",
                "updated_at",
            ]
        )

        correction.status = CorrectionRequest.Status.APPROVED

        audit_action = AuditEvent.Action.CORRECTION_APPROVED

    elif action == "REJECT":

        correction.status = CorrectionRequest.Status.REJECTED

        audit_action = AuditEvent.Action.CORRECTION_REJECTED

    else:
        raise ValidationError("Invalid correction review action.")

    correction.reviewed_by = manager
    correction.reviewed_at = timezone.now()
    correction.manager_comment = comment

    correction.save(
        update_fields=[
            "status",
            "reviewed_by",
            "reviewed_at",
            "manager_comment",
            "updated_at",
        ]
    )

    after_data = {
        "clock_in": attendance.clock_in.isoformat(),
        "clock_out": (
            attendance.clock_out.isoformat()
            if attendance.clock_out else None
        ),
        "status": attendance.status,
    }

    AuditEvent.objects.create(
        correction_request=correction,
        performed_by=manager,
        action=audit_action,
        before_data=before_data,
        after_data=after_data,
        description=comment,
    )

    return correction