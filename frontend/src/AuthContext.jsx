import { createContext, useContext, useEffect, useState } from 'react'
import { api, tokens } from './api'

// «Context» راهی است که اطلاعات کاربر را بدون پاس دادن دستی، در همه‌ی صفحه‌ها در دسترس می‌گذارد
const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  // اگر از قبل توکن داریم، باید اول بفهمیم هنوز معتبر است یا نه؛ تا آن موقع «در حال بارگذاری» هستیم
  const [loading, setLoading] = useState(Boolean(tokens.access))

  // یک بار، موقع باز شدن صفحه: اگر توکن داریم، اطلاعات کاربر را می‌گیریم
  useEffect(() => {
    if (!tokens.access) return
    api('/api/auth/me/')
      .then(setUser)
      .catch(() => tokens.clear()) // توکن نامعتبر یا منقضی: پاکش می‌کنیم تا صفحه‌ی ورود بیاید
      .finally(() => setLoading(false))
  }, [])

  async function login(username, password) {
    const data = await api('/api/auth/login/', {
      method: 'POST',
      body: { username, password },
      auth: false,
    })
    tokens.set(data.access, data.refresh)
    setUser(await api('/api/auth/me/'))
  }

  async function register(fields) {
    await api('/api/auth/register/', { method: 'POST', body: fields, auth: false })
    // بعد از ثبت‌نام موفق، خودکار وارد می‌کنیم
    await login(fields.username, fields.password)
  }

  function logout() {
    tokens.clear()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

// کمکی: هر صفحه با useAuth() به اطلاعات کاربر و تابع‌های ورود و خروج می‌رسد
export function useAuth() {
  return useContext(AuthContext)
}
