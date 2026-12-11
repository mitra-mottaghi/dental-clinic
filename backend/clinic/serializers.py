from rest_framework import serializers

from .models import Doctor, Service


class ServiceSerializer(serializers.ModelSerializer):
    # تبدیل مدل Service به JSON: فقط فیلدهایی که کلاینت لازم دارد
    class Meta:
        model = Service
        fields = ("id", "name", "duration_minutes")


class DoctorSerializer(serializers.ModelSerializer):
    # فیلدی که توی مدل نیست و خودمان با تابع get_full_name حساب می‌کنیم
    full_name = serializers.SerializerMethodField()

    # خدمات هر دکتر به‌صورت لیستی از ServiceSerializer نمایش داده می‌شود.
    # read_only یعنی از این API نمی‌شود خدمات دکتر را تغییر داد
    services = ServiceSerializer(many=True, read_only=True)

    class Meta:
        model = Doctor
        fields = ("id", "full_name", "specialty", "services")

    def get_full_name(self, obj):
        # اگر نام و نام خانوادگی خالی بود، نام کاربری را نشان می‌دهیم
        return obj.user.get_full_name() or obj.user.username