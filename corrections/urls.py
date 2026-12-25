from django.urls import path

from .views import (
    EmployeeCorrectionListCreateView,
    ManagerPendingCorrectionsView,
    ManagerReviewCorrectionView,
)

urlpatterns = [

    path(
        "employee/",
        EmployeeCorrectionListCreateView.as_view(),
        name="employee-corrections",
    ),

    path(
        "manager/pending/",
        ManagerPendingCorrectionsView.as_view(),
        name="manager-pending-corrections",
    ),

    path(
        "manager/<int:correction_id>/review/",
        ManagerReviewCorrectionView.as_view(),
        name="manager-review-correction",
    ),
]