import { useEffect, useState } from 'react'
import { api } from './api'
import BookingPage from './BookingPage'
import { toEnglishDigits } from './digits'
import './appointments.css'
import './patients.css'

// تب «ثبت نوبت» برای منشی: اول بیمار انتخاب می‌شود، بعد همان فرم رزرو برای او باز می‌شود.
// patient و onPatientChange از بیرون می‌آیند تا تب «بیماران» هم بتواند بیمار را از همان‌جا انتخاب کند
export default function StaffBooking({ patient, onPatientChange }) {
  // search: چیزی که تایپ شده. term: همان بعد از ۳۰۰ میلی‌ثانیه مکث (برای درخواست)
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')
  const [results, setResults] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // جستجوی زنده با مکث ۳۰۰ میلی‌ثانیه
  useEffect(() => {
    const timer = setTimeout(() => setTerm(search.trim()), 300)
    return () => clearTimeout(timer)
  }, [search])

  // لیست بیمارها فقط وقتی لازم است که هنوز بیماری انتخاب نشده
  useEffect(() => {
    if (patient) return
    let cancelled = false
    setLoading(true)
    setError('')
    const query = term ? `?search=${encodeURIComponent(toEnglishDigits(term))}` : ''
    api(`/api/patients/${query}`)
      .then((data) => {
        if (!cancelled) setResults(data)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [term, patient])

  // ---------- بیمار انتخاب شده: فرم رزرو ----------
  if (patient) {
    const name = `${patient.first_name} ${patient.last_name}`.trim() || patient.username
    return (
      <div>
        <div className="card patient-row">
          <span>
            ثبت نوبت برای: <strong>{name}</strong>
          </span>
          <span className="phone">{patient.phone || patient.username}</span>
          <button className="btn btn-ghost" onClick={() => onPatientChange(null)}>
            تغییر بیمار
          </button>
        </div>
        {/* key باعث می‌شود با عوض شدن بیمار، فرم از مرحله‌ی اول شروع شود */}
        <BookingPage
          key={patient.id}
          patient={patient}
          onFinish={() => onPatientChange(null)}
        />
      </div>
    )
  }

  // ---------- هنوز بیماری انتخاب نشده: جستجو و انتخاب ----------
  return (
    <div>
      <h2 className="section-title">برای کدام بیمار نوبت ثبت می‌کنید؟</h2>

      <div className="toolbar">
        <input
          className="search-input"
          type="search"
          placeholder="جستجو با نام یا تلفن..."
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
      </div>

      {loading && <p className="muted">در حال بارگذاری...</p>}
      {error && <div className="error">{error}</div>}
      {!loading && !error && results.length === 0 && (
        <p className="muted">
          بیماری با این مشخصات پیدا نشد. اگر بیمار جدید است، اول از تب «بیماران» ثبتش کنید.
        </p>
      )}

      <div className="appt-list">
        {results.map((item) => (
          <div className="card patient-row" key={item.id}>
            <strong>{`${item.first_name} ${item.last_name}`.trim() || item.username}</strong>
            <span className="phone">{item.phone || item.username}</span>
            <button className="btn" onClick={() => onPatientChange(item)}>
              انتخاب
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}
