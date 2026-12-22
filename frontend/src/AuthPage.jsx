import { useState } from 'react'
import { useAuth } from './AuthContext'

// فیلدهای فرم ثبت‌نام (نام کاربری و رمز الزامی‌اند، بقیه اختیاری)
const EMPTY_FORM = {
  first_name: '',
  last_name: '',
  phone: '',
  username: '',
  password: '',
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

          <label className="field">
            <span>رمز عبور</span>
            <input
              name="password"
              type="password"
              dir="ltr"
              autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
              required
              value={form.password}
              onChange={update}
            />
          </label>

          {error && <div className="error">{error}</div>}

          <button className="btn" type="submit" disabled={busy}>
            {busy ? 'لطفاً صبر کنید...' : mode === 'login' ? 'ورود' : 'ساخت حساب'}
          </button>
        </form>
      </div>
    </div>
  )
}
