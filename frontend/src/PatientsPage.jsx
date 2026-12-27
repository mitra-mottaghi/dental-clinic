import { useEffect, useState } from 'react'
import { api } from './api'
import './appointments.css'
import './patients.css'

// ارقام فارسی و عربی را به انگلیسی تبدیل می‌کند.
// منشی ممکن است شماره را با کیبورد فارسی بزند و سرور نام کاربری را همان شماره می‌گذارد
function toEnglishDigits(text) {
  return text
    .replace(/[۰-۹]/g, (digit) => String(digit.charCodeAt(0) - 0x06f0))
    .replace(/[٠-٩]/g, (digit) => String(digit.charCodeAt(0) - 0x0660))
}

const EMPTY_FORM = { first_name: '', last_name: '', phone: '' }

export default function PatientsPage() {
  // search: چیزی که کاربر تایپ کرده. term: همان بعد از ۳۰۰ میلی‌ثانیه مکث (برای درخواست)
  const [search, setSearch] = useState('')
  const [term, setTerm] = useState('')

  const [patients, setPatients] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)

  const [showForm, setShowForm] = useState(false)
  const [form, setForm] = useState(EMPTY_FORM)
  const [formError, setFormError] = useState('')
  const [busy, setBusy] = useState(false)
  const [notice, setNotice] = useState('')

  // جستجوی زنده: تا کاربر ۳۰۰ میلی‌ثانیه تایپ نکرده، درخواست نمی‌فرستیم.
  // با هر حرف جدید، تایمر قبلی پاک می‌شود و از نو شروع می‌شود
  useEffect(() => {
    const timer = setTimeout(() => setTerm(search.trim()), 300)
    return () => clearTimeout(timer)
  }, [search])

  // هر وقت عبارت جستجو عوض شد، لیست بیمارها را از سرور می‌گیریم.
  // متغیر cancelled جلوی نمایش جواب قدیمی را می‌گیرد، وقتی کاربر سریع تایپ کرده
  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError('')
    const query = term ? `?search=${encodeURIComponent(toEnglishDigits(term))}` : ''
    api(`/api/patients/${query}`)
      .then((data) => {
        if (!cancelled) setPatients(data)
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
  }, [term, reloadKey])

  // با هر تایپ، فقط همان یک فیلد فرم را به‌روز می‌کند
  function update(event) {
    setForm({ ...form, [event.target.name]: event.target.value })
  }

  function openForm() {
    setShowForm(true)
    setFormError('')
    setNotice('')
  }

  function closeForm() {
    setShowForm(false)
    setFormError('')
    setForm(EMPTY_FORM)
  }

  // ثبت بیمار جدید
  async function submit(event) {
    event.preventDefault() // جلوگیری از رفرش شدن صفحه
    setFormError('')
    setBusy(true)
    try {
      const created = await api('/api/patients/', {
        method: 'POST',
        body: {
          first_name: form.first_name.trim(),
          last_name: form.last_name.trim(),
          phone: toEnglishDigits(form.phone.trim()),
        },
      })
      setNotice(
        `بیمار «${created.first_name} ${created.last_name}» ثبت شد. نام کاربری: ${created.username}`,
      )
      closeForm()
      // جستجو را روی شماره‌ی بیمار تازه می‌گذاریم تا همان را توی لیست ببینیم
      setSearch(created.phone)
      setReloadKey((key) => key + 1)
    } catch (err) {
      // مثلاً «این شماره قبلاً ثبت شده است» یا «شماره‌ی تلفن باید فقط شامل رقم باشد»
      setFormError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div>
      <h2 className="section-title">بیماران</h2>

      <div className="toolbar">
        <input
          className="search-input"
          type="search"
          placeholder="جستجو با نام یا تلفن..."
          value={search}
          onChange={(event) => setSearch(event.target.value)}
        />
        {!showForm && (
          <button className="btn" onClick={openForm}>
            + بیمار جدید
          </button>
        )}
      </div>

      {notice && <div className="notice">{notice}</div>}

      {/* ---------- فرم ثبت بیمار جدید ---------- */}
      {showForm && (
        <form className="card" onSubmit={submit}>
          <h3>ثبت بیمار جدید</h3>
          <div className="form-grid">
            <label className="field">
              <span>نام</span>
              <input name="first_name" required value={form.first_name} onChange={update} />
            </label>
            <label className="field">
              <span>نام خانوادگی</span>
              <input name="last_name" required value={form.last_name} onChange={update} />
            </label>
            <label className="field">
              <span>تلفن همراه</span>
              <input
                name="phone"
                dir="ltr"
                inputMode="numeric"
                placeholder="09121234567"
                required
                value={form.phone}
                onChange={update}
              />
            </label>
          </div>
          <p className="muted">
            نام کاربری بیمار همان شماره‌ی تلفن است. این حساب فعلاً رمز ندارد، پس بیمار خودش
            نمی‌تواند وارد شود، ولی شما می‌توانید برایش نوبت ثبت کنید.
          </p>
          {formError && <div className="error">{formError}</div>}
          <div className="actions-row">
            <button className="btn" type="submit" disabled={busy}>
              {busy ? 'در حال ثبت...' : 'ثبت بیمار'}
            </button>
            <button className="btn btn-ghost" type="button" disabled={busy} onClick={closeForm}>
              انصراف
            </button>
          </div>
        </form>
      )}

      {/* ---------- لیست بیمارها ---------- */}
      {loading && <p className="muted">در حال بارگذاری...</p>}
      {error && <div className="error">{error}</div>}
      {!loading && !error && patients.length === 0 && (
        <p className="muted">بیماری با این مشخصات پیدا نشد.</p>
      )}
      {!loading && !error && patients.length > 0 && (
        <p className="muted">{patients.length} بیمار (حداکثر ۵۰ نتیجه نشان داده می‌شود)</p>
      )}

      <div className="appt-list">
        {patients.map((patient) => (
          <div className="card patient-row" key={patient.id}>
            <strong>
              {`${patient.first_name} ${patient.last_name}`.trim() || patient.username}
            </strong>
            <span className="phone">{patient.phone || patient.username}</span>
          </div>
        ))}
      </div>
    </div>
  )
}
