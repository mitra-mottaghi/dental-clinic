from datetime import date, datetime, time, timedelta

from django.shortcuts import get_object_or_404
from django.utils import timezone

# ابزارهای drf-spectacular برای نوشتن مستندات Swagger
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import (
    OpenApiParameter,
    extend_schema,
    extend_schema_view,
    inline_serializer,
)
from rest_framework import generics, permissions, serializers
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from clinic.models import Doctor, Service

from .models import Appointment
from .serializers import AppointmentSerializer, RescheduleSerializer
from .services import cancel_appointment, get_available_slots, reschedule_appointment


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
            "ساعت‌های رزروشده، ساعت‌های گذشته و خارج از ساعت کاری "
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
        summary="لیست نوبت‌ها",
        description=(
            "بیمار: فقط نوبت‌های خودش (جدید به قدیم). "
            "دکتر: فقط نوبت‌های خودش (برنامه‌ی روز، قدیم به جدید). "
            "منشی و مدیر: همه‌ی نوبت‌ها."
        ),
        parameters=[
            OpenApiParameter(
                "date", OpenApiTypes.DATE, OpenApiParameter.QUERY,
                required=False, description="فقط نوبت‌های همین روز (میلادی، YYYY-MM-DD)",
            ),
            OpenApiParameter(
                "status", OpenApiTypes.STR, OpenApiParameter.QUERY, required=False,
                description="pending، confirmed، cancelled یا completed",
            ),
            OpenApiParameter(
                "patient", OpenApiTypes.INT, OpenApiParameter.QUERY, required=False,
                description="شناسه‌ی بیمار (فقط دکتر و منشی)",
            ),
            OpenApiParameter(
                "doctor", OpenApiTypes.INT, OpenApiParameter.QUERY, required=False,
                description="شناسه‌ی دکتر (فقط منشی و مدیر)",
            ),
        ],
    ),
    post=extend_schema(
        summary="ثبت نوبت جدید",
        description=(
            "بیمار برای خودش نوبت می‌گیرد (وضعیت: در انتظار). "
            "منشی باید patient (شناسه‌ی بیمار) را بفرستد و نوبت مستقیم تأییدشده ثبت می‌شود. "
            "start_at باید دقیقاً یکی از ساعت‌های برگشتی /api/slots/ باشد. "
            "اگر ساعت پر، گذشته یا خارج از ساعت کاری باشد، خطای ۴۰۰ برمی‌گردد. "
            "دکتر نمی‌تواند نوبت ثبت کند (۴۰۳)."
        ),
    ),
)
class AppointmentListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/appointments/ ← لیست نوبت‌ها (بر اساس نقش کاربر)
    POST /api/appointments/ ← ثبت نوبت جدید
    دسترسی: فقط کاربر واردشده (تنظیم پیش‌فرض پروژه)
    """

    serializer_class = AppointmentSerializer

    def get_queryset(self):
        # موقع ساخت مستندات Swagger درخواست واقعی نداریم، پس خالی برمی‌گردانیم
        if getattr(self, "swagger_fake_view", False):
            return Appointment.objects.none()

        user = self.request.user
        params = self.request.query_params
        is_staff_role = user.role in (User.Role.RECEPTIONIST, User.Role.ADMIN)

        # select_related: برای سرعت، اطلاعات بیمار و دکتر و خدمت را یکجا می‌گیرد
        queryset = Appointment.objects.select_related(
            "patient", "doctor__user", "service"
        )

        # هر نقش فقط نوبت‌های مربوط به خودش را می‌بیند
        if user.role == User.Role.PATIENT:
            queryset = queryset.filter(patient=user)
        elif user.role == User.Role.DOCTOR:
            queryset = queryset.filter(doctor__user=user)
        # منشی و مدیر: همه‌ی نوبت‌ها (بدون فیلتر)

        # فیلتر تاریخ: نوبت‌هایی که شروعشان توی همان روز (به وقت تهران) است
        date_str = params.get("date")
        if date_str:
            try:
                day = date.fromisoformat(date_str)
            except ValueError:
                raise ValidationError({"date": "فرمت تاریخ درست نیست. مثال: 2026-12-20"})
            tz = timezone.get_current_timezone()
            day_start = timezone.make_aware(datetime.combine(day, time.min), tz)
            queryset = queryset.filter(
                start_at__gte=day_start, start_at__lt=day_start + timedelta(days=1)
            )

        # فیلتر وضعیت
        status_value = params.get("status")
        if status_value:
            queryset = queryset.filter(status=status_value)

        # فیلتر بیمار: بیمار نیازی ندارد (فقط نوبت‌های خودش را می‌بیند)
        patient_id = params.get("patient")
        if patient_id and user.role != User.Role.PATIENT:
            if not patient_id.isdigit():
                raise ValidationError({"patient": "شناسه‌ی بیمار باید عدد باشد."})
            queryset = queryset.filter(patient_id=int(patient_id))

        # فیلتر دکتر: فقط منشی و مدیر
        doctor_id = params.get("doctor")
        if doctor_id and is_staff_role:
            if not doctor_id.isdigit():
                raise ValidationError({"doctor": "شناسه‌ی دکتر باید عدد باشد."})
            queryset = queryset.filter(doctor_id=int(doctor_id))

        # بیمار: جدید به قدیم. دکتر و منشی: قدیم به جدید (مثل برنامه‌ی روز)
        if user.role == User.Role.PATIENT:
            return queryset.order_by("-start_at")
        return queryset.order_by("start_at")

    def create(self, request, *args, **kwargs):
        # بیمار و منشی (و مدیر) می‌توانند نوبت ثبت کنند؛ دکتر نه
        allowed = (User.Role.PATIENT, User.Role.RECEPTIONIST, User.Role.ADMIN)
        if request.user.role not in allowed:
            raise PermissionDenied("فقط بیماران و منشی می‌توانند نوبت ثبت کنند.")
        return super().create(request, *args, **kwargs)


def _get_modifiable_appointment(request, pk):
    """
    نوبتی که کاربر اجازه‌ی لغو یا تغییرش را دارد پیدا می‌کند.
    خروجی: (نوبت، ignore_deadline) که ignore_deadline برای منشی و مدیر True است.
    """
    user = request.user

    # بیمار: فقط نوبت خودش (نوبت دیگران ۴۰۴ می‌دهد تا وجودش لو نرود) و با مهلت ۲ ساعته
    if user.role == User.Role.PATIENT:
        return get_object_or_404(Appointment, pk=pk, patient=user), False

    # منشی و مدیر: هر نوبتی، بدون محدودیت مهلت
    if user.role in (User.Role.RECEPTIONIST, User.Role.ADMIN):
        return get_object_or_404(Appointment, pk=pk), True

    # دکتر: فعلاً اجازه‌ی لغو یا تغییر ندارد
    raise PermissionDenied("فقط بیمار و منشی می‌توانند نوبت را لغو یا جابه‌جا کنند.")


class AppointmentCancelView(APIView):
    """POST /api/appointments/<id>/cancel/ ← لغو نوبت"""

    # دسترسی: فقط کاربر واردشده (تنظیم پیش‌فرض پروژه)

    @extend_schema(
        summary="لغو نوبت",
        description=(
            "بیمار نوبت خودش را لغو می‌کند، فقط تا ۲ ساعت قبل از شروع. "
            "منشی و مدیر هر نوبتی را بدون محدودیت مهلت لغو می‌کنند. "
            "فقط نوبت‌های در انتظار یا تأییدشده قابل لغو هستند. دکتر اجازه ندارد (۴۰۳)."
        ),
        request=None,
        responses={200: AppointmentSerializer, 400: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
    )
    def post(self, request, pk):
        appointment, ignore_deadline = _get_modifiable_appointment(request, pk)

        # قانون‌های لغو (وضعیت و مهلت) داخل این تابع چک می‌شوند
        appointment = cancel_appointment(appointment, ignore_deadline)
        return Response(AppointmentSerializer(appointment).data)


class AppointmentRescheduleView(APIView):
    """POST /api/appointments/<id>/reschedule/ ← انتقال نوبت به ساعت دیگر"""

    @extend_schema(
        summary="تغییر ساعت نوبت",
        description=(
            "نوبت را به یک ساعت خالی دیگر (همان دکتر و همان خدمت) منتقل می‌کند. "
            "start_at باید یکی از ساعت‌های برگشتی /api/slots/ باشد. "
            "بیمار فقط تا ۲ ساعت قبل از شروع نوبت فعلی؛ منشی و مدیر بدون محدودیت مهلت."
        ),
        request=RescheduleSerializer,
        responses={200: AppointmentSerializer, 400: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
    )
    def post(self, request, pk):
        appointment, ignore_deadline = _get_modifiable_appointment(request, pk)

        # اعتبارسنجی بدنه‌ی درخواست: باید start_at معتبر باشد
        serializer = RescheduleSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # قانون‌های تغییر (مهلت، ساعت خالی، تداخل) داخل این تابع چک می‌شوند
        appointment = reschedule_appointment(
            appointment, serializer.validated_data["start_at"], ignore_deadline
        )
        return Response(AppointmentSerializer(appointment).data)