import threading
from datetime import datetime, time

import pytest
from django.db import connection, connections
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from appointments.models import Appointment

# این تست‌ها فقط روی PostgreSQL معنی دارند: قفل ردیف (select_for_update) روی SQLite اثری ندارد.
# transaction=True یعنی داده‌ها واقعاً commit می‌شوند تا Thread های دیگر هم ببینندشان
# (توی حالت عادی pytest هر تست را داخل یک تراکنش می‌بندد که از بیرون دیده نمی‌شود)
pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(
        connection.vendor != "postgresql",
        reason="تست هم‌زمانی فقط روی PostgreSQL اجرا می‌شود",
    ),
]

# تعداد درخواست‌های هم‌زمان
THREADS = 6


def at(day, hour, minute=0):
    # یک زمان «آگاه از منطقه‌ی زمانی» (وقت تهران) برای یک روز و ساعت می‌سازد
    return timezone.make_aware(datetime.combine(day, time(hour, minute)))


def make_patients(count):
    # چند بیمار مختلف؛ هر درخواست هم‌زمان از طرف یک بیمار جداست
    return [
        User.objects.create_user(
            username=f"p{i}", password="StrongPass123x", role=User.Role.PATIENT
        )
        for i in range(count)
    ]


def run_simultaneously(actions):
    """
    همه‌ی تابع‌های لیست actions را هم‌زمان (هر کدام توی یک Thread) اجرا می‌کند
    و لیست نتیجه‌ها (کد وضعیت جواب‌ها) را برمی‌گرداند.
    """
    # مانع: هر Thread به آن می‌رسد و صبر می‌کند تا همه برسند، بعد همه با هم شروع می‌کنند
    barrier = threading.Barrier(len(actions))
    results = []

    def worker(action):
        try:
            barrier.wait(timeout=10)
            results.append(action())
        except Exception as error:  # اگر چیزی خراب شد، توی نتیجه می‌آید و تست شکست می‌خورد
            results.append(repr(error))
        finally:
            # هر Thread اتصال دیتابیس خودش را دارد و باید ببندد،
            # وگرنه پاک‌سازی دیتابیس تستی آخر تست گیر می‌کند
            connections.close_all()

    threads = [threading.Thread(target=worker, args=(a,)) for a in actions]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    return results


def client_for(user):
    # یک کلاینت تازه برای هر Thread (کلاینت بین Thread ها مشترک نیست)
    client = APIClient()
    client.force_authenticate(user=user)
    return client


def test_only_one_of_many_simultaneous_bookings_wins(doctor, service, future_day):
    patients = make_patients(THREADS)
    start = at(future_day, 9)

    def book(patient):
        # هر بیمار برای همان ساعت ۰۹:۰۰ نوبت می‌گیرد
        def action():
            response = client_for(patient).post("/api/appointments/", {
                "doctor": doctor.id,
                "service": service.id,
                "start_at": start.isoformat(),
            }, format="json")
            return response.status_code
        return action

    results = run_simultaneously([book(p) for p in patients])

    # دقیقاً یک نفر موفق می‌شود (۲۰۱) و بقیه رد می‌شوند (۴۰۰)
    assert sorted(results) == [201] + [400] * (THREADS - 1)
    # و فقط یک نوبت توی دیتابیس هست
    assert Appointment.objects.count() == 1


def test_only_one_of_two_simultaneous_reschedules_wins(doctor, service, future_day):
    first, second = make_patients(2)
    # دو نوبت جدا (۰۹:۰۰ و ۰۹:۳۰) که هر دو می‌خواهند به ۱۱:۰۰ بروند
    a = Appointment.objects.create(
        patient=first, doctor=doctor, service=service, start_at=at(future_day, 9)
    )
    b = Appointment.objects.create(
        patient=second, doctor=doctor, service=service, start_at=at(future_day, 9, 30)
    )
    target = at(future_day, 11)

    def move(patient, appointment):
        def action():
            response = client_for(patient).post(
                f"/api/appointments/{appointment.id}/reschedule/",
                {"start_at": target.isoformat()},
                format="json",
            )
            return response.status_code
        return action

    results = run_simultaneously([move(first, a), move(second, b)])

    # یکی موفق می‌شود (۲۰۰) و دیگری باید ۱۱:۰۰ را پر ببیند (۴۰۰)
    assert sorted(results) == [200, 400]
    # هیچ دو نوبتی روی ۱۱:۰۰ نیستند
    assert Appointment.objects.filter(start_at=target).count() == 1