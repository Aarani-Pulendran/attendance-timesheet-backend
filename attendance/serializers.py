from rest_framework import serializers

from .models import AttendanceSession, Break
from .services import calculate_working_minutes


class BreakSerializer(serializers.ModelSerializer):

    class Meta:
        model = Break
        fields = [
            "id",
            "break_start",
            "break_end",
            "created_at",
        ]
        read_only_fields = fields


class AttendanceSessionSerializer(serializers.ModelSerializer):

    employee_name = serializers.CharField(
        source="employee.get_full_name",
        read_only=True,
    )

    breaks = BreakSerializer(many=True, read_only=True)

    working_minutes = serializers.SerializerMethodField()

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
            "created_at",
            "updated_at",
        ]
        read_only_fields = fields

    def get_working_minutes(self, obj):
        return calculate_working_minutes(obj)