from datetime import datetime, time, timedelta

import pytest
from django.utils import timezone

from accounts.models import User
from appointments.models import Appointment
from clinic.models import Doctor

# اجازه‌ی کار با دیتابیس تستی برای همه‌ی تست‌های این فایل
pytestmark = pytest.mark.django_db

APPOINTMENTS_URL = "/api/appointments/"


# ----------------------------- کمکی‌ها -----------------------------

def at(day, hour, minute=0):
    # یک زمان «آگاه از منطقه‌ی زمانی» (وقت تهران) برای یک روز و ساعت می‌سازد
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


def make_user(username, role, phone=""):
    # یک کاربر با نقش دلخواه
    return User.objects.create_user(
        username=username, password="StrongPass123x", role=role, phone=phone
    )


def make_doctor(username, service):
    # یک دکتر دیگر (برای تست‌هایی که دو دکتر لازم دارند)
    doctor = Doctor.objects.create(
        user=make_user(username, User.Role.DOCTOR), specialty="عمومی"
    )
    doctor.services.add(service)
    return doctor


def make_appointment(patient, doctor, service, start, status=Appointment.Status.PENDING):
    # مستقیم توی دیتابیس نوبت می‌سازد (بدون عبور از API)
    return Appointment.objects.create(
        patient=patient, doctor=doctor, service=service, start_at=start, status=status
    )


def book_as_staff(client, patient, doctor, service, start):
    # درخواست ثبت نوبت با مشخص کردن بیمار (کاری که منشی می‌کند)
    return client.post(APPOINTMENTS_URL, {
        "patient": patient.id,
        "doctor": doctor.id,
        "service": service.id,
        "start_at": start.isoformat(),
    }, format="json")


def set_status(client, appointment, status):
    # درخواست تغییر وضعیت نوبت
    return client.post(
        f"/api/appointments/{appointment.id}/status/", {"status": status}, format="json"
    )


# ------------------------ ثبت نوبت توسط منشی ------------------------

def test_receptionist_books_for_patient_as_confirmed(
    receptionist_client, patient, doctor, service, future_day
):
    response = book_as_staff(receptionist_client, patient, doctor, service, at(future_day, 9))

    assert response.status_code == 201
    # نوبت منشی (مثلاً تلفنی) همان لحظه قطعی است
    assert response.data["status"] == "confirmed"
    # نوبت برای بیماری که منشی گفته ثبت شده، نه برای خودِ منشی
    assert Appointment.objects.get().patient == patient


def test_receptionist_must_choose_patient(receptionist_client, doctor, service, future_day):
    # بدون patient، منشی نمی‌تواند نوبت بگیرد
    response = receptionist_client.post(APPOINTMENTS_URL, {
        "doctor": doctor.id,
        "service": service.id,
        "start_at": at(future_day, 9).isoformat(),
    }, format="json")
    assert response.status_code == 400
    assert Appointment.objects.count() == 0


def test_receptionist_cannot_book_for_non_patient(
    receptionist_client, doctor, service, future_day
):
    # شناسه‌ی یک دکتر به‌جای بیمار: فقط کاربران بیمار قابل انتخاب‌اند
    response = book_as_staff(
        receptionist_client, doctor.user, doctor, service, at(future_day, 9)
    )
    assert response.status_code == 400
    assert Appointment.objects.count() == 0


def test_patient_cannot_book_for_someone_else(auth_client, doctor, service, future_day):
    other = make_user("other", User.Role.PATIENT)

    response = book_as_staff(auth_client, other, doctor, service, at(future_day, 9))

    assert response.status_code == 400
    assert Appointment.objects.count() == 0


def test_receptionist_cannot_double_book_slot(
    receptionist_client, patient, doctor, service, future_day
):
    make_appointment(patient, doctor, service, at(future_day, 9))
    other = make_user("other", User.Role.PATIENT)

    # ساعت ۰۹:۰۰ را قبلاً کسی گرفته؛ منشی هم نباید بتواند دوباره بگیرد
    response = book_as_staff(receptionist_client, other, doctor, service, at(future_day, 9))

    assert response.status_code == 400
    assert Appointment.objects.count() == 1


# ----------------------------- لیست نوبت‌ها -----------------------------

def test_receptionist_sees_all_appointments(
    receptionist_client, patient, doctor, service, future_day
):
    other = make_user("other", User.Role.PATIENT)
    make_appointment(patient, doctor, service, at(future_day, 9))
    make_appointment(other, doctor, service, at(future_day, 10))

    response = receptionist_client.get(APPOINTMENTS_URL)

    assert response.status_code == 200
    assert len(response.data) == 2


def test_doctor_sees_only_own_appointments_in_order(
    doctor_client, patient, doctor, service, future_day
):
    other_doctor = make_doctor("dr_other", service)
    # دو نوبت برای دکتر ما (اول ۱۱:۰۰ را می‌سازیم تا ترتیب ساخت با ترتیب ساعت فرق داشته باشد)
    late = make_appointment(patient, doctor, service, at(future_day, 11))
    early = make_appointment(patient, doctor, service, at(future_day, 9))
    # یک نوبت برای دکتر دیگر که نباید دیده شود
    make_appointment(patient, other_doctor, service, at(future_day, 10))

    response = doctor_client.get(APPOINTMENTS_URL)

    assert response.status_code == 200
    # فقط دو نوبت خودش، به ترتیب ساعت (مثل برنامه‌ی روز)
    assert [a["id"] for a in response.data] == [early.id, late.id]


def test_list_filter_by_date(receptionist_client, patient, doctor, service, future_day):
    today_appointment = make_appointment(patient, doctor, service, at(future_day, 9))
    make_appointment(patient, doctor, service, at(future_day + timedelta(days=1), 10))

    response = receptionist_client.get(APPOINTMENTS_URL, {"date": future_day.isoformat()})

    assert [a["id"] for a in response.data] == [today_appointment.id]


def test_list_filter_by_status(receptionist_client, patient, doctor, service, future_day):
    make_appointment(patient, doctor, service, at(future_day, 9))
    cancelled = make_appointment(
        patient, doctor, service, at(future_day, 10), status=Appointment.Status.CANCELLED
    )

    response = receptionist_client.get(APPOINTMENTS_URL, {"status": "cancelled"})

    assert [a["id"] for a in response.data] == [cancelled.id]


def test_list_filter_by_patient(receptionist_client, patient, doctor, service, future_day):
    other = make_user("other", User.Role.PATIENT)
    make_appointment(patient, doctor, service, at(future_day, 9))
    others_appointment = make_appointment(other, doctor, service, at(future_day, 10))

    response = receptionist_client.get(APPOINTMENTS_URL, {"patient": other.id})

    assert [a["id"] for a in response.data] == [others_appointment.id]


def test_list_invalid_date_is_400(receptionist_client):
    assert receptionist_client.get(APPOINTMENTS_URL, {"date": "abc"}).status_code == 400


# ------------------------ لغو و تغییر توسط منشی ------------------------

def test_receptionist_can_cancel_inside_deadline(
    receptionist_client, auth_client, patient, doctor, service
):
    # نوبتی که فقط ۱ ساعت دیگر شروع می‌شود (کمتر از مهلت ۲ ساعته)
    appointment = make_appointment(
        patient, doctor, service, timezone.now() + timedelta(hours=1)
    )
    url = f"/api/appointments/{appointment.id}/cancel/"

    # خودِ بیمار دیگر نمی‌تواند (مهلت گذشته)
    assert auth_client.post(url).status_code == 400
    # ولی منشی می‌تواند، بدون محدودیت مهلت
    response = receptionist_client.post(url)

    assert response.status_code == 200
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.CANCELLED


def test_receptionist_can_reschedule_inside_deadline(
    receptionist_client, patient, doctor, service, future_day
):
    appointment = make_appointment(
        patient, doctor, service, timezone.now() + timedelta(hours=1)
    )

    response = receptionist_client.post(
        f"/api/appointments/{appointment.id}/reschedule/",
        {"start_at": at(future_day, 11).isoformat()},
        format="json",
    )

    assert response.status_code == 200
    appointment.refresh_from_db()
    assert appointment.start_at == at(future_day, 11)


def test_doctor_cannot_cancel_or_reschedule(
    doctor_client, patient, doctor, service, future_day
):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))

    # دکتر فعلاً اجازه‌ی لغو یا جابه‌جایی ندارد (۴۰۳)
    cancel = doctor_client.post(f"/api/appointments/{appointment.id}/cancel/")
    move = doctor_client.post(
        f"/api/appointments/{appointment.id}/reschedule/",
        {"start_at": at(future_day, 11).isoformat()},
        format="json",
    )
    assert cancel.status_code == 403
    assert move.status_code == 403


def test_receptionist_cancel_missing_appointment_is_404(receptionist_client):
    assert receptionist_client.post("/api/appointments/9999/cancel/").status_code == 404


# ----------------------------- تغییر وضعیت -----------------------------

def test_doctor_confirms_own_appointment(
    doctor_client, patient, doctor, service, future_day
):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))

    response = set_status(doctor_client, appointment, "confirmed")

    assert response.status_code == 200
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.CONFIRMED


def test_doctor_completes_started_appointment(doctor_client, patient, doctor, service):
    # نوبتی که ۱ ساعت پیش شروع شده و تأیید شده بود
    appointment = make_appointment(
        patient, doctor, service, timezone.now() - timedelta(hours=1),
        status=Appointment.Status.CONFIRMED,
    )

    response = set_status(doctor_client, appointment, "completed")

    assert response.status_code == 200
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.COMPLETED


def test_cannot_complete_future_appointment(
    doctor_client, patient, doctor, service, future_day
):
    # نوبتی که هنوز شروع نشده نمی‌تواند «انجام‌شده» شود
    appointment = make_appointment(
        patient, doctor, service, at(future_day, 9), status=Appointment.Status.CONFIRMED
    )

    assert set_status(doctor_client, appointment, "completed").status_code == 400
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.CONFIRMED


def test_cannot_skip_confirmation(doctor_client, patient, doctor, service):
    # نوبت «در انتظار» (حتی اگر زمانش گذشته) مستقیم «انجام‌شده» نمی‌شود
    appointment = make_appointment(
        patient, doctor, service, timezone.now() - timedelta(hours=1)
    )

    assert set_status(doctor_client, appointment, "completed").status_code == 400
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.PENDING


def test_doctor_cannot_change_other_doctors_appointment(
    doctor_client, patient, service, future_day
):
    other_doctor = make_doctor("dr_other", service)
    appointment = make_appointment(patient, other_doctor, service, at(future_day, 9))

    # نوبت دکتر دیگر برای این دکتر «وجود ندارد» (۴۰۴ نه ۴۰۳)
    assert set_status(doctor_client, appointment, "confirmed").status_code == 404
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.PENDING


def test_receptionist_can_confirm_any_appointment(
    receptionist_client, patient, doctor, service, future_day
):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))

    assert set_status(receptionist_client, appointment, "confirmed").status_code == 200
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.CONFIRMED


def test_patient_cannot_change_status(auth_client, patient, doctor, service, future_day):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))

    # بیمار نباید نوبت خودش را هم «تأیید» کند (۴۰۳)
    assert set_status(auth_client, appointment, "confirmed").status_code == 403
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.PENDING


def test_anonymous_cannot_change_status(api_client, patient, doctor, service, future_day):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))
    assert set_status(api_client, appointment, "confirmed").status_code == 401


def test_cancelled_cannot_be_confirmed(
    doctor_client, patient, doctor, service, future_day
):
    appointment = make_appointment(
        patient, doctor, service, at(future_day, 9), status=Appointment.Status.CANCELLED
    )

    assert set_status(doctor_client, appointment, "confirmed").status_code == 400
    appointment.refresh_from_db()
    assert appointment.status == Appointment.Status.CANCELLED


def test_invalid_status_value_is_rejected(
    doctor_client, patient, doctor, service, future_day
):
    appointment = make_appointment(patient, doctor, service, at(future_day, 9))

    # لغو از این آدرس مجاز نیست (آدرس cancel جداست)
    assert set_status(doctor_client, appointment, "cancelled").status_code == 400