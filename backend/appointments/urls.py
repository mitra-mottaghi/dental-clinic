from django.urls import path

from .views import AppointmentListCreateView, AvailableSlotsView

urlpatterns = [
    # GET /api/slots/?doctor=1&service=2&date=2026-12-12 ← ساعت‌های خالی
    path("slots/", AvailableSlotsView.as_view(), name="available-slots"),

    # GET و POST /api/appointments/ ← نوبت‌های من و ثبت نوبت جدید
    path("appointments/", AppointmentListCreateView.as_view(), name="appointments"),
]