from datetime import date

from django.shortcuts import get_object_or_404
from rest_framework import generics, permissions
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from clinic.models import Doctor, Service

from .models import Appointment
from .serializers import AppointmentSerializer
from .services import get_available_slots


class AvailableSlotsView(APIView):
    """
    GET /api/slots/?doctor=1&service=2&date=2026-12-12
    ساعت‌های خالی یک دکتر را برای یک خدمت در یک روز برمی‌گرداند.
    """

    # دیدن ساعت‌های خالی اطلاعات شخصی ندارد، پس برای همه باز است
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        # پارامترهای آدرس را می‌خوانیم
        doctor_id = request.query_params.get("doctor")
        service_id = request.query_params.get("service")
        date_str = request.query_params.get("date")

        # اگر هر سه تا نباشند، درخواست ناقص است (خطای ۴۰۰)
        if not (doctor_id and service_id and date_str):
            return Response(
                {"detail": "پارامترهای doctor و service و date الزامی هستند."},
                status=400,
            )

        # تبدیل متن به عدد و تاریخ؛ اگر فرمت اشتباه باشد خطای ۴۰۰ می‌دهیم.
        # تاریخ باید میلادی و به شکل YYYY-MM-DD باشد
        try:
            doctor_id = int(doctor_id)
            service_id = int(service_id)
            day = date.fromisoformat(date_str)
        except ValueError:
            return Response(
                {"detail": "فرمت پارامترها درست نیست. مثال تاریخ: 2026-12-12"},
                status=400,
            )

        # اگر دکتر یا خدمت وجود نداشته باشد، خطای ۴۰۴ برمی‌گردد
        doctor = get_object_or_404(Doctor, pk=doctor_id)
        service = get_object_or_404(Service, pk=service_id)

        # منطق اصلی که در services.py نوشتیم
        slots = get_available_slots(doctor, service, day)

        return Response(
            {
                "date": day.isoformat(),
                "doctor": doctor.id,
                "service": service.id,
                # start: زمان کامل با منطقه‌ی زمانی (برای ثبت نوبت)
                # label: فقط ساعت (برای نمایش به کاربر)
                "slots": [
                    {"start": s.isoformat(), "label": s.strftime("%H:%M")}
                    for s in slots
                ],
            }
        )


class AppointmentListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/appointments/ ← نوبت‌های خودِ کاربر واردشده
    POST /api/appointments/ ← ثبت نوبت جدید
    دسترسی: فقط کاربر واردشده (تنظیم پیش‌فرض پروژه)
    """

    serializer_class = AppointmentSerializer

    def get_queryset(self):
        # هر کاربر فقط نوبت‌های خودش را می‌بیند، نه نوبت دیگران را
        return (
            Appointment.objects.filter(patient=self.request.user)
            .select_related("doctor__user", "service")
            .order_by("-start_at")
        )

    def create(self, request, *args, **kwargs):
        # فعلاً فقط بیمار می‌تواند نوبت بگیرد؛ منشی را بعداً جدا اضافه می‌کنیم
        if request.user.role != User.Role.PATIENT:
            raise PermissionDenied("فقط بیماران می‌توانند نوبت بگیرند.")
        return super().create(request, *args, **kwargs)