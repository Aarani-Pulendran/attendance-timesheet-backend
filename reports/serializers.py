from django.utils import timezone
from rest_framework import serializers

from attendance.models import AttendanceSession, Break
from .services import calculate_working_minutes


class ReportBreakSerializer(serializers.ModelSerializer):

    class Meta:
        model = Break
        fields = [
            "break_start",
            "break_end",
        ]
        read_only_fields = fields


class AttendanceReportSerializer(serializers.ModelSerializer):

    employee_name = serializers.CharField(
        source="employee.get_full_name",
        read_only=True,
    )

    effective_clock_in = serializers.DateTimeField(
        source="clock_in",
        read_only=True,
    )

    effective_clock_out = serializers.DateTimeField(
        source="clock_out",
        read_only=True,
    )

    working_minutes = serializers.SerializerMethodField()
    daily_working_minutes = serializers.SerializerMethodField()
    has_incomplete_session = serializers.SerializerMethodField()

    breaks = ReportBreakSerializer(
        many=True,
        read_only=True,
    )

    missing_clock_out = serializers.SerializerMethodField()
    correction_status = serializers.SerializerMethodField()

    class Meta:
        model = AttendanceSession
        fields = [
            "id",
            "employee",
            "employee_name",
            "original_clock_in",
            "original_clock_out",
            "effective_clock_in",
            "effective_clock_out",
            "clock_in",
            "clock_out",
            "status",
            "working_minutes",
            "daily_working_minutes",
            "has_incomplete_session",
            "breaks",
            "missing_clock_out",
            "correction_status",
        ]

    def get_working_minutes(self, obj):
        return calculate_working_minutes(obj)

    def get_daily_working_minutes(self, obj):
        summaries = self.context.get("daily_summaries", {})

        key = (
            obj.employee_id,
            timezone.localtime(obj.clock_in).date(),
        )

        summary = summaries.get(key)

        if summary is None:
            return None

        return summary["daily_working_minutes"]

    def get_has_incomplete_session(self, obj):
        summaries = self.context.get("daily_summaries", {})

        key = (
            obj.employee_id,
            timezone.localtime(obj.clock_in).date(),
        )

        summary = summaries.get(key)

        if summary is None:
            return False

        return summary["has_incomplete_session"]

    def get_missing_clock_out(self, obj):
        return obj.clock_out is None

    def get_correction_status(self, obj):
        correction_requests = list(
            obj.correction_requests.all()
        )

        if not correction_requests:
            return None

        return correction_requests[0].status