from django.urls import path

# این دو ویو از کتابخانه‌ی simplejwt هستند و خودمان ننوشته‌ایم‌شان:
# TokenObtainPairView: نام کاربری و رمز می‌گیرد و دو توکن (access و refresh) برمی‌گرداند
# TokenRefreshView: با refresh یک access جدید می‌دهد، بدون اینکه کاربر دوباره رمز بزند
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import ChangePasswordView, MeView, RegisterView

# هر path سه چیز دارد: آدرس، ویوی مربوطه، و یک اسم برای ارجاع در جاهای دیگر
urlpatterns = [
    # ثبت‌نام: POST به /api/auth/register/
    path("register/", RegisterView.as_view(), name="register"),

    # ورود: POST به /api/auth/login/ و دریافت توکن‌ها
    path("login/", TokenObtainPairView.as_view(), name="login"),

    # تمدید توکن: POST به /api/auth/refresh/
    path("refresh/", TokenRefreshView.as_view(), name="token-refresh"),

    # اطلاعات کاربر واردشده: GET به /api/auth/me/ (با توکن)
    path("me/", MeView.as_view(), name="me"),

    # تغییر رمز: POST به /api/auth/change-password/ (با توکن)
    path("change-password/", ChangePasswordView.as_view(), name="change-password"),
]
