from datetime import datetime, time, timedelta

import pytest
from django.utils import timezone

from accounts.models import User
from appointments.models import Appointment

# اجازه‌ی کار با دیتابیس تستی برای همه‌ی تست‌های این فایل
pytestmark = pytest.mark.django_db

SLOTS_URL = "/api/slots/"
APPOINTMENTS_URL = "/api/appointments/"


def at(day, hour, minute=0):
    # یک زمان «آگاه از منطقه‌ی زمانی» (وقت تهران) برای یک روز و ساعت می‌سازد
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


def get_slots(client, doctor, service, day):
    # کمکی: ساعت‌های خالی را می‌گیرد و فقط برچسب‌ها (مثل "09:00") را برمی‌گرداند
    response = client.get(SLOTS_URL, {
        "doctor": doctor.id,
        "service": service.id,
        "date": day.isoformat(),
    })
    assert response.status_code == 200
    return [s["label"] for s in response.data["slots"]]


def book(client, doctor, service, start):
    # کمکی: یک درخواست ثبت نوبت می‌فرستد
    return client.post(APPOINTMENTS_URL, {
        "doctor": doctor.id,
        "service": service.id,
        "start_at": start.isoformat(),
    }, format="json")


# ---------------------------- ساعت‌های خالی ----------------------------

def test_slots_lists_all_working_hours(api_client, doctor, service, future_day):
    # ساعت کاری ۰۹ تا ۱۳ با خدمت ۳۰ دقیقه‌ای یعنی ۸ ساعت شروع
    labels = get_slots(api_client, doctor, service, future_day)
    assert labels == [
        "09:00", "09:30", "10:00", "10:30",
        "11:00", "11:30", "12:00", "12:30",
    ]


def test_slots_exclude_booked_time(api_client, doctor, service, patient, future_day):
    # یک نوبت ۱۰:۰۰ تا ۱۰:۳۰ ثبت می‌کنیم
    Appointment.objects.create(
        patient=patient, doctor=doctor, service=service, start_at=at(future_day, 10)
    )
    labels = get_slots(api_client, doctor, service, future_day)

    # فقط ۱۰:۰۰ باید حذف شود
    assert "10:00" not in labels
    # ۰۹:۳۰ تا ۱۰:۰۰ طول می‌کشد و با نوبت ۱۰:۰۰ هم‌پوشانی ندارد، پس باید بماند
    assert "09:30" in labels
    assert len(labels) == 7


def test_slots_ignore_cancelled_appointments(api_client, doctor, service, patient, future_day):
    # نوبت لغوشده جا را اشغال نمی‌کند
    Appointment.objects.create(
        patient=patient, doctor=doctor, service=service,
        start_at=at(future_day, 10), status=Appointment.Status.CANCELLED,
    )
    assert "10:00" in get_slots(api_client, doctor, service, future_day)


def test_slots_empty_on_day_off(api_client, doctor, service, future_day):
    # روز بعد از future_day روز هفته‌ی دیگری است و دکتر برایش ساعت کاری ندارد
    assert get_slots(api_client, doctor, service, future_day + timedelta(days=1)) == []


def test_slots_require_all_params(api_client):
    # بدون پارامترها باید خطای ۴۰۰ بدهد
    assert api_client.get(SLOTS_URL).status_code == 400


# ----------------------------- ثبت نوبت -----------------------------

def test_booking_creates_appointment(auth_client, patient, doctor, service, future_day):
    start = at(future_day, 9)
    response = book(auth_client, doctor, service, start)

    assert response.status_code == 201
    assert response.data["status"] == "pending"

    appointment = Appointment.objects.get()
    # بیمار همان کاربر واردشده است
    assert appointment.patient == patient
    # پایان نوبت را مدل حساب کرده: شروع + مدت خدمت
    assert appointment.end_at - appointment.start_at == timedelta(minutes=30)


def test_booking_requires_login(api_client, doctor, service, future_day):
    response = book(api_client, doctor, service, at(future_day, 9))
    assert response.status_code == 401
    assert Appointment.objects.count() == 0


def test_booking_same_slot_twice_is_rejected(auth_client, doctor, service, future_day):
    start = at(future_day, 9)
    assert book(auth_client, doctor, service, start).status_code == 201

    # دومین رزرو همان ساعت باید رد شود و نوبت دوم ساخته نشود
    assert book(auth_client, doctor, service, start).status_code == 400
    assert Appointment.objects.count() == 1


def test_booking_overlapping_time_is_rejected(auth_client, doctor, service, future_day):
    assert book(auth_client, doctor, service, at(future_day, 9)).status_code == 201

    # ۰۹:۱۵ با نوبت ۰۹:۰۰ تا ۰۹:۳۰ هم‌پوشانی دارد (و در ضمن روی شبکه‌ی ۳۰ دقیقه‌ای نیست)
    assert book(auth_client, doctor, service, at(future_day, 9, 15)).status_code == 400


def test_booking_outside_working_hours_is_rejected(auth_client, doctor, service, future_day):
    # ساعت ۱۴:۰۰ بعد از پایان ساعت کاری (۱۳:۰۰) است
    assert book(auth_client, doctor, service, at(future_day, 14)).status_code == 400


def test_booking_in_the_past_is_rejected(auth_client, doctor, service):
    yesterday = timezone.localdate() - timedelta(days=1)
    assert book(auth_client, doctor, service, at(yesterday, 9)).status_code == 400


def test_doctor_cannot_book(api_client, doctor, service, future_day):
    # فقط بیمار می‌تواند نوبت بگیرد؛ کاربر دندانپزشک باید ۴۰۳ (ممنوع) بگیرد
    api_client.force_authenticate(user=doctor.user)
    response = book(api_client, doctor, service, at(future_day, 9))
    assert response.status_code == 403


def test_list_shows_only_own_appointments(auth_client, patient, doctor, service, future_day):
    other = User.objects.create_user(
        username="other", password="StrongPass123x", role=User.Role.PATIENT
    )
    # یک نوبت برای سارا و یکی برای کاربر دیگر
    Appointment.objects.create(
        patient=patient, doctor=doctor, service=service, start_at=at(future_day, 9)
    )
    Appointment.objects.create(
        patient=other, doctor=doctor, service=service, start_at=at(future_day, 10)
    )

    response = auth_client.get(APPOINTMENTS_URL)
    assert response.status_code == 200
    # سارا فقط نوبت خودش را می‌بیند، نه نوبت کاربر دیگر را
    assert len(response.data) == 1