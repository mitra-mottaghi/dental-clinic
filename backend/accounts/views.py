from rest_framework import generics, permissions

from .models import User
from .serializers import RegisterSerializer, UserSerializer


class RegisterView(generics.CreateAPIView):
    # CreateAPIView یعنی این ویو فقط درخواست POST می‌گیرد و یک رکورد جدید می‌سازد
    queryset = User.objects.all()

    # این serializer ورودی را چک می‌کند (مثلاً قوی بودن رمز) و کاربر را می‌سازد
    serializer_class = RegisterSerializer

    # ثبت‌نام باید برای همه باز باشد، حتی کسانی که هنوز وارد نشده‌اند
    # (بدون این خط، تنظیم پیش‌فرض ما می‌گوید فقط کاربران واردشده اجازه دارند)
    permission_classes = [permissions.AllowAny]


class MeView(generics.RetrieveAPIView):
    # RetrieveAPIView یعنی فقط درخواست GET می‌گیرد و اطلاعات یک رکورد را برمی‌گرداند
    serializer_class = UserSerializer

    # معمولاً ویوهای Retrieve از روی id توی آدرس رکورد را پیدا می‌کنند.
    # اینجا آدرس id ندارد، پس خودمان می‌گوییم رکورد = کاربری که توکن او را فرستاده
    def get_object(self):
        return self.request.user