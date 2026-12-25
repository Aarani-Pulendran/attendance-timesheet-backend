from django.urls import path

from .views import (
    EmployeeAttendanceHistoryView,
    ManagerTeamAttendanceView,
    AttendanceExportView,
)

urlpatterns = [
    path(
        "employee/history/",
        EmployeeAttendanceHistoryView.as_view(),
        name="employee-attendance-history",
    ),
    path(
        "manager/team/",
        ManagerTeamAttendanceView.as_view(),
        name="manager-team-attendance",
    ),
    path(
        "export/",
        AttendanceExportView.as_view(),
        name="attendance-export",
    ),
]