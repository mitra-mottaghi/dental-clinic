# ایمیج پایه: پایتون ۳.۱۳ نسخه‌ی سبک (slim) که همان نسخه‌ی خودمان است
FROM python:3.13-slim

# جلوگیری از ساخت فایل‌های .pyc و چاپ فوری لاگ‌ها روی ترمینال
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

# همه‌ی دستورهای بعدی داخل این پوشه‌ی کانتینر اجرا می‌شوند
WORKDIR /app

# اول فقط requirements.txt را کپی و نصب می‌کنیم.
# چون این فایل کم تغییر می‌کند، Docker این مرحله را کش می‌کند
# و با هر تغییر کد، دوباره همه‌ی کتابخانه‌ها را نصب نمی‌کند
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# بعد از نصب، بقیه‌ی کد پروژه را کپی می‌کنیم
COPY . .

# اعلام اینکه برنامه روی پورت ۸۰۰۰ گوش می‌دهد
EXPOSE 8000

# اجرای پروژه با gunicorn روی همه‌ی آدرس‌های داخل کانتینر
CMD ["gunicorn", "config.wsgi:application", "--bind", "0.0.0.0:8000"]
