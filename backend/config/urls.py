from django.contrib import admin

# include یعنی «آدرس‌های یک فایل urls دیگر را اینجا وصل کن»
from django.urls import include, path

urlpatterns = [
    # پنل مدیریت جنگو
    path("admin/", admin.site.urls),

    # ثبت‌نام، ورود و اطلاعات کاربر: /api/auth/register/ و ...
    path("api/auth/", include("accounts.urls")),

    # لیست خدمات و دکترها: /api/services/ و /api/doctors/
    path("api/", include("clinic.urls")),

    # ساعت‌های خالی و نوبت‌ها: /api/slots/ و /api/appointments/
    path("api/", include("appointments.urls")),
]