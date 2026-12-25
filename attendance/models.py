from django.conf import settings
from django.db import models
from django.db.models import Q, F


class AttendanceSession(models.Model):

    class Status(models.TextChoices):
        IN_PROGRESS = "IN_PROGRESS", "In Progress"
        COMPLETED = "COMPLETED", "Completed"
        INCOMPLETE = "INCOMPLETE", "Incomplete"

    employee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="attendance_sessions",
    )

    clock_in = models.DateTimeField()
    clock_out = models.DateTimeField(null=True, blank=True)

    # Preserve the first recorded timestamps when a correction is approved.
    original_clock_in = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
    )

    original_clock_out = models.DateTimeField(
        null=True,
        blank=True,
        editable=False,
    )

    status = models.CharField(
        max_length=15,
        choices=Status.choices,
        default=Status.IN_PROGRESS,
    )

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-clock_in"]

        constraints = [
            models.UniqueConstraint(
                fields=["employee"],
                condition=Q(clock_out__isnull=True),
                name="unique_open_attendance_per_employee",
            ),

            models.CheckConstraint(
                condition=(
                    Q(clock_out__isnull=True)
                    | Q(clock_out__gt=F("clock_in"))
                ),
                name="attendance_clock_out_after_clock_in",
            ),
        ]

    def __str__(self):
        return f"{self.employee.username} - {self.clock_in}"


class Break(models.Model):

    attendance_session = models.ForeignKey(
        AttendanceSession,
        on_delete=models.CASCADE,
        related_name="breaks",
    )

    break_start = models.DateTimeField()
    break_end = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["break_start"]

        constraints = [
            models.UniqueConstraint(
                fields=["attendance_session"],
                condition=Q(break_end__isnull=True),
                name="unique_open_break_per_session",
            ),

            models.CheckConstraint(
                condition=(
                    Q(break_end__isnull=True)
                    | Q(break_end__gt=F("break_start"))
                ),
                name="break_end_after_break_start",
            ),
        ]

    def __str__(self):
        return f"Break - {self.attendance_session.employee.username}"