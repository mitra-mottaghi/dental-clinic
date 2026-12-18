from django.contrib import admin

# include یعنی «آدرس‌های یک فایل urls دیگر را اینجا وصل کن»
from django.urls import include, path

# این دو ویو از drf-spectacular هستند و مستندات Swagger را می‌سازند
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

# ویوی بیمارها را مستقیم اینجا وصل می‌کنیم تا آدرسش /api/patients/ بشود
from accounts.views import PatientListCreateView

urlpatterns = [
    # پنل مدیریت جنگو
    path("admin/", admin.site.urls),

    # ثبت‌نام، ورود و اطلاعات کاربر: /api/auth/register/ و ...
    path("api/auth/", include("accounts.urls")),

    # جستجو و ثبت بیمار توسط منشی: /api/patients/
    path("api/patients/", PatientListCreateView.as_view(), name="patients"),

    # لیست خدمات و دکترها: /api/services/ و /api/doctors/
    path("api/", include("clinic.urls")),

    # ساعت‌های خالی و نوبت‌ها: /api/slots/ و /api/appointments/
    path("api/", include("appointments.urls")),

    # فایل خام مستندات API (JSON/YAML)
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),

    # صفحه‌ی Swagger
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
]