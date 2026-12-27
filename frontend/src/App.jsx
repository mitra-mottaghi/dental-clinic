import { useState } from 'react'
import { AuthProvider, useAuth } from './AuthContext'
import AuthPage from './AuthPage'
import BookingPage from './BookingPage'
import MyAppointments from './MyAppointments'
import PatientsPage from './PatientsPage'
import StaffAppointments from './StaffAppointments'

// اسم فارسی نقش‌ها برای نمایش
const ROLE_LABELS = {
  patient: 'بیمار',
  doctor: 'دندانپزشک',
  receptionist: 'منشی',
  admin: 'مدیر',
}

// صفحه‌ی بیمار: دو تب، «رزرو نوبت» و «نوبت‌های من».
// با عوض کردن تب، کامپوننت قبلی بسته می‌شود و تب جدید لیستش را تازه از سرور می‌گیرد
function PatientArea() {
  const [tab, setTab] = useState('book') // 'book' یا 'mine'

  return (
    <>
      <div className="tabs">
        <button
          type="button"
          className={tab === 'book' ? 'tab active' : 'tab'}
          onClick={() => setTab('book')}
        >
          رزرو نوبت
        </button>
        <button
          type="button"
          className={tab === 'mine' ? 'tab active' : 'tab'}
          onClick={() => setTab('mine')}
        >
          نوبت‌های من
        </button>
      </div>
      {tab === 'book' ? <BookingPage /> : <MyAppointments />}
    </>
  )
}

// صفحه‌ی دکتر و منشی.
// دکتر فقط لیست نوبت‌های خودش را دارد؛ منشی و مدیر یک تب «بیماران» هم دارند
function StaffArea() {
  const { user } = useAuth()
  const [tab, setTab] = useState('appointments') // 'appointments' یا 'patients'
  const isReception = user.role === 'receptionist' || user.role === 'admin'

  if (!isReception) return <StaffAppointments />

  return (
    <>
      <div className="tabs">
        <button
          type="button"
          className={tab === 'appointments' ? 'tab active' : 'tab'}
          onClick={() => setTab('appointments')}
        >
          نوبت‌ها
        </button>
        <button
          type="button"
          className={tab === 'patients' ? 'tab active' : 'tab'}
          onClick={() => setTab('patients')}
        >
          بیماران
        </button>
      </div>
      {tab === 'appointments' ? <StaffAppointments /> : <PatientsPage />}
    </>
  )
}

// صفحه‌ی اصلی بعد از ورود
function Home() {
  const { user, logout } = useAuth()

  // اگر نام نداشت (مثلاً با نام کاربری ساخته شده)، نام کاربری را نشان می‌دهیم
  const displayName = `${user.first_name} ${user.last_name}`.trim() || user.username

  // دکتر، منشی و مدیر همه لیست نوبت‌ها را می‌بینند؛ سرور بر اساس نقش، فقط نوبت‌های مجاز را می‌دهد
  const isStaff = ['doctor', 'receptionist', 'admin'].includes(user.role)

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

      {user.role === 'patient' && <PatientArea />}
      {isStaff && <StaffArea />}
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
