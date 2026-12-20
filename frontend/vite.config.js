import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// تنظیمات Vite: ابزاری که پروژه را اجرا و می‌سازد
export default defineConfig({
  // افزونه‌ی React: فایل‌های jsx را می‌فهمد
  plugins: [react()],
  server: {
    port: 5173,
    // هر درخواستی که با /api شروع شود، به سرور Django (پورت ۸۰۰۰) فرستاده می‌شود.
    // با این کار مرورگر فکر می‌کند همه‌چیز از یک آدرس است و مشکل CORS پیش نمی‌آید
    proxy: {
      '/api': 'http://127.0.0.1:8000',
    },
  },
})
