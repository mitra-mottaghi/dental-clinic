from django.db import transaction
from django.utils import timezone
from rest_framework import serializers

from clinic.models import Doctor

from .models import Appointment
from .services import get_available_slots


class AppointmentSerializer(serializers.ModelSerializer):
    # فیلدهای فقط‌خواندنی برای نمایش بهتر: اسم دکتر و اسم خدمت
    doctor_name = serializers.SerializerMethodField()
    service_name = serializers.CharField(source="service.name", read_only=True)

    class Meta:
        model = Appointment
        fields = (
            "id", "doctor", "doctor_name", "service", "service_name",
            "start_at", "end_at", "status",
        )
        # کلاینت فقط doctor و service و start_at را می‌فرستد.
        # پایان نوبت را مدل حساب می‌کند و وضعیت را خودمان تعیین می‌کنیم
        read_only_fields = ("end_at", "status")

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
        # چک اول: برای اینکه کاربر پیام خطای واضح بگیرد
        self._check_slot_is_free(attrs["doctor"], attrs["service"], attrs["start_at"])
        return attrs

    def create(self, validated_data):
        doctor = validated_data["doctor"]
        service = validated_data["service"]
        start_at = validated_data["start_at"]

        # فرض کن دو نفر هم‌زمان یک ساعت را انتخاب کنند. هر دو چک اول را رد می‌کنند.
        # برای همین همه‌چیز را توی یک تراکنش می‌گذاریم و ردیف دکتر را قفل می‌کنیم
        # تا درخواست دوم صبر کند و بعد از ثبت اولی، چک دوباره‌اش رد شود.
        # (روی SQLite قفل اثری ندارد ولی روی PostgreSQL که بعداً می‌گذاریم کار می‌کند)
        with transaction.atomic():
            Doctor.objects.select_for_update().get(pk=doctor.pk)

            # چک دوم: این بار داخل قفل
            self._check_slot_is_free(doctor, service, start_at)

            # بیمار همیشه کاربری است که توکن را فرستاده، نه چیزی که کلاینت بگوید
            return Appointment.objects.create(
                patient=self.context["request"].user, **validated_data
            )

class RescheduleSerializer(serializers.Serializer):
    # بدنه‌ی درخواست «تغییر نوبت»: فقط ساعت شروع جدید
    # DateTimeField رشته‌ی ISO مثل 2026-12-20T09:00:00+03:30 را به datetime تبدیل می‌کند
    start_at = serializers.DateTimeField()
