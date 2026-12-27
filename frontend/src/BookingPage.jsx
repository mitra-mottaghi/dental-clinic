import { useEffect, useState } from 'react'
import { api } from './api'
import { useAuth } from './AuthContext'
import { formatDateTime, formatJalali, nextDays } from './dates'

// عنوان مرحله‌ها در نوار بالای فرم
const STEPS = ['خدمت', 'پزشک', 'تاریخ و ساعت', 'اطلاعات بیمار', 'تأیید']

// وضعیتی که بعد از ثبت نشان می‌دهیم: نوبت بیمار «در انتظار» است و نوبت منشی «تأییدشده»
const STATUS_LABELS = {
  pending: 'در انتظار تأیید کلینیک',
  confirmed: 'تأییدشده',
  cancelled: 'لغوشده',
  completed: 'انجام‌شده',
}

// patient: اگر منشی نوبت را برای یک بیمار می‌گیرد، همان بیمار اینجا داده می‌شود.
//          اگر داده نشود، نوبت برای خودِ کاربر واردشده (بیمار) گرفته می‌شود.
// onFinish: اگر داده شود، بعد از ثبت دکمه‌ی «انتخاب بیمار دیگر» نشان داده می‌شود
export default function BookingPage({ patient = null, onFinish = null }) {
  const { user } = useAuth()

  // کسی که نوبت برای او گرفته می‌شود: بیمارِ انتخاب‌شده توسط منشی، یا خودِ کاربر
  const subject = patient ?? user
  const displayName = `${subject.first_name} ${subject.last_name}`.trim() || subject.username

  // ۱۴ روز آینده برای نوار انتخاب تاریخ؛ فقط یک بار ساخته می‌شود
  const [days] = useState(() => nextDays(14))

  // مرحله‌ی فعلی (۱ تا ۵) و انتخاب‌های کاربر
  const [step, setStep] = useState(1)
  const [service, setService] = useState(null)
  const [doctor, setDoctor] = useState(null)
  const [date, setDate] = useState('') // میلادی YYYY-MM-DD
  const [slot, setSlot] = useState(null) // {start, label}

  // داده‌هایی که از سرور می‌آیند
  const [services, setServices] = useState([])
  const [doctors, setDoctors] = useState([])
  const [slots, setSlots] = useState([])

  // وضعیت بارگذاری هر بخش و پیام خطا
  const [loadingServices, setLoadingServices] = useState(true)
  const [loadingDoctors, setLoadingDoctors] = useState(false)
  const [loadingSlots, setLoadingSlots] = useState(false)
  const [error, setError] = useState('')

  // بعد از ثبت موفق، نوبتی که سرور برگردانده اینجا می‌آید
  const [booked, setBooked] = useState(null)
  const [busy, setBusy] = useState(false)

  // هر بار این عدد زیاد شود، ساعت‌های خالی دوباره از سرور گرفته می‌شود
  const [reloadKey, setReloadKey] = useState(0)

  // ۱) یک بار، موقع باز شدن صفحه: لیست خدمات
  useEffect(() => {
    api('/api/services/', { auth: false })
      .then(setServices)
      .catch((err) => setError(err.message))
      .finally(() => setLoadingServices(false))
  }, [])

  // ۲) هر وقت خدمت عوض شد: پزشک‌هایی که آن خدمت را انجام می‌دهند.
  // متغیر cancelled جلوی نمایش جواب قدیمی را می‌گیرد، وقتی کاربر سریع انتخابش را عوض کرده
  useEffect(() => {
    if (!service) return
    let cancelled = false
    setLoadingDoctors(true)
    setDoctors([])
    api(`/api/doctors/?service=${service.id}`, { auth: false })
      .then((data) => {
        if (!cancelled) setDoctors(data)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
      .finally(() => {
        if (!cancelled) setLoadingDoctors(false)
      })
    return () => {
      cancelled = true
    }
  }, [service])

  // ۳) هر وقت پزشک یا تاریخ عوض شد (یا بعد از خطای ساعت پر): ساعت‌های خالی
  useEffect(() => {
    if (!service || !doctor || !date) return
    let cancelled = false
    setLoadingSlots(true)
    setSlots([])
    const query = new URLSearchParams({ doctor: doctor.id, service: service.id, date })
    api(`/api/slots/?${query}`, { auth: false })
      .then((data) => {
        if (!cancelled) setSlots(data.slots)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
      .finally(() => {
        if (!cancelled) setLoadingSlots(false)
      })
    return () => {
      cancelled = true
    }
  }, [service, doctor, date, reloadKey])

  // رفتن به یک مرحله (پیام خطای قبلی را هم پاک می‌کند)
  function goTo(nextStep) {
    setError('')
    setStep(nextStep)
  }

  // با عوض شدن خدمت، انتخاب‌های بعدی بی‌معنی می‌شوند و پاک می‌شوند
  function chooseService(item) {
    setService(item)
    setDoctor(null)
    setDate('')
    setSlot(null)
    goTo(2)
  }

  function chooseDoctor(item) {
    setDoctor(item)
    setSlot(null)
    goTo(3)
  }

  function chooseDate(iso) {
    setDate(iso)
    setSlot(null)
  }

  // ثبت نهایی نوبت
  async function confirm() {
    setError('')
    setBusy(true)
    try {
      const body = { doctor: doctor.id, service: service.id, start_at: slot.start }
      // وقتی منشی برای یک بیمار نوبت می‌گیرد، شناسه‌ی او را هم می‌فرستیم.
      // برای بیمارِ واردشده لازم نیست، چون سرور خودش او را می‌شناسد
      if (patient) body.patient = patient.id

      const result = await api('/api/appointments/', { method: 'POST', body })
      setBooked(result)
    } catch (err) {
      setError(err.message)
      // خطای ۴۰۰ یعنی احتمالاً ساعت همین الان پر شده؛ برمی‌گردیم به انتخاب ساعت با لیست تازه
      if (err.status === 400) {
        setSlot(null)
        setStep(3)
        setReloadKey((key) => key + 1)
      }
    } finally {
      setBusy(false)
    }
  }

  // شروع دوباره برای گرفتن نوبت دیگر (برای همان بیمار)
  function reset() {
    setStep(1)
    setService(null)
    setDoctor(null)
    setDate('')
    setSlot(null)
    setBooked(null)
    setError('')
  }

  // ---------- صفحه‌ی موفقیت ----------
  if (booked) {
    return (
      <div className="card success">
        <h2>نوبت ثبت شد ✓</h2>
        <ul className="summary-list">
          {patient && (
            <li>
              <span className="muted">بیمار</span>
              <strong>{booked.patient_name}</strong>
            </li>
          )}
          <li>
            <span className="muted">خدمت</span>
            <strong>{booked.service_name}</strong>
          </li>
          <li>
            <span className="muted">پزشک</span>
            <strong>دکتر {booked.doctor_name}</strong>
          </li>
          <li>
            <span className="muted">زمان</span>
            <strong>{formatDateTime(booked.start_at)}</strong>
          </li>
          <li>
            <span className="muted">وضعیت</span>
            <strong>{STATUS_LABELS[booked.status] ?? booked.status}</strong>
          </li>
        </ul>
        <div className="actions-row" style={{ justifyContent: 'center' }}>
          <button className="btn" onClick={reset}>
            گرفتن نوبت دیگر
          </button>
          {onFinish && (
            <button className="btn btn-ghost" onClick={onFinish}>
              انتخاب بیمار دیگر
            </button>
          )}
        </div>
      </div>
    )
  }

  return (
    <div>
      {/* نوار مرحله‌ها: مرحله‌های گذشته تیک می‌خورند و مرحله‌ی فعلی پررنگ است */}
      <ol className="stepper">
        {STEPS.map((label, index) => {
          const number = index + 1
          const state = number === step ? 'active' : number < step ? 'done' : ''
          return (
            <li key={label} className={`step ${state}`}>
              <span className="step-number">{number < step ? '✓' : number}</span>
              <span className="step-label">{label}</span>
            </li>
          )
        })}
      </ol>

      {error && <div className="error">{error}</div>}

      {/* خلاصه‌ی انتخاب‌های تا اینجا */}
      {service && (
        <div className="chips">
          <span className="chip">{service.name}</span>
          {doctor && <span className="chip">دکتر {doctor.full_name}</span>}
          {date && <span className="chip">{formatJalali(date)}</span>}
          {slot && (
            <span className="chip" dir="ltr">
              {slot.label}
            </span>
          )}
        </div>
      )}

      {/* ---------- مرحله ۱: خدمت ---------- */}
      {step === 1 && (
        <>
          <h2 className="section-title">کدام خدمت را می‌خواهید؟</h2>
          {loadingServices && <p className="muted">در حال بارگذاری...</p>}
          <div className="grid">
            {services.map((item) => (
              <button
                key={item.id}
                type="button"
                className="card choice"
                onClick={() => chooseService(item)}
              >
                <h3>{item.name}</h3>
                <span className="muted">{item.duration_minutes} دقیقه</span>
              </button>
            ))}
          </div>
        </>
      )}

      {/* ---------- مرحله ۲: پزشک ---------- */}
      {step === 2 && (
        <>
          <h2 className="section-title">پزشک را انتخاب کنید</h2>
          {loadingDoctors && <p className="muted">در حال بارگذاری...</p>}
          {!loadingDoctors && doctors.length === 0 && (
            <p className="muted">برای این خدمت پزشکی پیدا نشد.</p>
          )}
          <div className="grid">
            {doctors.map((item) => (
              <button
                key={item.id}
                type="button"
                className="card choice"
                onClick={() => chooseDoctor(item)}
              >
                <h3>دکتر {item.full_name}</h3>
                <span className="muted">{item.specialty}</span>
              </button>
            ))}
          </div>
          <div className="actions">
            <button className="btn btn-ghost" onClick={() => goTo(1)}>
              بازگشت
            </button>
          </div>
        </>
      )}

      {/* ---------- مرحله ۳: تاریخ و ساعت ---------- */}
      {step === 3 && (
        <>
          <h2 className="section-title">روز را انتخاب کنید</h2>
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

          {date && (
            <>
              <h2 className="section-title">ساعت‌های خالی</h2>
              {loadingSlots && <p className="muted">در حال بارگذاری...</p>}
              {!loadingSlots && slots.length === 0 && (
                <p className="muted">برای این روز ساعت خالی‌ای نیست. روز دیگری را امتحان کنید.</p>
              )}
              <div className="slots-grid">
                {slots.map((item) => (
                  <button
                    key={item.start}
                    type="button"
                    dir="ltr"
                    className={slot?.start === item.start ? 'slot-btn selected' : 'slot-btn'}
                    onClick={() => setSlot(item)}
                  >
                    {item.label}
                  </button>
                ))}
              </div>
            </>
          )}

          <div className="actions">
            <button className="btn btn-ghost" onClick={() => goTo(2)}>
              بازگشت
            </button>
            <button className="btn" disabled={!slot} onClick={() => goTo(4)}>
              ادامه
            </button>
          </div>
        </>
      )}

      {/* ---------- مرحله ۴: اطلاعات بیمار ---------- */}
      {step === 4 && (
        <>
          <h2 className="section-title">اطلاعات بیمار</h2>
          <div className="card">
            <ul className="summary-list">
              <li>
                <span className="muted">نام</span>
                <strong>{displayName}</strong>
              </li>
              <li>
                <span className="muted">تلفن</span>
                <strong dir="ltr">{subject.phone || 'ثبت نشده'}</strong>
              </li>
            </ul>
            <p className="muted">
              {patient
                ? 'این اطلاعات از پرونده‌ی بیمار خوانده شده است.'
                : 'این اطلاعات از حساب کاربری شما خوانده شده است.'}
            </p>
          </div>
          <div className="actions">
            <button className="btn btn-ghost" onClick={() => goTo(3)}>
              بازگشت
            </button>
            <button className="btn" onClick={() => goTo(5)}>
              ادامه
            </button>
          </div>
        </>
      )}

      {/* ---------- مرحله ۵: تأیید ---------- */}
      {step === 5 && (
        <>
          <h2 className="section-title">تأیید نهایی</h2>
          <div className="card">
            <ul className="summary-list">
              <li>
                <span className="muted">بیمار</span>
                <strong>{displayName}</strong>
              </li>
              <li>
                <span className="muted">خدمت</span>
                <strong>
                  {service.name} ({service.duration_minutes} دقیقه)
                </strong>
              </li>
              <li>
                <span className="muted">پزشک</span>
                <strong>دکتر {doctor.full_name}</strong>
              </li>
              <li>
                <span className="muted">روز</span>
                <strong>{formatJalali(date)}</strong>
              </li>
              <li>
                <span className="muted">ساعت</span>
                <strong dir="ltr">{slot.label}</strong>
              </li>
            </ul>
          </div>
          <div className="actions">
            <button className="btn btn-ghost" disabled={busy} onClick={() => goTo(4)}>
              بازگشت
            </button>
            <button className="btn" disabled={busy} onClick={confirm}>
              {busy ? 'در حال ثبت...' : 'تأیید و ثبت نوبت'}
            </button>
          </div>
        </>
      )}
    </div>
  )
}
