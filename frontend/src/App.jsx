import { AuthProvider, useAuth } from './AuthContext'
import AuthPage from './AuthPage'
import BookingPage from './BookingPage'

// اسم فارسی نقش‌ها برای نمایش
const ROLE_LABELS = {
  patient: 'بیمار',
  doctor: 'دندانپزشک',
  receptionist: 'منشی',
  admin: 'مدیر',
}

// صفحه‌ی اصلی بعد از ورود
function Home() {
  const { user, logout } = useAuth()

  // اگر نام نداشت (مثلاً با نام کاربری ساخته شده)، نام کاربری را نشان می‌دهیم
  const displayName = `${user.first_name} ${user.last_name}`.trim() || user.username

  return (
    <div className="page">
      <div className="topbar">
        <h1 className="header">کلینیک دندانپزشکی</h1>
        <div className="user-box">
          <span>
            {displayName} <span className="badge">{ROLE_LABELS[user.role] ?? user.role}</span>
          </span>
          <button className="btn btn-ghost" onClick={logout}>
            خروج
          </button>
        </div>
      </div>

      {/* فرم رزرو فقط برای بیمار است؛ پنل منشی و دکتر در قدم‌های بعد ساخته می‌شود */}
      {user.role === 'patient' ? (
        <BookingPage />
      ) : (
        <div className="card">
          <p>
            پنل {ROLE_LABELS[user.role] ?? user.role} به‌زودی اضافه می‌شود. فعلاً این بخش فقط برای
            بیماران فعال است.
          </p>
        </div>
      )}
    </div>
  )
}

// تصمیم می‌گیرد کدام صفحه نشان داده شود: بارگذاری، ورود یا صفحه‌ی اصلی
function Shell() {
  const { user, loading } = useAuth()

  if (loading) {
    return (
      <div className="page">
        <p className="muted">در حال بارگذاری...</p>
      </div>
    )
  }
  return user ? <Home /> : <AuthPage />
}

export default function App() {
  return (
    <AuthProvider>
      <Shell />
    </AuthProvider>
  )
}
