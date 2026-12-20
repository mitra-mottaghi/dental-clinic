import { useEffect, useState } from 'react'

// تابع کمکی: یک آدرس API را می‌خواند و JSON آن را برمی‌گرداند
async function getJson(url) {
  const response = await fetch(url)
  if (!response.ok) {
    throw new Error(`خطا در دریافت اطلاعات (${response.status})`)
  }
  return response.json()
}

export default function App() {
  // سه حالت صفحه: خدمات، دکترها، و خطا (اگر چیزی خراب شد)
  const [services, setServices] = useState([])
  const [doctors, setDoctors] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  // این کد یک بار، وقتی صفحه باز می‌شود اجرا می‌شود
  useEffect(() => {
    Promise.all([getJson('/api/services/'), getJson('/api/doctors/')])
      .then(([servicesData, doctorsData]) => {
        setServices(servicesData)
        setDoctors(doctorsData)
      })
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  return (
    <div className="page">
      <h1 className="header">کلینیک دندانپزشکی</h1>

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
