from datetime import time, timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from clinic.models import Doctor, Service, WorkingHours

# فایلی به اسم conftest.py را pytest خودش پیدا می‌کند و fixture های داخلش
# برای همه‌ی تست‌ها در دسترس است، بدون اینکه import شود.
# هر تستی که اسم یک fixture را به‌عنوان آرگومان بنویسد، همان را آماده می‌گیرد.


@pytest.fixture
def api_client():
    # یک کلاینت شبیه‌ساز که درخواست‌های API را بدون روشن کردن سرور می‌فرستد
    return APIClient()


@pytest.fixture
def client_for():
    # یک «کارخانه»: با دادن هر کاربر، یک کلاینت تازه می‌دهد که انگار او واردشده است.
    # force_authenticate توکن نمی‌سازد و مستقیم کاربر را می‌پذیراند.
    # هر بار کلاینت جدید می‌سازد، پس چند کاربر می‌توانند توی یک تست کنار هم باشند
    def make(user):
        client = APIClient()
        client.force_authenticate(user=user)
        return client

    return make


@pytest.fixture
def patient(db):
    # یک کاربر بیمار. پارامتر db یعنی این fixture به دیتابیس تستی نیاز دارد
    return User.objects.create_user(
        username="sara",
        password="StrongPass123x",
        first_name="سارا",
        last_name="محمدی",
        role=User.Role.PATIENT,
    )


@pytest.fixture
def auth_client(api_client, patient):
    # کلاینتی که انگار «سارا» واردشده است
    api_client.force_authenticate(user=patient)
    return api_client


@pytest.fixture
def receptionist(db):
    # یک کاربر با نقش منشی
    return User.objects.create_user(
        username="reception",
        password="StrongPass123x",
        first_name="نرگس",
        last_name="احمدی",
        role=User.Role.RECEPTIONIST,
    )


@pytest.fixture
def receptionist_client(client_for, receptionist):
    # کلاینتی که انگار منشی واردشده است
    return client_for(receptionist)


@pytest.fixture
def service(db):
    # یک خدمت ۳۰ دقیقه‌ای
    return Service.objects.create(name="چکاپ روتین", duration_minutes=30)


@pytest.fixture
def future_day():
    # روزی که ۷ روز بعد از امروز است؛ چون ساعت‌های گذشته را نمی‌شود رزرو کرد،
    # تاریخ ثابت نمی‌گذاریم تا تست‌ها یک ماه دیگر هم خراب نشوند
    return timezone.localdate() + timedelta(days=7)


@pytest.fixture
def doctor(db, service, future_day):
    # یک دکتر که خدمت بالا را انجام می‌دهد و در همان روز هفته‌ی future_day
    # از ۰۹:۰۰ تا ۱۳:۰۰ کار می‌کند
    user = User.objects.create_user(
        username="dr_test",
        password="StrongPass123x",
        first_name="مریم",
        last_name="علوی",
        role=User.Role.DOCTOR,
    )
    doctor = Doctor.objects.create(user=user, specialty="ارتودنسی")
    doctor.services.add(service)
    WorkingHours.objects.create(
        doctor=doctor,
        weekday=future_day.weekday(),
        start_time=time(9, 0),
        end_time=time(13, 0),
    )
    return doctor


@pytest.fixture
def doctor_client(client_for, doctor):
    # کلاینتی که انگار خودِ دکتر واردشده است
    return client_for(doctor.user)