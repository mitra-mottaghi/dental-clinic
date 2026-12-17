from django.contrib import admin

# include یعنی «آدرس‌های یک فایل urls دیگر را اینجا وصل کن»
from django.urls import include, path

# این دو ویو از drf-spectacular هستند:
# SpectacularAPIView: فایل خام مستندات (OpenAPI schema) را می‌دهد
# SpectacularSwaggerView: همان فایل را به یک صفحه‌ی تعاملی تبدیل می‌کند
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    # پنل مدیریت جنگو
    path("admin/", admin.site.urls),

    # ثبت‌نام، ورود و اطلاعات کاربر: /api/auth/register/ و ...
    path("api/auth/", include("accounts.urls")),

    # لیست خدمات و دکترها: /api/services/ و /api/doctors/
    path("api/", include("clinic.urls")),

    # ساعت‌های خالی و نوبت‌ها: /api/slots/ و /api/appointments/
    path("api/", include("appointments.urls")),

    # فایل خام مستندات API (JSON/YAML)
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),

    # صفحه‌ی Swagger: همه‌ی آدرس‌ها را نشان می‌دهد و می‌شود از همان‌جا امتحانشان کرد
    path(
        "api/docs/",
        SpectacularSwaggerView.as_view(url_name="schema"),
        name="swagger-ui",
    ),
]
