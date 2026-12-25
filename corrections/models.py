from django.conf import settings
from django.db import models
from django.db.models import Q, F

from attendance.models import AttendanceSession


class CorrectionRequest(models.Model):

    class Status(models.TextChoices):
        PENDING = "PENDING", "Pending"
        APPROVED = "APPROVED", "Approved"
        REJECTED = "REJECTED", "Rejected"

    attendance_session = models.ForeignKey(
        AttendanceSession,
        on_delete=models.PROTECT,
        related_name="correction_requests",
    )

    requested_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="submitted_corrections",
    )

    proposed_clock_in = models.DateTimeField()
    proposed_clock_out = models.DateTimeField()

    reason = models.TextField()

    status = models.CharField(
        max_length=10,
        choices=Status.choices,
        default=Status.PENDING,
    )

    reviewed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reviewed_corrections",
    )

    reviewed_at = models.DateTimeField(null=True, blank=True)

    manager_comment = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

        constraints = [
            # Only one pending correction per attendance session.
            models.UniqueConstraint(
                fields=["attendance_session"],
                condition=Q(status="PENDING"),
                name="unique_pending_correction_per_attendance",
            ),

            # Proposed clock-out must be later than clock-in.
            models.CheckConstraint(
                condition=Q(
                    proposed_clock_out__gt=F("proposed_clock_in")
                ),
                name="correction_clock_out_after_clock_in",
            ),
        ]

    def __str__(self):
        return (
            f"Correction #{self.id} - "
            f"{self.requested_by.username} - {self.status}"
        )


class AuditEvent(models.Model):

    class Action(models.TextChoices):
        CORRECTION_APPROVED = (
            "CORRECTION_APPROVED",
            "Correction Approved",
        )
        CORRECTION_REJECTED = (
            "CORRECTION_REJECTED",
            "Correction Rejected",
        )

    correction_request = models.ForeignKey(
        CorrectionRequest,
        on_delete=models.PROTECT,
        related_name="audit_events",
    )

    performed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="audit_events",
    )

    action = models.CharField(
        max_length=30,
        choices=Action.choices,
    )

    before_data = models.JSONField(null=True, blank=True)
    after_data = models.JSONField(null=True, blank=True)

    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return (
            f"{self.action} - "
            f"Correction #{self.correction_request_id}"
        )