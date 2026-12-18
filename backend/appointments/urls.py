from django.urls import path

from .status_views import AppointmentStatusView
from .views import (
    AppointmentCancelView,
    AppointmentListCreateView,
    AppointmentRescheduleView,
    AvailableSlotsView,
)

urlpatterns = [
    # GET /api/slots/?doctor=1&service=2&date=2026-12-12 ← ساعت‌های خالی
    path("slots/", AvailableSlotsView.as_view(), name="available-slots"),

    # GET و POST /api/appointments/ ← لیست نوبت‌ها (بر اساس نقش) و ثبت نوبت جدید
    path("appointments/", AppointmentListCreateView.as_view(), name="appointments"),

    # POST /api/appointments/5/cancel/ ← لغو نوبت شماره‌ی ۵
    # <int:pk> یعنی «یک عدد صحیح را بگیر و با اسم pk به ویو بده»
    path(
        "appointments/<int:pk>/cancel/",
        AppointmentCancelView.as_view(),
        name="appointment-cancel",
    ),

    # POST /api/appointments/5/reschedule/ ← انتقال نوبت شماره‌ی ۵ به ساعت دیگر
    path(
        "appointments/<int:pk>/reschedule/",
        AppointmentRescheduleView.as_view(),
        name="appointment-reschedule",
    ),

    # POST /api/appointments/5/status/ ← تأیید یا «انجام‌شده» (دکتر و منشی)
    path(
        "appointments/<int:pk>/status/",
        AppointmentStatusView.as_view(),
        name="appointment-status",
    ),
]