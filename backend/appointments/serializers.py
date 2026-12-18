from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from accounts.models import User
from clinic.models import Doctor

from .models import Appointment
from .services import get_available_slots


class AppointmentSerializer(serializers.ModelSerializer):
    # بیمار: اختیاری است. بیمار لازم نیست بفرستد (خودش است)؛ منشی باید بفرستد.
    # فقط کاربرانی که نقششان بیمار است قابل انتخاب‌اند
    patient = serializers.PrimaryKeyRelatedField(
        queryset=User.objects.filter(role=User.Role.PATIENT),
        required=False,
    )

    # فیلدهای فقط‌خواندنی برای نمایش بهتر: اسم بیمار، اسم دکتر و اسم خدمت
    patient_name = serializers.SerializerMethodField()
    doctor_name = serializers.SerializerMethodField()
    service_name = serializers.CharField(source="service.name", read_only=True)

    class Meta:
        model = Appointment
        fields = (
            "id", "patient", "patient_name", "doctor", "doctor_name",
            "service", "service_name", "start_at", "end_at", "status",
        )
        # پایان نوبت را مدل حساب می‌کند و وضعیت را خودمان تعیین می‌کنیم
        read_only_fields = ("end_at", "status")

    def get_patient_name(self, obj):
        return obj.patient.get_full_name() or obj.patient.username

    def get_doctor_name(self, obj):
        return obj.doctor.user.get_full_name() or obj.doctor.user.username

    def _check_slot_is_free(self, doctor, service, start_at):
        # روزی که نوبت در آن می‌افتد، به وقت تهران
        day = timezone.localtime(start_at).date()
        # ساعت درخواستی باید دقیقاً یکی از ساعت‌های خالی باشد
        if start_at not in get_available_slots(doctor, service, day):
            raise serializers.ValidationError(
                "این ساعت برای این دکتر و خدمت در دسترس نیست."
            )

    def validate(self, attrs):
        user = self.context["request"].user

        if user.role == User.Role.PATIENT:
            # بیمار فقط برای خودش می‌تواند نوبت بگیرد
            chosen = attrs.get("patient")
            if chosen is not None and chosen != user:
                raise serializers.ValidationError(
                    {"patient": "شما فقط برای خودتان می‌توانید نوبت بگیرید."}
                )
            attrs["patient"] = user
        else:
            # منشی (یا مدیر) حتماً باید بگوید نوبت برای کدام بیمار است
            if attrs.get("patient") is None:
                raise serializers.ValidationError(
                    {"patient": "برای ثبت نوبت باید بیمار مشخص شود."}
                )

        # چک اول: برای اینکه کاربر پیام خطای واضح بگیرد
        self._check_slot_is_free(attrs["doctor"], attrs["service"], attrs["start_at"])
        return attrs

    def create(self, validated_data):
        user = self.context["request"].user
        doctor = validated_data["doctor"]
        service = validated_data["service"]
        start_at = validated_data["start_at"]

        # بیمار را (که در validate تعیین شد) جدا می‌کنیم تا دوبار پاس داده نشود
        patient = validated_data.pop("patient")

        # نوبتی که منشی ثبت می‌کند (مثلاً تلفنی) همان لحظه قطعی است؛
        # نوبت خودِ بیمار تا تأیید کلینیک «در انتظار» می‌ماند
        status = (
            Appointment.Status.PENDING
            if user.role == User.Role.PATIENT
            else Appointment.Status.CONFIRMED
        )

        # فرض کن دو نفر هم‌زمان یک ساعت را انتخاب کنند. هر دو چک اول را رد می‌کنند.
        # برای همین همه‌چیز را توی یک تراکنش می‌گذاریم و ردیف دکتر را قفل می‌کنیم
        # تا درخواست دوم صبر کند و بعد از ثبت اولی، چک دوباره‌اش رد شود.
        # (روی SQLite قفل اثری ندارد ولی روی PostgreSQL کار می‌کند)
        with transaction.atomic():
            Doctor.objects.select_for_update().get(pk=doctor.pk)

            # چک دوم: این بار داخل قفل
            self._check_slot_is_free(doctor, service, start_at)

            return Appointment.objects.create(
                patient=patient, status=status, **validated_data
            )


class RescheduleSerializer(serializers.Serializer):
    # بدنه‌ی درخواست «تغییر نوبت»: فقط ساعت شروع جدید
    # DateTimeField رشته‌ی ISO مثل 2026-12-20T09:00:00+03:30 را به datetime تبدیل می‌کند
    start_at = serializers.DateTimeField()


class StatusSerializer(serializers.Serializer):
    # بدنه‌ی درخواست «تغییر وضعیت»: فقط یکی از این دو مقدار مجاز است.
    # لغو از آدرس جدا (cancel) انجام می‌شود، پس اینجا نیست
    status = serializers.ChoiceField(
        choices=[
            (Appointment.Status.CONFIRMED, "تأیید"),
            (Appointment.Status.COMPLETED, "انجام شد"),
        ]
    )