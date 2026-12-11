from django.contrib import admin

# include یعنی «آدرس‌های یک فایل urls دیگر را اینجا وصل کن»
from django.urls import include, path

urlpatterns = [
    # پنل مدیریت جنگو که قبلاً باهاش کار کردیم
    path("admin/", admin.site.urls),

    # همه‌ی آدرس‌های accounts/urls.py با پیشوند api/auth/ شروع می‌شن.
    # مثلاً register/ می‌شود: /api/auth/register/
    path("api/auth/", include("accounts.urls")),
]