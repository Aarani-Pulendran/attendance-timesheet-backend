from rest_framework import serializers

from attendance.models import AttendanceSession
from .services import calculate_working_minutes


class AttendanceReportSerializer(serializers.ModelSerializer):

    employee_name = serializers.CharField(
        source="employee.get_full_name",
        read_only=True,
    )

    working_minutes = serializers.SerializerMethodField()

    breaks = serializers.SerializerMethodField()

    missing_clock_out = serializers.SerializerMethodField()

    class Meta:
        model = AttendanceSession

        fields = [
            "id",
            "employee",
            "employee_name",
            "clock_in",
            "clock_out",
            "status",
            "working_minutes",
            "breaks",
            "missing_clock_out",
        ]

    def get_working_minutes(self, obj):
        return calculate_working_minutes(obj)

    def get_breaks(self, obj):
        return [
            {
                "break_start": break_record.break_start,
                "break_end": break_record.break_end,
            }
            for break_record in obj.breaks.all()
        ]

    def get_missing_clock_out(self, obj):
        return obj.clock_out is None