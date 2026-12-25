from django.urls import path

from .views import (
    ClockInView,
    ClockOutView,
    BreakStartView,
    BreakEndView,
)

urlpatterns = [
    path(
        "clock-in/",
        ClockInView.as_view(),
        name="clock-in",
    ),
    path(
        "clock-out/",
        ClockOutView.as_view(),
        name="clock-out",
    ),
    path(
        "break-start/",
        BreakStartView.as_view(),
        name="break-start",
    ),
    path(
        "break-end/",
        BreakEndView.as_view(),
        name="break-end",
    ),
]