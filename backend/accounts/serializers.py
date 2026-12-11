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
