from datetime import datetime, time, timedelta

import pytest
from django.utils import timezone

from accounts.models import User
from appointments.models import Appointment
from clinic.models import Service

# اجازه‌ی کار با دیتابیس تستی برای همه‌ی تست‌های این فایل
pytestmark = pytest.mark.django_db

SLOTS_URL = "/api/slots/"


def at(day, hour, minute=0):
    # یک زمان «آگاه از منطقه‌ی زمانی» (وقت تهران) برای یک روز و ساعت می‌سازد
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


def make_appointment(patient, doctor, service, start, status=Appointment.Status.PENDING):
    # کمکی: مستقیم توی دیتابیس نوبت می‌سازد (بدون عبور از API)
    return Appointment.objects.create(
        patient=patient, doctor=doctor, service=service, start_at=start, status=status
    )


def cancel_url(appointment):
    return f"/api/appointments/{appointment.id}/cancel/"


def reschedule_url(appointment):
    return f"/api/appointments/{appointment.id}/reschedule/"


def reschedule(client, appointment, new_start):
    # کمکی: درخواست تغییر ساعت می‌فرستد
    return client.post(
        reschedule_url(appointment), {"start_at": new_start.isoformat()}, format="json"
    )


def slot_labels(client, doctor, service, day):
    # کمکی: برچسب ساعت‌های خالی یک روز را برمی‌گرداند
    response = client.get(SLOTS_URL, {
        "doctor": doctor.id, "service": service.id, "date": day.isoformat(),
    })
    return [s["label"] for s in response.data["slots"]]


# ------------------------------- لغو نوبت -------------------------------

def test_cancel_works_and_frees_the_slot(auth_client, patient, doctor, service, future_day):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))
    # قبل از لغو، ساعت ۰۹:۰۰ پر است
    assert "09:00" not in slot_labels(auth_client, doctor, service, future_day)

    response = auth_client.post(cancel_url(appointment))

    assert response.status_code == 200
    assert response.data["status"] == "cancelled"
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.CANCELLED
    # بعد از لغو، ساعت دوباره خالی شده است
    assert "09:00" in slot_labels(auth_client, doctor, service, future_day)


def test_cancel_other_users_appointment_is_404(auth_client, doctor, service, future_day):
    # نوبتِ یک کاربر دیگر: باید ۴۰۴ بدهد (نه ۴۰۳) تا وجودش لو نرود
    other = User.objects.create_user(
        username="other", password="StrongPass123x", role=User.Role.PATIENT
    )
    appointment = make_appointment(other, doctor, service, at(future_day, 9))

    assert auth_client.post(cancel_url(appointment)).status_code == 404
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.PENDING


def test_cancel_too_late_is_rejected(auth_client, patient, doctor, service):
    # نوبتی که فقط ۱ ساعت دیگر شروع می‌شود (کمتر از مهلت ۲ ساعته)
    appointment = make_appointment(
        patient, doctor, service, timezone.now() + timedelta(hours=1)
    )

    assert auth_client.post(cancel_url(appointment)).status_code == 400
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.PENDING


def test_cancel_already_cancelled_is_rejected(auth_client, patient, doctor, service, future_day):
    appointment = make_appointment(
        patient, doctor, service, at(future_day, 9), status=Appointment.Status.CANCELLED
    )
    assert auth_client.post(cancel_url(appointment)).status_code == 400


def test_cancel_requires_login(api_client, patient, doctor, service, future_day):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))
    assert api_client.post(cancel_url(appointment)).status_code == 401


# ---------------------------- تغییر ساعت نوبت ----------------------------

def test_reschedule_moves_appointment(auth_client, patient, doctor, service, future_day):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))

    response = reschedule(auth_client, appointment, at(future_day, 11))

    assert response.status_code == 200
    appointment.refresh_from_db()
    assert appointment.start_at == at(future_day, 11)
    # پایان نوبت هم همراه شروع جابه‌جا شده است
    assert appointment.end_at == at(future_day, 11, 30)
    # ساعت قدیمی آزاد شد و ساعت جدید پر شد
    labels = slot_labels(auth_client, doctor, service, future_day)
    assert "09:00" in labels
    assert "11:00" not in labels


def test_reschedule_to_taken_slot_is_rejected(auth_client, patient, doctor, service, future_day):
    other = User.objects.create_user(
        username="other", password="StrongPass123x", role=User.Role.PATIENT
    )
    make_appointment(other, doctor, service, at(future_day, 10))
    mine = make_appointment(patient, doctor, service, at(future_day, 9))

    # ساعت ۱۰:۰۰ را نفر دیگری گرفته است
    assert reschedule(auth_client, mine, at(future_day, 10)).status_code == 400
    mine.refresh_from_db()
    # نوبت من سر جای قبلی‌اش مانده است
    assert mine.start_at == at(future_day, 9)


def test_reschedule_can_overlap_own_old_slot(auth_client, patient, doctor, future_day):
    # خدمت ۶۰ دقیقه‌ای: نوبت ۰۹:۰۰ تا ۱۰:۰۰ است. انتقال به ۰۹:۳۰ با بازه‌ی قدیمیِ
    # خودش هم‌پوشانی دارد، ولی چون نوبتِ خودمان است نباید مانع شود
    long_service = Service.objects.create(name="عصب‌کشی", duration_minutes=60)
    doctor.services.add(long_service)
    appointment = make_appointment(patient, doctor, long_service, at(future_day, 9))

    response = reschedule(auth_client, appointment, at(future_day, 9, 30))

    assert response.status_code == 200
    appointment.refresh_from_db()
    assert appointment.start_at == at(future_day, 9, 30)


def test_reschedule_too_late_is_rejected(auth_client, patient, doctor, service, future_day):
    # نوبتی که ۱ ساعت دیگر شروع می‌شود دیگر قابل جابه‌جایی نیست
    appointment = make_appointment(
        patient, doctor, service, timezone.now() + timedelta(hours=1)
    )
    assert reschedule(auth_client, appointment, at(future_day, 11)).status_code == 400


def test_reschedule_outside_working_hours_is_rejected(auth_client, patient, doctor, service, future_day):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))
    # ساعت ۱۴:۰۰ بعد از پایان ساعت کاری (۱۳:۰۰) است
    assert reschedule(auth_client, appointment, at(future_day, 14)).status_code == 400


def test_reschedule_other_users_appointment_is_404(auth_client, doctor, service, future_day):
    other = User.objects.create_user(
        username="other", password="StrongPass123x", role=User.Role.PATIENT
    )
    appointment = make_appointment(other, doctor, service, at(future_day, 9))
    assert reschedule(auth_client, appointment, at(future_day, 11)).status_code == 404


def test_reschedule_requires_start_at(auth_client, patient, doctor, service, future_day):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))
    # بدنه‌ی خالی: start_at الزامی است
    response = auth_client.post(reschedule_url(appointment), {}, format="json")
    assert response.status_code == 400