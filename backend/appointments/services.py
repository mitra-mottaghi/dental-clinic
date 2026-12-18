from datetime import datetime, time, timedelta

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import ValidationError

from clinic.models import Doctor

from .models import Appointment

# فاصله‌ی شروع نوبت‌ها: هر ۳۰ دقیقه یک ساعت شروع پیشنهاد می‌شود
SLOT_STEP_MINUTES = 30

# مهلت لغو یا تغییر برای بیمار: نوبت فقط تا این‌قدر قبل از شروعش قابل تغییر است
MODIFY_DEADLINE = timedelta(hours=2)


class BookingError(ValidationError):
    """
    خطای قانون‌های رزرو (مثلاً مهلت گذشته یا ساعت پر).
    چون از ValidationError ی DRF ارث می‌برد، خودش به پاسخ ۴۰۰ تبدیل می‌شود
    و لازم نیست توی ویوها try/except بنویسیم.
    """


def get_available_slots(doctor, service, day, exclude_appointment_id=None):
    """
    ساعت‌های شروع خالی یک دکتر را برای یک خدمت در یک روز برمی‌گرداند.
    doctor: شیء Doctor
    service: شیء Service
    day: یک تاریخ (datetime.date)
    exclude_appointment_id: نوبتی که باید نادیده گرفته شود. موقع «تغییر نوبت»
        نوبت فعلیِ خود بیمار نباید جا را اشغال‌شده نشان بدهد.
    خروجی: لیستی از datetime ها (با منطقه‌ی زمانی تهران)
    """
    # اگر دکتر یا خدمت غیرفعال است، یا دکتر این خدمت را انجام نمی‌دهد، چیزی برنمی‌گردانیم
    if not doctor.is_active or not service.is_active:
        return []
    if not doctor.services.filter(pk=service.pk).exists():
        return []

    # ساعت کاری دکتر در همین روز هفته (دوشنبه=0 ... یکشنبه=6)
    windows = doctor.working_hours.filter(weekday=day.weekday())
    if not windows:
        return []

    tz = timezone.get_current_timezone()
    duration = timedelta(minutes=service.duration_minutes)
    step = timedelta(minutes=SLOT_STEP_MINUTES)

    # شروع و پایان همین روز (نیمه‌شب تا نیمه‌شب)
    day_start = timezone.make_aware(datetime.combine(day, time.min), tz)
    day_end = day_start + timedelta(days=1)

    # نوبت‌های فعال دکتر در این روز؛ نوبت‌های لغو شده جا را اشغال نمی‌کنند.
    booked_qs = Appointment.objects.filter(
        doctor=doctor,
        start_at__lt=day_end,
        end_at__gt=day_start,
    ).exclude(status=Appointment.Status.CANCELLED)

    # اگر نوبتی را برای نادیده گرفتن گفته باشند، آن را هم کنار می‌گذاریم
    if exclude_appointment_id is not None:
        booked_qs = booked_qs.exclude(pk=exclude_appointment_id)

    booked = list(booked_qs.values_list("start_at", "end_at"))

    now = timezone.now()
    slots = []

    for window in windows:
        cursor = timezone.make_aware(datetime.combine(day, window.start_time), tz)
        window_end = timezone.make_aware(datetime.combine(day, window.end_time), tz)

        # تا وقتی که خدمت کامل توی ساعت کاری جا می‌شود جلو می‌رویم
        while cursor + duration <= window_end:
            slot_end = cursor + duration

            # ساعت‌های گذشته را نشان نمی‌دهیم
            in_future = cursor > now

            # اگر با هر نوبتی هم‌پوشانی داشته باشد، پر است
            overlaps = any(b_start < slot_end and b_end > cursor for b_start, b_end in booked)

            if in_future and not overlaps:
                slots.append(cursor)

            cursor += step

    return slots


def _ensure_modifiable(appointment, ignore_deadline=False):
    """
    چک می‌کند این نوبت هنوز اجازه‌ی لغو یا تغییر دارد یا نه.
    ignore_deadline=True: مهلت ۲ ساعته را نادیده می‌گیرد (برای منشی و مدیر).
    """
    # نوبت لغوشده یا انجام‌شده دیگر قابل تغییر نیست (برای همه‌ی نقش‌ها)
    if appointment.status not in (
        Appointment.Status.PENDING,
        Appointment.Status.CONFIRMED,
    ):
        raise BookingError("فقط نوبت‌های در انتظار یا تأییدشده قابل تغییر هستند.")

    # اگر کمتر از ۲ ساعت به شروع نوبت مانده (یا گذشته)، بیمار دیگر نمی‌تواند
    if not ignore_deadline and appointment.start_at - timezone.now() < MODIFY_DEADLINE:
        raise BookingError("لغو یا تغییر نوبت فقط تا ۲ ساعت قبل از شروع ممکن است.")


def cancel_appointment(appointment, ignore_deadline=False):
    """نوبت را لغو می‌کند (وضعیت را cancelled می‌گذارد، رکورد پاک نمی‌شود)."""
    with transaction.atomic():
        # نوبت را قفل می‌کنیم تا دو درخواست هم‌زمان روی آن تداخل نکنند
        appointment = Appointment.objects.select_for_update().get(pk=appointment.pk)
        _ensure_modifiable(appointment, ignore_deadline)

        appointment.status = Appointment.Status.CANCELLED
        appointment.save(update_fields=["status"])
        return appointment


def reschedule_appointment(appointment, new_start, ignore_deadline=False):
    """نوبت را به یک ساعت خالی دیگر (همان دکتر و همان خدمت) منتقل می‌کند."""
    with transaction.atomic():
        # قفل ردیف دکتر: دو نفری که هم‌زمان یک ساعت را می‌خواهند، پشت‌سرهم پردازش می‌شوند
        Doctor.objects.select_for_update().get(pk=appointment.doctor_id)
        appointment = Appointment.objects.select_for_update().get(pk=appointment.pk)

        # مهلت و وضعیت نوبت فعلی را چک می‌کنیم
        _ensure_modifiable(appointment, ignore_deadline)

        # ساعت جدید باید جزو ساعت‌های خالی باشد؛ نوبت فعلیِ خودش را حساب نمی‌کنیم
        day = timezone.localtime(new_start).date()
        free = get_available_slots(
            appointment.doctor,
            appointment.service,
            day,
            exclude_appointment_id=appointment.pk,
        )
        if new_start not in free:
            raise BookingError("این ساعت برای این دکتر و خدمت در دسترس نیست.")

        # مدل خودش پایان نوبت را دوباره حساب می‌کند
        appointment.start_at = new_start
        appointment.save()
        return appointment


# مسیرهای مجاز تغییر وضعیت (لغو جدا و با تابع cancel_appointment انجام می‌شود)
ALLOWED_STATUS_TRANSITIONS = {
    Appointment.Status.PENDING: {Appointment.Status.CONFIRMED},
    Appointment.Status.CONFIRMED: {Appointment.Status.COMPLETED},
}


def change_status(appointment, new_status):
    """وضعیت نوبت را یک قدم جلو می‌برد (تأیید یا انجام‌شده)."""
    with transaction.atomic():
        # نوبت را قفل می‌کنیم تا دو تغییر هم‌زمان روی آن تداخل نکنند
        appointment = Appointment.objects.select_for_update().get(pk=appointment.pk)

        # فقط مسیرهای تعریف‌شده بالا مجازند؛ مثلاً از «در انتظار» مستقیم به «انجام‌شده» نمی‌شود
        allowed = ALLOWED_STATUS_TRANSITIONS.get(appointment.status, set())
        if new_status not in allowed:
            raise BookingError("تغییر وضعیت از حالت فعلی به این حالت مجاز نیست.")

        # نوبتی که هنوز شروع نشده نمی‌تواند «انجام‌شده» بشود
        if (
            new_status == Appointment.Status.COMPLETED
            and appointment.start_at > timezone.now()
        ):
            raise BookingError("نوبتی که هنوز شروع نشده نمی‌تواند «انجام‌شده» شود.")

        appointment.status = new_status
        appointment.save(update_fields=["status"])
        return appointment
