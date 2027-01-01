import { useState } from 'react'
import './password.css'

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

// کادر رمز عبور با دکمه‌ی چشم: با هر کلیک بین نمایش و پنهان بودن رمز جابه‌جا می‌شود.
// label: عنوان کادر. name: اسم فیلد (برای تابع update فرم‌ها)
export default function PasswordField({
  label = 'رمز عبور',
  name = 'password',
  value,
  onChange,
  autoComplete,
}) {
  const [visible, setVisible] = useState(false)

  return (
    <label className="field">
      <span>{label}</span>
      <div className="password-wrap">
        <input
          name={name}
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
