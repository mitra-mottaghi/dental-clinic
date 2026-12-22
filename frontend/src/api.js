// ---------------------------------------------------------------
// ارتباط با API: ذخیره‌ی توکن‌ها و فرستادن درخواست‌ها
// ---------------------------------------------------------------

const ACCESS_KEY = 'access_token'
const REFRESH_KEY = 'refresh_token'

// توکن‌ها را توی localStorage مرورگر نگه می‌داریم تا با بستن صفحه از بین نروند
export const tokens = {
  get access() {
    return localStorage.getItem(ACCESS_KEY)
  },
  get refresh() {
    return localStorage.getItem(REFRESH_KEY)
  },
  set(access, refresh) {
    localStorage.setItem(ACCESS_KEY, access)
    // موقع تمدید، گاهی سرور refresh جدید نمی‌دهد؛ در آن حالت قبلی را نگه می‌داریم
    if (refresh) localStorage.setItem(REFRESH_KEY, refresh)
  },
  clear() {
    localStorage.removeItem(ACCESS_KEY)
    localStorage.removeItem(REFRESH_KEY)
  },
}

// خطایی که از سرور می‌آید؛ علاوه بر پیام، کد وضعیت (مثلاً ۴۰۱) را هم نگه می‌دارد
export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

// جواب خطای سرور را به یک متن فارسی قابل‌نمایش تبدیل می‌کند.
// سرور یا {"detail": "..."} می‌دهد یا خطای هر فیلد مثل {"username": ["..."]}
function errorMessage(data, status) {
  if (!data) return `خطای ناشناخته (${status})`
  if (typeof data === 'string') return data
  if (data.detail) return String(data.detail)
  const parts = Object.values(data).flat().map(String)
  return parts.length ? parts.join(' ') : `خطا (${status})`
}

// با refresh توکن یک access جدید می‌گیرد. اگر چند درخواست هم‌زمان ۴۰۱ بگیرند،
// فقط یک بار تمدید می‌کنیم و بقیه منتظر همان نتیجه می‌مانند
let refreshing = null

async function refreshAccess() {
  if (!tokens.refresh) return false
  if (!refreshing) {
    refreshing = fetch('/api/auth/refresh/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh: tokens.refresh }),
    })
      .then(async (response) => {
        if (!response.ok) return false
        const data = await response.json()
        tokens.set(data.access, data.refresh)
        return true
      })
      .catch(() => false)
      .finally(() => {
        refreshing = null
      })
  }
  return refreshing
}

// تابع اصلی: یک درخواست به API می‌فرستد و JSON جواب را برمی‌گرداند.
// auth: false یعنی توکن نفرست. این برای آدرس‌های عمومی (مثل لیست خدمات) لازم است،
// چون اگر توکن منقضی بفرستیم، سرور حتی برای آدرس عمومی هم ۴۰۱ می‌دهد
export async function api(path, { method = 'GET', body, auth = true } = {}) {
  const send = () => {
    const headers = {}
    if (body !== undefined) headers['Content-Type'] = 'application/json'
    if (auth && tokens.access) headers.Authorization = `Bearer ${tokens.access}`
    return fetch(path, {
      method,
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    })
  }

  let response = await send()

  // توکن منقضی شده؟ یک بار تمدید می‌کنیم و همان درخواست را دوباره می‌فرستیم
  if (response.status === 401 && auth && tokens.refresh) {
    if (await refreshAccess()) response = await send()
  }

  let data = null
  try {
    data = await response.json()
  } catch {
    data = null // جواب بدون بدنه یا غیر JSON
  }

  if (!response.ok) {
    throw new ApiError(errorMessage(data, response.status), response.status)
  }
  return data
}
