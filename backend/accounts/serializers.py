import re

from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

from .models import User


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])

    class Meta:
        model = User
        fields = ("id", "username", "password", "first_name", "last_name", "phone")

    def create(self, validated_data):
        # نقش همیشه «بیمار» است؛ کاربر نمی‌تواند نقش خودش را تعیین کند
        return User.objects.create_user(role=User.Role.PATIENT, **validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name", "phone", "role")
        read_only_fields = fields


class PatientSerializer(serializers.ModelSerializer):
    # شکل نمایش یک بیمار توی لیست و جستجوی منشی (فقط خواندنی)
    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name", "phone")
        read_only_fields = fields


class PatientCreateSerializer(serializers.ModelSerializer):
    # رمز اختیاری است. write_only یعنی هیچ‌وقت توی جواب برنمی‌گردد.
    # اگر منشی رمز ندهد، رمز اولیه‌ی بیمار همان شماره‌ی تلفنش می‌شود (در create)
    password = serializers.CharField(
        write_only=True,
        required=False,
        allow_blank=True,
        validators=[validate_password],
    )

    class Meta:
        model = User
        fields = ("id", "username", "first_name", "last_name", "phone", "password")
        # id و username را سرور تعیین می‌کند (username همان شماره‌ی تلفن است)
        read_only_fields = ("id", "username")
        # این سه فیلد توی مدل اختیاری‌اند، ولی برای بیمار جدید الزامی‌شان می‌کنیم
        extra_kwargs = {
            "first_name": {"required": True, "allow_blank": False},
            "last_name": {"required": True, "allow_blank": False},
            "phone": {"required": True, "allow_blank": False},
        }

    def validate_phone(self, value):
        value = value.strip()

        # فقط رقم، بین ۱۰ تا ۱۵ رقم (مثل 09121234567)
        if not re.fullmatch(r"\d{10,15}", value):
            raise serializers.ValidationError(
                "شماره‌ی تلفن باید فقط شامل رقم (۱۰ تا ۱۵ رقم) باشد."
            )

        # چون نام کاربری همین شماره می‌شود، نباید قبلاً ثبت شده باشد
        if User.objects.filter(phone=value).exists() or User.objects.filter(username=value).exists():
            raise serializers.ValidationError("این شماره قبلاً ثبت شده است.")
        return value

    def create(self, validated_data):
        # رمز را جدا می‌کنیم تا مستقیم توی مدل ذخیره نشود (باید هش شود)
        password = validated_data.pop("password", "")

        user = User(
            username=validated_data["phone"],  # نام کاربری = شماره‌ی تلفن
            role=User.Role.PATIENT,            # نقش همیشه بیمار است
            **validated_data,
        )
        # اگر منشی رمز نداده، رمز اولیه همان شماره‌ی تلفن است. این رمز عمداً از چک قدرت
        # رد نمی‌شود (چون شماره‌ی تلفن همیشه آن را رد می‌کند)؛ رمزی که منشی خودش بدهد
        # همچنان چک می‌شود. set_password رمز را هش می‌کند
        user.set_password(password or validated_data["phone"])
        user.save()
        return user
