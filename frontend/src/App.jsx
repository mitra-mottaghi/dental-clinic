import { useEffect, useState } from 'react'
import { api } from './api'
import { AuthProvider, useAuth } from './AuthContext'
import AuthPage from './AuthPage'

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

  const [services, setServices] = useState([])
  const [doctors, setDoctors] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  // یک بار، وقتی صفحه باز می‌شود. لیست خدمات و دکترها عمومی است، پس auth: false
  useEffect(() => {
    Promise.all([
      api('/api/services/', { auth: false }),
      api('/api/doctors/', { auth: false }),
    ])
      .then(([servicesData, doctorsData]) => {
        setServices(servicesData)
        setDoctors(doctorsData)
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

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

      {loading && <p className="muted">در حال بارگذاری...</p>}
      {error && <div className="error">{error}</div>}

      {!loading && !error && (
        <>
          <h2 className="section-title">خدمات</h2>
          <div className="grid">
            {services.map((service) => (
              <div className="card" key={service.id}>
                <h3>{service.name}</h3>
                <span className="muted">{service.duration_minutes} دقیقه</span>
              </div>
            ))}
          </div>

          <h2 className="section-title">پزشکان</h2>
          <div className="grid">
            {doctors.map((doctor) => (
              <div className="card" key={doctor.id}>
                <h3>دکتر {doctor.full_name}</h3>
                <span className="muted">{doctor.specialty}</span>
              </div>
            ))}
          </div>
        </>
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
