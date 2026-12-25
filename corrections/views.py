from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import IsAuthenticated

from accounts.permissions import IsEmployee, IsManager

from .models import CorrectionRequest
from .serializers import CorrectionRequestSerializer
from . import services


class EmployeeCorrectionListCreateView(APIView):

    permission_classes = [IsAuthenticated, IsEmployee]

    def get(self, request):

        corrections = (
            CorrectionRequest.objects
            .filter(requested_by=request.user)
            .select_related("attendance_session")
        )

        serializer = CorrectionRequestSerializer(
            corrections,
            many=True,
        )

        return Response(serializer.data)

    def post(self, request):

        serializer = CorrectionRequestSerializer(
            data=request.data,
            context={"request": request},
        )

        serializer.is_valid(raise_exception=True)

        attendance = serializer.validated_data["attendance_session"]

        if attendance.clock_out is None:
            raise ValidationError(
                "You can only request corrections for completed attendance."
            )

        if CorrectionRequest.objects.filter(
            attendance_session=attendance,
            status=CorrectionRequest.Status.PENDING,
        ).exists():
            raise ValidationError(
                "A pending correction request already exists for this attendance."
            )

        try:

            with transaction.atomic():
                correction = serializer.save()

        except IntegrityError as exc:

            constraint_name = getattr(
                getattr(exc.__cause__, "diag", None),
                "constraint_name",
                None,
            )

            if constraint_name == (
                "unique_pending_correction_per_attendance"
            ):
                raise ValidationError(
                    "A pending correction request already exists for this attendance."
                )

            raise

        return Response(
            {
                "message": "Correction request submitted successfully.",
                "correction": CorrectionRequestSerializer(correction).data,
            },
            status=status.HTTP_201_CREATED,
        )


class ManagerPendingCorrectionsView(APIView):

    permission_classes = [IsAuthenticated, IsManager]

    def get(self, request):

        if request.user.team_id is None:
            return Response(
                {"detail": "You are not assigned to a team."},
                status=status.HTTP_403_FORBIDDEN,
            )

        corrections = (
            CorrectionRequest.objects
            .filter(
                requested_by__team_id=request.user.team_id,
                status=CorrectionRequest.Status.PENDING,
            )
            .select_related(
                "attendance_session",
                "requested_by",
            )
        )

        serializer = CorrectionRequestSerializer(
            corrections,
            many=True,
        )

        return Response(serializer.data)


class ManagerReviewCorrectionView(APIView):

    permission_classes = [IsAuthenticated, IsManager]

    def post(self, request, correction_id):

        action = request.data.get("action")
        comment = request.data.get("comment", "")

        # Validate manager comment
        if not isinstance(comment, str):
            raise ValidationError({
                "comment": "Comment must be a string."
            })

        comment = comment.strip()

        if len(comment) > 500:
            raise ValidationError({
                "comment": "Comment cannot exceed 500 characters."
            })

        # Validate review action
        if action not in ["APPROVE", "REJECT"]:
            raise ValidationError({
                "action": "Action must be APPROVE or REJECT."
            })

        try:

            correction = services.review_correction(
                correction_id=correction_id,
                manager=request.user,
                action=action,
                comment=comment,
            )

            serializer = CorrectionRequestSerializer(correction)

            return Response(
                {
                    "message": (
                        "Correction approved successfully."
                        if action == "APPROVE"
                        else "Correction rejected successfully."
                    ),
                    "correction": serializer.data,
                },
                status=status.HTTP_200_OK,
            )

        except DjangoValidationError as exc:
            raise ValidationError(exc.messages)