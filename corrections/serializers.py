from rest_framework import serializers

from .models import CorrectionRequest, AuditEvent


class CorrectionRequestSerializer(serializers.ModelSerializer):

    employee_name = serializers.CharField(
        source="requested_by.get_full_name",
        read_only=True,
    )

    attendance_id = serializers.IntegerField(
        source="attendance_session.id",
        read_only=True,
    )

    original_clock_in = serializers.DateTimeField(
        source="attendance_session.original_clock_in",
        read_only=True,
    )

    original_clock_out = serializers.DateTimeField(
        source="attendance_session.original_clock_out",
        read_only=True,
    )

    class Meta:
        model = CorrectionRequest

        fields = [
            "id",
            "attendance_session",
            "attendance_id",
            "requested_by",
            "employee_name",
            "original_clock_in",
            "original_clock_out",
            "proposed_clock_in",
            "proposed_clock_out",
            "reason",
            "status",
            "reviewed_by",
            "reviewed_at",
            "manager_comment",
            "created_at",
            "updated_at",
        ]

        read_only_fields = [
            "id",
            "requested_by",
            "original_clock_in",
            "original_clock_out",
            "status",
            "reviewed_by",
            "reviewed_at",
            "manager_comment",
            "created_at",
            "updated_at",
        ]

    def validate(self, attrs):

        attendance = attrs["attendance_session"]

        request = self.context.get("request")

        if attendance.employee_id != request.user.id:
            raise serializers.ValidationError(
                "You can only request corrections for your own attendance."
            )

        proposed_clock_in = attrs["proposed_clock_in"]
        proposed_clock_out = attrs["proposed_clock_out"]

        if proposed_clock_out <= proposed_clock_in:
            raise serializers.ValidationError({
                "proposed_clock_out": (
                    "Clock-out must be later than clock-in."
                )
            })

        if not attrs.get("reason", "").strip():
            raise serializers.ValidationError({
                "reason": "A correction reason is required."
            })

        return attrs

    def create(self, validated_data):

        request = self.context["request"]

        validated_data["requested_by"] = request.user

        return super().create(validated_data)


class AuditEventSerializer(serializers.ModelSerializer):

    performed_by_name = serializers.CharField(
        source="performed_by.username",
        read_only=True,
    )

    class Meta:
        model = AuditEvent

        fields = [
            "id",
            "correction_request",
            "performed_by",
            "performed_by_name",
            "action",
            "before_data",
            "after_data",
            "description",
            "created_at",
        ]

        read_only_fields = fields