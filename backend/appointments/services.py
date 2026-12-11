from datetime import datetime, time, timedelta

from django.utils import timezone

from .models import Appointment

# فاصله‌ی شروع نوبت‌ها: هر ۳۰ دقیقه یک ساعت شروع پیشنهاد می‌شود
SLOT_STEP_MINUTES = 30


def get_available_slots(doctor, service, day):
    """
    ساعت‌های شروع خالی یک دکتر را برای یک خدمت در یک روز برمی‌گرداند.
    doctor: شیء Doctor
    service: شیء Service
    day: یک تاریخ (datetime.date)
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
    # شرط هم‌پوشانی با یک بازه: شروعِ نوبت قبل از پایانِ بازه و پایانِ نوبت بعد از شروعِ بازه
    booked = list(
        Appointment.objects.filter(
            doctor=doctor,
            start_at__lt=day_end,
            end_at__gt=day_start,
        )
        .exclude(status=Appointment.Status.CANCELLED)
        .values_list("start_at", "end_at")
    )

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