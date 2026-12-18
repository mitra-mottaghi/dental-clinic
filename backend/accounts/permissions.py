from rest_framework.permissions import BasePermission

from .models import User

# هر کلاس دسترسی یک تابع has_permission دارد که True یا False برمی‌گرداند.
# ویوها با نوشتن permission_classes = [IsReceptionist] می‌گویند چه کسی اجازه دارد.


def _has_role(request, *roles):
    # کمکی: کاربر واردشده باشد و نقشش جزو نقش‌های مجاز باشد
    user = request.user
    return bool(user and user.is_authenticated and user.role in roles)


class IsPatient(BasePermission):
    """فقط بیمار"""

    def has_permission(self, request, view):
        return _has_role(request, User.Role.PATIENT)


class IsDoctor(BasePermission):
    """فقط دندانپزشک"""

    def has_permission(self, request, view):
        return _has_role(request, User.Role.DOCTOR)


class IsReceptionist(BasePermission):
    """فقط منشی (مدیر هم همه‌ی کارهای منشی را می‌تواند بکند)"""

    def has_permission(self, request, view):
        return _has_role(request, User.Role.RECEPTIONIST, User.Role.ADMIN)


class IsDoctorOrReceptionist(BasePermission):
    """دکتر یا منشی (یا مدیر): برای کارهایی مثل تغییر وضعیت نوبت"""

    def has_permission(self, request, view):
        return _has_role(
            request, User.Role.DOCTOR, User.Role.RECEPTIONIST, User.Role.ADMIN
        )