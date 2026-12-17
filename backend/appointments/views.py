from datetime import date

from django.shortcuts import get_object_or_404

# ابزارهای drf-spectacular برای نوشتن مستندات:
# extend_schema: توضیح، پارامتر و نمونه‌ی جواب یک آدرس را مشخص می‌کند
# extend_schema_view: همین کار را برای چند متد (GET و POST) یک ویو انجام می‌دهد
# inline_serializer: شکل JSON جواب را توصیف می‌کند، بدون ساختن کلاس جدا
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework import generics, permissions, serializers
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

    # این دکوراتور فقط مستندات Swagger را می‌سازد و روی رفتار ویو اثری ندارد
    @extend_schema(
        summary="ساعت‌های خالی یک دکتر",
        description=(
            "ساعت‌های شروع خالی یک دکتر را برای یک خدمت در یک روز برمی‌گرداند. "
            "ساعت‌های رزروشده، نوبت‌های لغوشده‌نشده، ساعت‌های گذشته و خارج از ساعت کاری "
            "حذف می‌شوند. تاریخ باید میلادی باشد. مقدار start را موقع ثبت نوبت "
            "به‌عنوان start_at بفرستید."
        ),
        parameters=[
            OpenApiParameter(
                "doctor", OpenApiTypes.INT, OpenApiParameter.QUERY,
                required=True, description="شناسه‌ی دکتر (از /api/doctors/)",
            ),
            OpenApiParameter(
                "service", OpenApiTypes.INT, OpenApiParameter.QUERY,
                required=True, description="شناسه‌ی خدمت (از /api/services/)",
            ),
            OpenApiParameter(
                "date", OpenApiTypes.DATE, OpenApiParameter.QUERY,
                required=True, description="تاریخ میلادی به شکل YYYY-MM-DD",
            ),
        ],
        # شکل JSON جواب موفق
        responses={
            200: inline_serializer(
                name="AvailableSlotsResponse",
                fields={
                    "date": serializers.DateField(),
                    "doctor": serializers.IntegerField(),
                    "service": serializers.IntegerField(),
                    "slots": inline_serializer(
                        name="Slot",
                        many=True,
                        fields={
                            "start": serializers.DateTimeField(),
                            "label": serializers.CharField(),
                        },
                    ),
                },
            ),
            400: OpenApiTypes.OBJECT,
            404: OpenApiTypes.OBJECT,
        },
    )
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


# مستندات دو متد این ویو را جدا می‌نویسیم: get برای لیست و post برای ثبت
@extend_schema_view(
    get=extend_schema(
        summary="نوبت‌های من",
        description="فهرست نوبت‌های کاربر واردشده، از جدید به قدیم. هر کاربر فقط نوبت‌های خودش را می‌بیند.",
    ),
    post=extend_schema(
        summary="ثبت نوبت جدید",
        description=(
            "فقط بیمار می‌تواند نوبت بگیرد. start_at باید دقیقاً یکی از ساعت‌های "
            "برگشتی /api/slots/ باشد. اگر ساعت پر، گذشته یا خارج از ساعت کاری باشد، "
            "خطای ۴۰۰ برمی‌گردد. کاربر غیر بیمار خطای ۴۰۳ می‌گیرد."
        ),
    ),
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