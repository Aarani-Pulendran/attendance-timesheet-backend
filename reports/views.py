import csv

from django.http import HttpResponse
from django.utils.dateparse import parse_date
from django.db.models import Prefetch

from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from rest_framework.exceptions import ValidationError

from attendance.models import AttendanceSession
from accounts.models import User
from corrections.models import CorrectionRequest

from .serializers import AttendanceReportSerializer
from .services import calculate_daily_summaries


def get_filtered_attendance(request, queryset):
    """
    Apply date and status filters to attendance records.

    Date filtering uses the attendance clock-in date.
    Overnight sessions belong to their clock-in date.
    """

    start_date = request.query_params.get("start_date")
    end_date = request.query_params.get("end_date")
    attendance_status = request.query_params.get("status")

    parsed_start = None
    parsed_end = None

    if start_date:
        parsed_start = parse_date(start_date)

        if parsed_start is None:
            raise ValidationError({
                "start_date": "Use YYYY-MM-DD format."
            })

    if end_date:
        parsed_end = parse_date(end_date)

        if parsed_end is None:
            raise ValidationError({
                "end_date": "Use YYYY-MM-DD format."
            })

    if (
        parsed_start is not None
        and parsed_end is not None
        and parsed_start > parsed_end
    ):
        raise ValidationError({
            "date": "Start date cannot be after end date."
        })

    if parsed_start is not None:
        queryset = queryset.filter(
            clock_in__date__gte=parsed_start
        )

    if parsed_end is not None:
        queryset = queryset.filter(
            clock_in__date__lte=parsed_end
        )

    if attendance_status:
        valid_statuses = AttendanceSession.Status.values

        if attendance_status not in valid_statuses:
            raise ValidationError({
                "status": "Invalid attendance status."
            })

        queryset = queryset.filter(
            status=attendance_status
        )

    return queryset.order_by("-clock_in")


def get_report_queryset(user):
    """
    Return attendance records accessible to the user.
    """

    if user.role == User.Role.EMPLOYEE:
        return AttendanceSession.objects.filter(
            employee=user
        )

    if user.role == User.Role.MANAGER:
        if not user.team_id:
            return None

        return AttendanceSession.objects.filter(
            employee__team_id=user.team_id
        )

    return None


def serialize_attendance_report(queryset):
    """
    Use the same serializer for employee history,
    manager dashboard and CSV export.
    """

    queryset = queryset.select_related(
        "employee"
    ).prefetch_related(
        "breaks",
        Prefetch(
            "correction_requests",
            queryset=CorrectionRequest.objects.only(
                "id",
                "attendance_session_id",
                "status",
                "created_at",
            ).order_by("-created_at"),
        ),
    )

    records, daily_summaries = calculate_daily_summaries(queryset)

    serializer = AttendanceReportSerializer(
        records,
        many=True,
        context={
            "daily_summaries": daily_summaries,
        },
    )

    return serializer.data


class EmployeeAttendanceHistoryView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != User.Role.EMPLOYEE:
            return Response(
                {"detail": "Employee access required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        queryset = get_report_queryset(request.user)

        queryset = get_filtered_attendance(
            request,
            queryset,
        )

        data = serialize_attendance_report(queryset)

        return Response(data)


class ManagerTeamAttendanceView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        if request.user.role != User.Role.MANAGER:
            return Response(
                {"detail": "Manager access required."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not request.user.team_id:
            return Response(
                {"detail": "You are not assigned to a team."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        queryset = get_report_queryset(request.user)

        queryset = get_filtered_attendance(
            request,
            queryset,
        )

        data = serialize_attendance_report(queryset)

        return Response(data)


class AttendanceExportView(APIView):

    permission_classes = [IsAuthenticated]

    def get(self, request):

        user = request.user

        queryset = get_report_queryset(user)

        if queryset is None:

            if user.role == User.Role.MANAGER:
                return Response(
                    {"detail": "You are not assigned to a team."},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            return Response(
                {"detail": "Access denied."},
                status=status.HTTP_403_FORBIDDEN,
            )

        queryset = get_filtered_attendance(
            request,
            queryset,
        )

        records = serialize_attendance_report(queryset)

        response = HttpResponse(
            content_type="text/csv; charset=utf-8"
        )

        response["Content-Disposition"] = (
            'attachment; filename="attendance_report.csv"'
        )

        writer = csv.writer(response)

        writer.writerow([
            "Employee",
            "Original Clock In",
            "Original Clock Out",
            "Effective Clock In",
            "Effective Clock Out",
            "Status",
            "Working Minutes",
            "Daily Working Minutes",
            "Has Incomplete Session",
            "Missing Clock Out",
            "Break Count",
            "Correction Status",
        ])

        for record in records:
            writer.writerow([
                record["employee_name"],
                record["original_clock_in"],
                record["original_clock_out"],
                record["effective_clock_in"],
                record["effective_clock_out"],
                record["status"],
                record["working_minutes"],
                record["daily_working_minutes"],
                record["has_incomplete_session"],
                record["missing_clock_out"],
                len(record["breaks"]),
                record["correction_status"],
            ])

        return response