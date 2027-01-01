from datetime import datetime, time, timedelta

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from appointments.models import Appointment
from clinic.models import Doctor, Service, WorkingHours

# رمز دکترها و منشی دمو. فقط برای نمایش پروژه است، نه استفاده‌ی واقعی.
# رمز بیمارهای دمو همان شماره‌ی تلفن خودشان است (پایین‌تر در make_user)
DEMO_PASSWORD = "DemoPass12345x"

# خدمت‌ها: (نام، مدت به دقیقه)
SERVICES = [
    ("چکاپ روتین", 30),
    ("جرم‌گیری و برساژ", 30),
    ("بلیچینگ (سفید کردن)", 60),
    ("عصب‌کشی", 90),
]

# دکترها: (نام کاربری، نام، نام خانوادگی، تخصص، خدمت‌هایی که انجام می‌دهد، ساعت کاری)
# روز هفته مثل پایتون: دوشنبه=0، سه‌شنبه=1، چهارشنبه=2، پنجشنبه=3، شنبه=5، یکشنبه=6
DOCTORS = [
    (
        "demo_dr_alavi", "مریم", "علوی", "ارتودنسی",
        ["چکاپ روتین", "جرم‌گیری و برساژ", "بلیچینگ (سفید کردن)"],
        [(5, time(9), time(13)), (0, time(9), time(13)), (2, time(9), time(13))],
    ),
    (
        "demo_dr_rezaei", "امیر", "رضایی", "دندانپزشک عمومی",
        ["چکاپ روتین", "جرم‌گیری و برساژ", "عصب‌کشی"],
        [(6, time(14), time(18)), (1, time(14), time(18)), (3, time(9), time(13))],
    ),
    (
        "demo_dr_hosseini", "سارا", "حسینی", "دندانپزشک کودکان",
        ["چکاپ روتین", "جرم‌گیری و برساژ"],
        [(5, time(14), time(18)), (6, time(9), time(13))],
    ),
]

# بیمارها: (نام، نام خانوادگی، شماره‌ی تلفن). نام کاربری و رمز هر بیمار همان تلفنش است
PATIENTS = [
    ("علی", "کریمی", "09120000001"),
    ("زهرا", "احمدی", "09120000002"),
    ("حسین", "موسوی", "09120000003"),
    ("نگین", "صادقی", "09120000004"),
    ("رضا", "جعفری", "09120000005"),
]


def make_user(username, first_name, last_name, role, phone="", password=DEMO_PASSWORD):
    # اگر این کاربر از قبل هست، دوباره نمی‌سازیمش (برای اینکه اجرای مجدد بی‌خطر باشد)
    user, created = User.objects.get_or_create(
        username=username,
        defaults={
            "first_name": first_name,
            "last_name": last_name,
            "role": role,
            "phone": phone,
        },
    )
    if created:
        # رمز باید با set_password هش شود، نه مستقیم ذخیره
        user.set_password(password)
        user.save()
    return user, created


def next_working_day(doctor):
    """اولین روز آینده (از فردا تا ۱۴ روز بعد) که دکتر ساعت کاری دارد و ساعت شروعش."""
    today = timezone.localdate()
    for offset in range(1, 15):
        day = today + timedelta(days=offset)
        window = doctor.working_hours.filter(weekday=day.weekday()).first()
        if window:
            return day, window.start_time
    return None, None


class Command(BaseCommand):
    help = "ساخت داده‌ی نمایشی: خدمات، دکترها، منشی، بیمارها و چند نوبت"

    # atomic: یا همه‌چیز ساخته می‌شود یا هیچ‌چیز (اگر وسط کار خطایی شد، نیمه‌کاره نمی‌ماند)
    @transaction.atomic
    def handle(self, *args, **options):
        # --- خدمات ---
        services = {}
        for name, minutes in SERVICES:
            service, _ = Service.objects.get_or_create(
                name=name, defaults={"duration_minutes": minutes}
            )
            services[name] = service

        # --- دکترها و ساعت کاری ---
        doctors = []
        for username, first, last, specialty, service_names, schedule in DOCTORS:
            user, _ = make_user(username, first, last, User.Role.DOCTOR)
            doctor, _ = Doctor.objects.get_or_create(
                user=user, defaults={"specialty": specialty}
            )
            # خدمت‌های دکتر را با لیست بالا یکی می‌کنیم
            doctor.services.set([services[n] for n in service_names])
            for weekday, start, end in schedule:
                WorkingHours.objects.get_or_create(
                    doctor=doctor, weekday=weekday, start_time=start, end_time=end
                )
            doctors.append(doctor)

        # --- منشی ---
        make_user("demo_reception", "نرگس", "احمدی", User.Role.RECEPTIONIST)

        # --- بیمارها: نام کاربری = شماره‌ی تلفن و رمز هم همان شماره‌ی تلفن،
        # مثل بیماری که منشی ثبت می‌کند ---
        patients = []
        for first, last, phone in PATIENTS:
            user, _ = make_user(
                phone, first, last, User.Role.PATIENT, phone=phone, password=phone
            )
            patients.append(user)

        # --- چند نوبت آینده ---
        tz = timezone.get_current_timezone()
        created_appointments = 0
        for index, doctor in enumerate(doctors):
            # اگر این دکتر از قبل نوبت فعال آینده دارد، دوباره نوبت نمی‌سازیم
            has_future = (
                Appointment.objects.filter(doctor=doctor, start_at__gt=timezone.now())
                .exclude(status=Appointment.Status.CANCELLED)
                .exists()
            )
            if has_future:
                continue

            day, start_time = next_working_day(doctor)
            if day is None:
                continue

            first_start = timezone.make_aware(datetime.combine(day, start_time), tz)
            service = doctor.services.order_by("duration_minutes").first()

            # دو نوبت پشت‌سرهم، با دو بیمار مختلف: یکی تأییدشده، یکی در انتظار
            Appointment.objects.create(
                patient=patients[index % len(patients)],
                doctor=doctor,
                service=service,
                start_at=first_start,
                status=Appointment.Status.CONFIRMED,
            )
            Appointment.objects.create(
                patient=patients[(index + 1) % len(patients)],
                doctor=doctor,
                service=service,
                start_at=first_start + timedelta(hours=1),
                status=Appointment.Status.PENDING,
            )
            created_appointments += 2

        self.stdout.write(self.style.SUCCESS("داده‌ی دمو آماده است."))
        self.stdout.write(
            f"خدمات: {Service.objects.count()} | دکترها: {Doctor.objects.count()} | "
            f"بیمارها: {User.objects.filter(role=User.Role.PATIENT).count()} | "
            f"نوبت‌های تازه‌ساخته: {created_appointments}"
        )
        self.stdout.write(f"رمز دکترها و منشی دمو: {DEMO_PASSWORD}")
        self.stdout.write("رمز هر بیمار دمو: همان شماره‌ی تلفنش")
