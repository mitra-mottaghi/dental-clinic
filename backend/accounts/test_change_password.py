import pytest

from accounts.models import User

# اجازه‌ی کار با دیتابیس تستی برای همه‌ی تست‌های این فایل
pytestmark = pytest.mark.django_db

URL = "/api/auth/change-password/"
LOGIN_URL = "/api/auth/login/"

# رمز فعلی «سارا» (fixture ی patient) که توی conftest ساخته شده
OLD = "StrongPass123x"
NEW = "BrandNewPass987!"


def change(client, old=OLD, new=NEW):
    # کمکی: درخواست تغییر رمز می‌فرستد
    return client.post(URL, {"old_password": old, "new_password": new}, format="json")


def login_status(client, username, password):
    # کمکی: فقط کد وضعیت ورود را برمی‌گرداند
    return client.post(LOGIN_URL, {"username": username, "password": password}).status_code


def test_change_password_works(auth_client, api_client, patient):
    response = change(auth_client)

    assert response.status_code == 200
    # رمز جدید کار می‌کند و رمز قدیمی دیگر کار نمی‌کند
    assert login_status(api_client, "sara", NEW) == 200
    assert login_status(api_client, "sara", OLD) == 401


def test_wrong_old_password_is_rejected(auth_client, patient):
    response = change(auth_client, old="not-the-password")

    assert response.status_code == 400
    # رمز عوض نشده است
    patient.refresh_from_db()
    assert patient.check_password(OLD)


def test_weak_new_password_is_rejected(auth_client, patient):
    assert change(auth_client, new="123").status_code == 400
    assert change(auth_client, new="12345678").status_code == 400  # فقط عدد
    patient.refresh_from_db()
    assert patient.check_password(OLD)


def test_new_password_must_differ_from_old(auth_client):
    assert change(auth_client, new=OLD).status_code == 400


def test_new_password_cannot_be_username(auth_client, patient):
    # نام کاربری «سارا» sara است؛ رمز جدید برابر نام کاربری نباید پذیرفته شود
    patient.username = "BrandNewUser2026x"
    patient.save()
    assert change(auth_client, new="BrandNewUser2026x").status_code == 400


def test_phone_password_patient_must_choose_real_password(receptionist_client, client_for):
    # منشی بیمار جدیدی می‌سازد؛ رمز اولیه‌اش برابر تلفنش است
    receptionist_client.post(
        "/api/patients/",
        {"first_name": "علی", "last_name": "رضایی", "phone": "09121111111"},
        format="json",
    )
    patient = User.objects.get(phone="09121111111")
    client = client_for(patient)

    # انتخاب دوباره‌ی شماره‌ی تلفن به‌عنوان رمز جدید رد می‌شود
    assert change(client, old="09121111111", new="09121111111").status_code == 400
    # ولی یک رمز واقعی پذیرفته می‌شود
    assert change(client, old="09121111111", new=NEW).status_code == 200


def test_change_password_requires_login(api_client):
    assert change(api_client).status_code == 401


@pytest.mark.parametrize("fixture_name", ["doctor_client", "receptionist_client"])
def test_staff_can_change_password_too(request, fixture_name):
    # تغییر رمز برای همه‌ی نقش‌هاست، نه فقط بیمار
    client = request.getfixturevalue(fixture_name)
    assert change(client).status_code == 200
