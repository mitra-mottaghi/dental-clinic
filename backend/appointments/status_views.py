from django.shortcuts import get_object_or_404
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import extend_schema
from rest_framework.response import Response
from rest_framework.views import APIView

from accounts.models import User
from accounts.permissions import IsDoctorOrReceptionist

from .models import Appointment
from .serializers import AppointmentSerializer, StatusSerializer
from .services import change_status


class AppointmentStatusView(APIView):
    """POST /api/appointments/<id>/status/ ← تأیید نوبت یا ثبت «انجام‌شده»"""

    # فقط دکتر، منشی و مدیر؛ بیمار ۴۰۳ می‌گیرد و کاربر واردنشده ۴۰۱
    permission_classes = [IsDoctorOrReceptionist]

    @extend_schema(
        summary="تغییر وضعیت نوبت (دکتر و منشی)",
        description=(
            "وضعیت نوبت را یک قدم جلو می‌برد: در انتظار ← تأییدشده ← انجام‌شده. "
            "«انجام‌شده» فقط برای نوبتی ممکن است که زمان شروعش رسیده باشد. "
            "دکتر فقط نوبت‌های خودش را تغییر می‌دهد؛ منشی و مدیر هر نوبتی را. "
            "برای لغو از آدرس cancel استفاده کنید."
        ),
        request=StatusSerializer,
        responses={200: AppointmentSerializer, 400: OpenApiTypes.OBJECT, 404: OpenApiTypes.OBJECT},
    )
    def post(self, request, pk):
        user = request.user

        # دکتر فقط نوبت خودش را می‌بیند؛ نوبت بقیه ۴۰۴ می‌دهد تا وجودش لو نرود
        if user.role == User.Role.DOCTOR:
            appointment = get_object_or_404(Appointment, pk=pk, doctor__user=user)
        else:
            # منشی و مدیر: هر نوبتی
            appointment = get_object_or_404(Appointment, pk=pk)

        # اعتبارسنجی بدنه‌ی درخواست: status باید confirmed یا completed باشد
        serializer = StatusSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        # قانون‌های تغییر وضعیت (مسیر مجاز و زمان شروع) داخل این تابع چک می‌شوند
        appointment = change_status(appointment, serializer.validated_data["status"])
        return Response(AppointmentSerializer(appointment).data)