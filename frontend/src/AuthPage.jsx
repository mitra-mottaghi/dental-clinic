import { useState } from 'react'
import { useAuth } from './AuthContext'
import './password.css'

// فیلدهای فرم ثبت‌نام (نام کاربری و رمز الزامی‌اند، بقیه اختیاری)
const EMPTY_FORM = {
  first_name: '',
  last_name: '',
  phone: '',
  username: '',
  password: '',
}

// آیکون چشم باز (رمز پنهان است و با کلیک نمایش داده می‌شود)
function EyeIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M1 12s4-8 11-8 11 8 11 8-4 8-11 8-11-8-11-8z" />
      <circle cx="12" cy="12" r="3" />
    </svg>
  )
}

// آیکون چشم خط‌خورده (رمز نمایش داده شده و با کلیک پنهان می‌شود)
function EyeOffIcon() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor"
      strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      <path d="M17.94 17.94A10.94 10.94 0 0 1 12 20c-7 0-11-8-11-8a18.5 18.5 0 0 1 5.06-5.94" />
      <path d="M9.9 4.24A9.1 9.1 0 0 1 12 4c7 0 11 8 11 8a18.5 18.5 0 0 1-2.16 3.19" />
      <path d="M14.12 14.12a3 3 0 1 1-4.24-4.24" />
      <path d="M1 1l22 22" />
    </svg>
  )
}

// کادر رمز عبور با دکمه‌ی چشم: با هر کلیک بین نمایش و پنهان بودن رمز جابه‌جا می‌شود
function PasswordField({ value, onChange, autoComplete }) {
  const [visible, setVisible] = useState(false)

  return (
    <label className="field">
      <span>رمز عبور</span>
      <div className="password-wrap">
        <input
          name="password"
          // type=text رمز را نشان می‌دهد و type=password آن را با نقطه می‌پوشاند
          type={visible ? 'text' : 'password'}
          dir="ltr"
          autoComplete={autoComplete}
          required
          value={value}
          onChange={onChange}
        />
        {/* type=button لازم است، وگرنه کلیک روی چشم فرم را ارسال می‌کند */}
        <button
          type="button"
          className="eye-btn"
          onClick={() => setVisible(!visible)}
          aria-label={visible ? 'پنهان کردن رمز' : 'نمایش رمز'}
          title={visible ? 'پنهان کردن رمز' : 'نمایش رمز'}
        >
          {visible ? <EyeOffIcon /> : <EyeIcon />}
        </button>
      </div>
    </label>
  )
}

export default function AuthPage() {
  const { login, register } = useAuth()

  const [mode, setMode] = useState('login') // 'login' یا 'register'
  const [form, setForm] = useState(EMPTY_FORM)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  // با هر تایپ، فقط همان یک فیلد را به‌روز می‌کند
  function update(event) {
    setForm({ ...form, [event.target.name]: event.target.value })
  }

  function switchMode(next) {
    setMode(next)
    setError('')
  }

  async function submit(event) {
    event.preventDefault() // جلوگیری از رفرش شدن صفحه
    setError('')
    setBusy(true)
    try {
      if (mode === 'login') {
        await login(form.username.trim(), form.password)
      } else {
        // فیلدهای خالی را نمی‌فرستیم تا سرور مقدار پیش‌فرضشان را بگذارد
        const fields = Object.fromEntries(
          Object.entries(form).filter(([, value]) => value !== ''),
        )
        await register(fields)
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="page auth-page">
      <h1 className="header">کلینیک دندانپزشکی</h1>

      <div className="card auth-card">
        <div className="tabs">
          <button
            type="button"
            className={mode === 'login' ? 'tab active' : 'tab'}
            onClick={() => switchMode('login')}
          >
            ورود
          </button>
          <button
            type="button"
            className={mode === 'register' ? 'tab active' : 'tab'}
            onClick={() => switchMode('register')}
          >
            ثبت‌نام
          </button>
        </div>

        <form onSubmit={submit}>
          {mode === 'register' && (
            <>
              <label className="field">
                <span>نام</span>
                <input name="first_name" value={form.first_name} onChange={update} />
              </label>
              <label className="field">
                <span>نام خانوادگی</span>
                <input name="last_name" value={form.last_name} onChange={update} />
              </label>
              <label className="field">
                <span>تلفن همراه</span>
                <input
                  name="phone"
                  dir="ltr"
                  inputMode="numeric"
                  placeholder="09121234567"
                  value={form.phone}
                  onChange={update}
                />
              </label>
            </>
          )}

          <label className="field">
            <span>نام کاربری</span>
            <input
              name="username"
              dir="ltr"
              autoComplete="username"
              required
              value={form.username}
              onChange={update}
            />
          </label>

          <PasswordField
            value={form.password}
            onChange={update}
            autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
          />

          {error && <div className="error">{error}</div>}

          <button className="btn" type="submit" disabled={busy}>
            {busy ? 'لطفاً صبر کنید...' : mode === 'login' ? 'ورود' : 'ساخت حساب'}
          </button>
        </form>
      </div>
    </div>
  )
}
