from django.contrib import admin
from django.urls import path, include

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)

urlpatterns = [
    path("admin/", admin.site.urls),

    # Authentication
    path(
        "api/auth/login/",
        TokenObtainPairView.as_view(),
        name="token-obtain-pair",
    ),
    path(
        "api/auth/refresh/",
        TokenRefreshView.as_view(),
        name="token-refresh",
    ),

    # Attendance
    path(
        "api/attendance/",
        include("attendance.urls"),
    ),

    # Reports
    path(
        "api/reports/",
        include("reports.urls"),
    ),

    path(
    "api/corrections/",
    include("corrections.urls"),
),
]

