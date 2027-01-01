import { useState } from 'react'
import { api } from './api'
import PasswordField from './PasswordField'
import './dialog.css'

const EMPTY_FORM = { old_password: '', new_password: '', confirm: '' }

// پنجره‌ی تغییر رمز. onClose پنجره را می‌بندد
export default function ChangePasswordDialog({ onClose }) {
  const [form, setForm] = useState(EMPTY_FORM)
  const [error, setError] = useState('')
  const [done, setDone] = useState(false)
  const [busy, setBusy] = useState(false)

  // با هر تایپ، فقط همان یک فیلد را به‌روز می‌کند
  function update(event) {
    setForm({ ...form, [event.target.name]: event.target.value })
  }

  async function submit(event) {
    event.preventDefault() // جلوگیری از رفرش شدن صفحه
    setError('')

    // این چک را خود فرانت انجام می‌دهد، چون «تکرار رمز» اصلاً برای سرور فرستاده نمی‌شود
    if (form.new_password !== form.confirm) {
      setError('رمز جدید و تکرار آن یکی نیستند.')
      return
    }

    setBusy(true)
    try {
      await api('/api/auth/change-password/', {
        method: 'POST',
        body: { old_password: form.old_password, new_password: form.new_password },
      })
      setDone(true)
    } catch (err) {
      // مثلاً «رمز فعلی درست نیست.» یا «رمز جدید نباید برابر نام کاربری یا شماره‌ی تلفن باشد.»
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    // کلیک روی پرده‌ی تیره پنجره را می‌بندد، ولی کلیک داخل خود پنجره نه
    <div className="overlay" onClick={onClose}>
      <div className="card dialog" onClick={(event) => event.stopPropagation()}>
        <h3>تغییر رمز عبور</h3>

        {done ? (
          <>
            <div className="notice">رمز عبور با موفقیت عوض شد.</div>
            <div className="actions-row">
              <button className="btn" onClick={onClose}>
                بستن
              </button>
            </div>
          </>
        ) : (
          <form onSubmit={submit}>
            <PasswordField
              label="رمز فعلی"
              name="old_password"
              value={form.old_password}
              onChange={update}
              autoComplete="current-password"
            />
            <PasswordField
              label="رمز جدید"
              name="new_password"
              value={form.new_password}
              onChange={update}
              autoComplete="new-password"
            />
            <PasswordField
              label="تکرار رمز جدید"
              name="confirm"
              value={form.confirm}
              onChange={update}
              autoComplete="new-password"
            />

            {error && <div className="error">{error}</div>}

            <div className="actions-row">
              <button className="btn" type="submit" disabled={busy}>
                {busy ? 'در حال ثبت...' : 'تغییر رمز'}
              </button>
              <button className="btn btn-ghost" type="button" disabled={busy} onClick={onClose}>
                انصراف
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  )
}
