import { useEffect, useState } from 'react'
import { api } from './api'
import { formatDateTime, nextDays } from './dates'
import './appointments.css'

// اسم فارسی وضعیت‌ها برای نمایش
const STATUS_LABELS = {
  pending: 'در انتظار تأیید',
  confirmed: 'تأییدشده',
  cancelled: 'لغوشده',
  completed: 'انجام‌شده',
}

// مهلت لغو و تغییر برای بیمار: ۲ ساعت قبل از شروع (همان قانون بک‌اند).
// این فقط برای نشان دادن یا پنهان کردن دکمه‌هاست؛ قانون اصلی را سرور چک می‌کند
const MODIFY_DEADLINE_MS = 2 * 60 * 60 * 1000

// انتخاب روز و ساعت خالی برای «تغییر ساعت» (برای همان پزشک و همان خدمت)
function SlotPicker({ doctorId, serviceId, selected, onSelect }) {
  const [days] = useState(() => nextDays(14))
  const [date, setDate] = useState('') // میلادی YYYY-MM-DD
  const [slots, setSlots] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  // هر وقت روز عوض شد، ساعت‌های خالی آن روز را از سرور می‌گیریم.
  // متغیر cancelled جلوی نمایش جواب قدیمی را می‌گیرد، وقتی کاربر سریع روزش را عوض کرده
  useEffect(() => {
    if (!date) return
    let cancelled = false
    setLoading(true)
    setSlots([])
    setError('')
    const query = new URLSearchParams({ doctor: doctorId, service: serviceId, date })
    api(`/api/slots/?${query}`, { auth: false })
      .then((data) => {
        if (!cancelled) setSlots(data.slots)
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
  }, [doctorId, serviceId, date])

  function chooseDate(iso) {
    setDate(iso)
    onSelect(null) // با عوض شدن روز، ساعت قبلی دیگر معتبر نیست
  }

  return (
    <>
      <div className="date-strip">
        {days.map((item) => (
          <button
            key={item.iso}
            type="button"
            className={item.iso === date ? 'date-btn selected' : 'date-btn'}
            onClick={() => chooseDate(item.iso)}
          >
            <span className="muted">{item.weekday}</span>
            <strong>{item.day}</strong>
            <span>{item.month}</span>
          </button>
        ))}
      </div>

      {error && <div className="error">{error}</div>}
      {date && loading && <p className="muted">در حال بارگذاری...</p>}
      {date && !loading && !error && slots.length === 0 && (
        <p className="muted">برای این روز ساعت خالی‌ای نیست. روز دیگری را امتحان کنید.</p>
      )}

      <div className="slots-grid">
        {slots.map((item) => (
          <button
            key={item.start}
            type="button"
            dir="ltr"
            className={selected?.start === item.start ? 'slot-btn selected' : 'slot-btn'}
            onClick={() => onSelect(item)}
          >
            {item.label}
          </button>
        ))}
      </div>
    </>
  )
}

// کارت یک نوبت، با دکمه‌های لغو و تغییر ساعت
function AppointmentCard({ item, onChanged }) {
  const [panel, setPanel] = useState('') // '' یا 'cancel' یا 'move'
  const [newSlot, setNewSlot] = useState(null)
  const [pickerKey, setPickerKey] = useState(0) // عوض شدنش، انتخابگر ساعت را از نو می‌سازد
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')

  // فقط نوبت‌های «در انتظار» و «تأییدشده» قابل لغو یا تغییرند
  const active = item.status === 'pending' || item.status === 'confirmed'
  const startsIn = new Date(item.start_at) - Date.now()
  const isPast = startsIn < 0
  const tooLate = active && !isPast && startsIn < MODIFY_DEADLINE_MS
  const canModify = active && !isPast && !tooLate

  function openPanel(next) {
    setPanel(next)
    setNewSlot(null)
    setError('')
    setNotice('')
  }

  // درخواست لغو یا تغییر را می‌فرستد. اگر موفق بود، کارت با نوبت به‌روزشده عوض می‌شود
  async function run(path, body, successText) {
    setBusy(true)
    setError('')
    try {
      const updated = await api(path, { method: 'POST', body })
      onChanged(updated)
      setPanel('')
      setNewSlot(null)
      setNotice(successText)
    } catch (err) {
      setError(err.message)
      // خطای ۴۰۰ در تغییر ساعت یعنی احتمالاً همان ساعت همین الان پر شده؛ لیست را از نو می‌گیریم
      if (panel === 'move' && err.status === 400) {
        setNewSlot(null)
        setPickerKey((key) => key + 1)
      }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="card appt-card">
      <div className="appt-head">
        <div>
          <h3>{item.service_name}</h3>
          <span className="muted">دکتر {item.doctor_name}</span>
        </div>
        <span className={`status status-${item.status}`}>
          {STATUS_LABELS[item.status] ?? item.status}
        </span>
      </div>

      <p className="appt-time">{formatDateTime(item.start_at)}</p>

      {notice && <div className="notice">{notice}</div>}

      {canModify && !panel && (
        <div className="actions-row">
          <button className="btn btn-ghost" onClick={() => openPanel('move')}>
            تغییر ساعت
          </button>
          <button className="btn btn-ghost btn-danger" onClick={() => openPanel('cancel')}>
            لغو نوبت
          </button>
        </div>
      )}

      {tooLate && (
        <p className="muted">
          کمتر از ۲ ساعت به نوبت مانده است؛ برای لغو یا تغییر با کلینیک تماس بگیرید.
        </p>
      )}

      {/* ---------- پرسش تأیید لغو ---------- */}
      {panel === 'cancel' && (
        <div className="appt-panel">
          <p>مطمئنید که می‌خواهید این نوبت لغو شود؟</p>
          <div className="actions-row">
            <button
              className="btn btn-danger"
              disabled={busy}
              onClick={() => run(`/api/appointments/${item.id}/cancel/`, undefined, 'نوبت لغو شد.')}
            >
              {busy ? 'در حال لغو...' : 'بله، لغو شود'}
            </button>
            <button className="btn btn-ghost" disabled={busy} onClick={() => openPanel('')}>
              انصراف
            </button>
          </div>
        </div>
      )}

      {/* ---------- انتخاب زمان جدید ---------- */}
      {panel === 'move' && (
        <div className="appt-panel">
          <h2 className="section-title">زمان جدید را انتخاب کنید</h2>
          <SlotPicker
            key={pickerKey}
            doctorId={item.doctor}
            serviceId={item.service}
            selected={newSlot}
            onSelect={setNewSlot}
          />
          <div className="actions">
            <button className="btn btn-ghost" disabled={busy} onClick={() => openPanel('')}>
              انصراف
            </button>
            <button
              className="btn"
              disabled={!newSlot || busy}
              onClick={() =>
                run(
                  `/api/appointments/${item.id}/reschedule/`,
                  { start_at: newSlot.start },
                  'ساعت نوبت تغییر کرد.',
                )
              }
            >
              {busy ? 'در حال ثبت...' : 'ثبت زمان جدید'}
            </button>
          </div>
        </div>
      )}

      {error && <div className="error">{error}</div>}
    </div>
  )
}

export default function MyAppointments() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // یک بار، موقع باز شدن این تب: نوبت‌های خودِ کاربر (سرور از جدید به قدیم می‌دهد)
  useEffect(() => {
    api('/api/appointments/')
      .then(setItems)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  // بعد از لغو یا تغییر، فقط همان یک نوبت را با نسخه‌ی تازه‌ی سرور عوض می‌کنیم
  function replaceItem(updated) {
    setItems((list) => list.map((x) => (x.id === updated.id ? updated : x)))
  }

  return (
    <div>
      <h2 className="section-title">نوبت‌های من</h2>
      {loading && <p className="muted">در حال بارگذاری...</p>}
      {error && <div className="error">{error}</div>}
      {!loading && !error && items.length === 0 && (
        <p className="muted">هنوز نوبتی ندارید. از تب «رزرو نوبت» یکی بگیرید.</p>
      )}
      <div className="appt-list">
        {items.map((item) => (
          <AppointmentCard key={item.id} item={item} onChanged={replaceItem} />
        ))}
      </div>
    </div>
  )
}
