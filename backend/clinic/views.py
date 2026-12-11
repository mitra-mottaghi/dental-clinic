from rest_framework import generics, permissions

from .models import Doctor, Service
from .serializers import DoctorSerializer, ServiceSerializer


class ServiceListView(generics.ListAPIView):
    # ListAPIView یعنی فقط GET می‌گیرد و لیستی از رکوردها را برمی‌گرداند
    serializer_class = ServiceSerializer

    # لیست خدمات برای همه باز است (حتی کسی که هنوز وارد نشده)
    permission_classes = [permissions.AllowAny]

    # فقط خدمات فعال را نشان می‌دهیم
    queryset = Service.objects.filter(is_active=True)


class DoctorListView(generics.ListAPIView):
    serializer_class = DoctorSerializer
    permission_classes = [permissions.AllowAny]

    def get_queryset(self):
        # select_related و prefetch_related فقط برای سرعت‌اند:
        # به‌جای اینکه برای هر دکتر جداگانه از دیتابیس بپرسیم، همه را یکجا می‌گیریم
        queryset = (
            Doctor.objects.filter(is_active=True)
            .select_related("user")
            .prefetch_related("services")
        )

        # فیلتر اختیاری: /doctors/?service=3 فقط دکترهایی را می‌دهد که خدمت شماره‌ی ۳ را انجام می‌دهند
        # این همان مرحله‌ی «انتخاب پزشک» بعد از «انتخاب خدمت» توی طرح توست
        service_id = self.request.query_params.get("service")
        if service_id:
            queryset = queryset.filter(services__id=service_id)

        return queryset