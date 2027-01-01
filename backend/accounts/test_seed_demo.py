import pytest
from django.core.management import call_command

from accounts.management.commands.seed_demo import DEMO_PASSWORD
from accounts.models import User
from appointments.models import Appointment
from clinic.models import Doctor, Service

# اجازه‌ی کار با دیتابیس تستی برای همه‌ی تست‌های این فایل
pytestmark = pytest.mark.django_db

LOGIN_URL = "/api/auth/login/"


def test_seed_demo_creates_expected_data():
    call_command("seed_demo")

    assert Service.objects.count() == 4
    assert Doctor.objects.count() == 3
    # پنج بیمار دمو، یک منشی و سه دکتر
    assert User.objects.filter(role=User.Role.PATIENT).count() == 5
    assert User.objects.filter(role=User.Role.RECEPTIONIST).count() == 1
    assert User.objects.filter(role=User.Role.DOCTOR).count() == 3
    # هر دکتر دو نوبت آینده دارد
    assert Appointment.objects.count() == 6


def test_seed_demo_is_idempotent():
    # اجرای دوباره نباید چیزی را تکراری بسازد
    call_command("seed_demo")
    call_command("seed_demo")

    assert Service.objects.count() == 4
    assert Doctor.objects.count() == 3
    assert User.objects.count() == 9
    assert Appointment.objects.count() == 6


def test_demo_staff_can_login(api_client):
    call_command("seed_demo")

    # منشی و دکتر دمو با رمز مشترک دمو وارد می‌شوند
    for username in ("demo_reception", "demo_dr_alavi"):
        response = api_client.post(
            LOGIN_URL, {"username": username, "password": DEMO_PASSWORD}
        )
        assert response.status_code == 200, username


def test_demo_patients_login_with_phone_as_password(api_client):
    call_command("seed_demo")

    # رمز بیمارهای دمو همان شماره‌ی تلفنشان (و نام کاربری‌شان) است
    response = api_client.post(
        LOGIN_URL, {"username": "09120000001", "password": "09120000001"}
    )
    assert response.status_code == 200

    # و رمز مشترک دمو دیگر برای بیمار کار نمی‌کند
    response = api_client.post(
        LOGIN_URL, {"username": "09120000001", "password": DEMO_PASSWORD}
    )
    assert response.status_code == 401


def test_demo_slots_are_actually_booked(api_client):
    call_command("seed_demo")

    # نوبت‌های دمو باید ساعت‌های همان دکتر را واقعاً اشغال کنند
    appointment = Appointment.objects.order_by("start_at").first()
    response = api_client.get("/api/slots/", {
        "doctor": appointment.doctor.id,
        "service": appointment.service.id,
        "date": appointment.start_at.astimezone().date().isoformat(),
    })

    assert response.status_code == 200
    labels = [s["label"] for s in response.data["slots"]]
    assert appointment.start_at.astimezone().strftime("%H:%M") not in labels
