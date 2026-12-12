import pytest

from accounts.models import User

# این خط به همه‌ی تست‌های این فایل اجازه‌ی کار با دیتابیس تستی را می‌دهد
pytestmark = pytest.mark.django_db

REGISTER_URL = "/api/auth/register/"
LOGIN_URL = "/api/auth/login/"
ME_URL = "/api/auth/me/"


def test_register_creates_patient(api_client):
    # ثبت‌نام با اطلاعات درست باید کاربر بسازد (کد ۲۰۱ = ساخته شد)
    response = api_client.post(REGISTER_URL, {
        "username": "ali",
        "password": "StrongPass123x",
        "first_name": "علی",
        "last_name": "رضایی",
        "phone": "09121111111",
    })
    assert response.status_code == 201
    assert response.data["username"] == "ali"

    # رمز نباید توی جواب برگردد (فیلد write_only)
    assert "password" not in response.data

    # کاربر واقعاً توی دیتابیس ساخته شده
    assert User.objects.filter(username="ali").exists()


def test_register_ignores_role_field(api_client):
    # تست امنیتی: کاربر سعی می‌کند خودش را ادمین کند، ولی نقش باید «بیمار» بماند
    api_client.post(REGISTER_URL, {
        "username": "hacker",
        "password": "StrongPass123x",
        "role": "admin",
    })
    assert User.objects.get(username="hacker").role == User.Role.PATIENT


def test_register_rejects_weak_password(api_client):
    # رمز خیلی ساده باید خطای ۴۰۰ بدهد و کاربری ساخته نشود
    response = api_client.post(REGISTER_URL, {"username": "weak", "password": "123"})
    assert response.status_code == 400
    assert not User.objects.filter(username="weak").exists()


def test_login_returns_tokens(api_client, patient):
    # fixture ی patient کاربر «sara» را با همین رمز ساخته است
    response = api_client.post(LOGIN_URL, {
        "username": "sara",
        "password": "StrongPass123x",
    })
    assert response.status_code == 200
    assert "access" in response.data
    assert "refresh" in response.data


def test_login_wrong_password(api_client, patient):
    # رمز اشتباه باید ۴۰۱ بدهد و توکنی برنگرداند
    response = api_client.post(LOGIN_URL, {
        "username": "sara",
        "password": "wrong-password",
    })
    assert response.status_code == 401
    assert "access" not in response.data


def test_me_requires_token(api_client):
    # بدون توکن، دسترسی ممنوع است
    response = api_client.get(ME_URL)
    assert response.status_code == 401


def test_me_returns_current_user(api_client, patient):
    # این تست مسیر کامل را می‌رود: ورود، گرفتن توکن، و استفاده از آن
    login = api_client.post(LOGIN_URL, {
        "username": "sara",
        "password": "StrongPass123x",
    })
    token = login.data["access"]

    # هدر Authorization را می‌گذاریم، درست مثل کاری که با curl کردیم
    api_client.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
    response = api_client.get(ME_URL)

    assert response.status_code == 200
    assert response.data["username"] == "sara"
    assert response.data["role"] == "patient"