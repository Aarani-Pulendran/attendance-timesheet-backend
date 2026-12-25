from django.core.exceptions import ValidationError as DjangoValidationError

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsEmployee

from . import services
from .serializers import (
    AttendanceSessionSerializer,
    BreakSerializer,
)


def handle_service_error(exc):
    """
    Convert Django validation errors into DRF validation errors.
    """
    raise ValidationError(exc.messages)


class ClockInView(APIView):

    permission_classes = [IsAuthenticated, IsEmployee]

    def post(self, request):

        try:
            attendance = services.clock_in(request.user)

            serializer = AttendanceSessionSerializer(attendance)

            return Response(
                {
                    "message": "Clock-in successful.",
                    "attendance": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        except DjangoValidationError as exc:
            handle_service_error(exc)


class ClockOutView(APIView):

    permission_classes = [IsAuthenticated, IsEmployee]

    def post(self, request):

        try:
            attendance = services.clock_out(request.user)

            serializer = AttendanceSessionSerializer(attendance)

            return Response(
                {
                    "message": "Clock-out successful.",
                    "attendance": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        except DjangoValidationError as exc:
            handle_service_error(exc)


class BreakStartView(APIView):

    permission_classes = [IsAuthenticated, IsEmployee]

    def post(self, request):

        try:
            break_record = services.break_start(request.user)

            serializer = BreakSerializer(break_record)

            return Response(
                {
                    "message": "Break started successfully.",
                    "break": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )

        except DjangoValidationError as exc:
            handle_service_error(exc)


class BreakEndView(APIView):

    permission_classes = [IsAuthenticated, IsEmployee]

    def post(self, request):

        try:
            break_record = services.break_end(request.user)

            serializer = BreakSerializer(break_record)

            return Response(
                {
                    "message": "Break ended successfully.",
                    "break": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        except DjangoValidationError as exc:
            handle_service_error(exc)