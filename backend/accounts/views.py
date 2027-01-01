from django.db.models import Q
from drf_spectacular.types import OpenApiTypes
from drf_spectacular.utils import OpenApiParameter, extend_schema, extend_schema_view
from rest_framework import generics, permissions
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import User
from .permissions import IsReceptionist
from .serializers import (
    ChangePasswordSerializer,
    PatientCreateSerializer,
    PatientSerializer,
    RegisterSerializer,
    UserSerializer,
)


class RegisterView(generics.CreateAPIView):
    # CreateAPIView یعنی این ویو فقط درخواست POST می‌گیرد و یک رکورد جدید می‌سازد
    queryset = User.objects.all()

    # این serializer ورودی را چک می‌کند (مثلاً قوی بودن رمز) و کاربر را می‌سازد
    serializer_class = RegisterSerializer

    # ثبت‌نام باید برای همه باز باشد، حتی کسانی که هنوز وارد نشده‌اند
    permission_classes = [permissions.AllowAny]


class MeView(generics.RetrieveAPIView):
    # RetrieveAPIView یعنی فقط درخواست GET می‌گیرد و اطلاعات یک رکورد را برمی‌گرداند
    serializer_class = UserSerializer

    # آدرس id ندارد، پس خودمان می‌گوییم رکورد = کاربری که توکن او را فرستاده
    def get_object(self):
        return self.request.user


class ChangePasswordView(APIView):
    """POST /api/auth/change-password/ ← تغییر رمز کاربر واردشده (همه‌ی نقش‌ها)"""

    # دسترسی: فقط کاربر واردشده (تنظیم پیش‌فرض پروژه)

    @extend_schema(
        summary="تغییر رمز عبور",
        description=(
            "رمز کاربر واردشده را عوض می‌کند. رمز فعلی الزامی است. رمز جدید باید با رمز فعلی، "
            "نام کاربری و شماره‌ی تلفن فرق داشته باشد و چک قدرت رمز را رد کند. "
            "توکن‌های قبلی تا پایان عمرشان معتبر می‌مانند."
        ),
        request=ChangePasswordSerializer,
        responses={200: OpenApiTypes.OBJECT, 400: OpenApiTypes.OBJECT},
    )
    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"detail": "رمز عبور با موفقیت عوض شد."})


@extend_schema_view(
    get=extend_schema(
        summary="جستجوی بیمارها (منشی)",
        description="فهرست بیمارها، حداکثر ۵۰ نتیجه. با پارامتر search روی نام، نام خانوادگی، تلفن و نام کاربری جستجو می‌کند.",
        parameters=[
            OpenApiParameter(
                "search", OpenApiTypes.STR, OpenApiParameter.QUERY,
                required=False, description="بخشی از نام، نام خانوادگی یا تلفن",
            ),
        ],
    ),
    post=extend_schema(
        summary="ثبت بیمار جدید (منشی)",
        description=(
            "برای بیماری که حساب ندارد (مثلاً نوبت تلفنی). نام کاربری همان شماره‌ی تلفن است. "
            "اگر رمز داده نشود، رمز اولیه‌ی بیمار همان شماره‌ی تلفنش می‌شود "
            "(برای استفاده‌ی واقعی باید بیمار بعداً رمزش را عوض کند)."
        ),
    ),
)
class PatientListCreateView(generics.ListCreateAPIView):
    """
    GET  /api/patients/?search=...  ← جستجوی بیمار
    POST /api/patients/             ← ساخت بیمار جدید
    فقط منشی (و مدیر)
    """

    permission_classes = [IsReceptionist]

    def get_serializer_class(self):
        # برای ساخت، serializer ی ورودی؛ برای لیست، serializer ی نمایش
        if self.request.method == "POST":
            return PatientCreateSerializer
        return PatientSerializer

    def get_queryset(self):
        # موقع ساخت مستندات Swagger درخواست واقعی نداریم، پس خالی برمی‌گردانیم
        if getattr(self, "swagger_fake_view", False):
            return User.objects.none()

        # فقط کاربرانی که نقششان بیمار است، مرتب‌شده بر اساس نام خانوادگی
        queryset = User.objects.filter(role=User.Role.PATIENT).order_by(
            "last_name", "first_name", "id"
        )

        # اگر عبارت جستجو داده شده، روی چهار فیلد دنبالش می‌گردیم (icontains: بدون حساسیت به حروف)
        term = self.request.query_params.get("search", "").strip()
        if term:
            queryset = queryset.filter(
                Q(first_name__icontains=term)
                | Q(last_name__icontains=term)
                | Q(phone__icontains=term)
                | Q(username__icontains=term)
            )

        # برای اینکه جواب سنگین نشود، حداکثر ۵۰ نتیجه
        return queryset[:50]
