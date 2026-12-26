import { useEffect, useState } from 'react'
import { api } from './api'
import { useAuth } from './AuthContext'
import { daysFrom, formatDateTime } from './dates'
import './appointments.css'
import './staff.css'

// اسم فارسی وضعیت‌ها برای نمایش
const STATUS_LABELS = {
  pending: 'در انتظار تأیید',
  confirmed: 'تأییدشده',
  cancelled: 'لغوشده',
  completed: 'انجام‌شده',
}

// گزینه‌های فیلتر وضعیت: [مقدار برای API، متن نمایشی]
const STATUS_OPTIONS = [
  ['', 'همه‌ی وضعیت‌ها'],
  ['pending', 'در انتظار تأیید'],
  ['confirmed', 'تأییدشده'],
  ['cancelled', 'لغوشده'],
  ['completed', 'انجام‌شده'],
]

// کارت یک نوبت با دکمه‌های مخصوص دکتر و منشی.
// canCancel فقط برای منشی و مدیر true است (دکتر اجازه‌ی لغو ندارد)
function StaffCard({ item, canCancel, onChanged }) {
  const [askCancel, setAskCancel] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  // این‌ها فقط برای نشان دادن یا پنهان کردن دکمه‌هاست؛ قانون اصلی را سرور چک می‌کند
  const started = new Date(item.start_at) <= new Date()
  const canConfirm = item.status === 'pending'
  const canComplete = item.status === 'confirmed' && started
  const waitingToStart = item.status === 'confirmed' && !started
  const canCancelNow = canCancel && (item.status === 'pending' || item.status === 'confirmed')

  // یک درخواست POST می‌فرستد؛ اگر موفق بود، کارت با نسخه‌ی تازه‌ی سرور عوض می‌شود
  async function run(path, body) {
    setBusy(true)
    setError('')
    try {
      const updated = await api(path, { method: 'POST', body })
      onChanged(updated)
      setAskCancel(false)
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card appt-card">
      <div className="appt-head">
        <div>
          <h3 className="patient-name">{item.patient_name}</h3>
          <span className="muted">
            {item.service_name} | دکتر {item.doctor_name}
          </span>
        </div>
        <span className={`status status-${item.status}`}>
          {STATUS_LABELS[item.status] ?? item.status}
        </span>
      </div>

      <p className="appt-time">{formatDateTime(item.start_at)}</p>

      {waitingToStart && (
        <p className="muted">
          زمان نوبت هنوز نرسیده است؛ بعد از شروع می‌توانید «انجام شد» را بزنید.
        </p>
      )}

      {(canConfirm || canComplete || canCancelNow) && !askCancel && (
        <div className="actions-row">
          {canConfirm && (
            <button
              className="btn btn-ok"
              disabled={busy}
              onClick={() => run(`/api/appointments/${item.id}/status/`, { status: 'confirmed' })}
            >
              تأیید نوبت
            </button>
          )}
          {canComplete && (
            <button
              className="btn btn-ok"
              disabled={busy}
              onClick={() => run(`/api/appointments/${item.id}/status/`, { status: 'completed' })}
            >
              انجام شد
            </button>
          )}
          {canCancelNow && (
            <button
              className="btn btn-ghost btn-danger"
              disabled={busy}
              onClick={() => setAskCancel(true)}
            >
              لغو نوبت
            </button>
          )}
        </div>
      )}

      {/* پرسش تأیید لغو */}
      {askCancel && (
        <div className="appt-panel">
          <p>مطمئنید که این نوبت لغو شود؟</p>
          <div className="actions-row">
            <button
              className="btn btn-danger"
              disabled={busy}
              onClick={() => run(`/api/appointments/${item.id}/cancel/`)}
            >
              {busy ? 'در حال لغو...' : 'بله، لغو شود'}
            </button>
            <button className="btn btn-ghost" disabled={busy} onClick={() => setAskCancel(false)}>
              انصراف
            </button>
          </div>
        </div>
      )}

      {error && <div className="error">{error}</div>}
    </div>
  )
}

export default function StaffAppointments() {
  const { user } = useAuth()
  const isReception = user.role === 'receptionist' || user.role === 'admin'

  // روزها از امروز تا ۱۳ روز بعد (برای دکتر و منشی «امروز» مهم است، برخلاف بیمار)
  const [days] = useState(() => daysFrom(0, 14))
  const [date, setDate] = useState(days[0].iso) // '' یعنی همه‌ی روزها
  const [status, setStatus] = useState('')

  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // هر وقت روز یا وضعیت عوض شد، لیست را از سرور می‌گیریم.
  // دکتر فقط نوبت‌های خودش را می‌گیرد و منشی همه را؛ این را خود سرور بر اساس نقش تعیین می‌کند.
  // متغیر cancelled جلوی نمایش جواب قدیمی را می‌گیرد، وقتی کاربر سریع فیلتر را عوض کرده
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError('')

    const query = new URLSearchParams()
    if (date) query.set('date', date)
    if (status) query.set('status', status)
    const suffix = query.toString() ? `?${query}` : ''

    api(`/api/appointments/${suffix}`)
      .then((data) => {
        if (!cancelled) setItems(data)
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
  }, [date, status])

  // بعد از هر تغییر، فقط همان یک نوبت را با نسخه‌ی تازه‌ی سرور عوض می‌کنیم
  function replaceItem(updated) {
    setItems((list) => list.map((x) => (x.id === updated.id ? updated : x)))
  }

  return (
    <div>
      <h2 className="section-title">
        {isReception ? 'نوبت‌های کلینیک' : 'برنامه‌ی نوبت‌های من'}
      </h2>

      {/* نوار روزها: «همه» و امروز تا ۱۳ روز بعد */}
      <div className="date-strip">
        <button
          type="button"
          className={date === '' ? 'date-btn all selected' : 'date-btn all'}
          onClick={() => setDate('')}
        >
          <strong>همه</strong>
        </button>
        {days.map((item) => (
          <button
            key={item.iso}
            type="button"
            className={item.iso === date ? 'date-btn selected' : 'date-btn'}
            onClick={() => setDate(item.iso)}
          >
            <span className="muted">{item.weekday}</span>
            <strong>{item.day}</strong>
            <span>{item.month}</span>
          </button>
        ))}
      </div>

      <div className="filters">
        <select
          className="select"
          value={status}
          onChange={(event) => setStatus(event.target.value)}
        >
          {STATUS_OPTIONS.map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
        {!loading && !error && <span className="muted">{items.length} نوبت</span>}
      </div>

      {loading && <p className="muted">در حال بارگذاری...</p>}
      {error && <div className="error">{error}</div>}
      {!loading && !error && items.length === 0 && (
        <p className="muted">نوبتی با این فیلتر پیدا نشد.</p>
      )}

      <div className="appt-list">
        {items.map((item) => (
          <StaffCard
            key={item.id}
            item={item}
            canCancel={isReception}
            onChanged={replaceItem}
          />
        ))}
      </div>
    </div>
  )
}
