// ---------------------------------------------------------------
// کمکی‌های تاریخ: نمایش شمسی و ساخت لیست روزها
// سرور تاریخ را میلادی و به شکل YYYY-MM-DD می‌خواهد؛ نمایش به کاربر شمسی است.
// ---------------------------------------------------------------

// قطعه‌های تاریخ شمسی را جدا جدا می‌گیرد (روز هفته، روز، ماه، سال).
// خودمان بعداً به ترتیب فارسی کنار هم می‌گذاریم، چون ترتیبی که Intl خودش می‌چیند
// برای متن فارسی مناسب نیست. timeZone اختیاری است: اگر ندهیم، منطقه‌ی دستگاه استفاده می‌شود
export function jalaliParts(date, timeZone) {
  const make = (options) =>
    new Intl.DateTimeFormat('fa-IR-u-ca-persian', { timeZone, ...options }).format(date)
  return {
    weekday: make({ weekday: 'long' }),
    day: make({ day: 'numeric' }),
    month: make({ month: 'long' }),
    year: make({ year: 'numeric' }),
  }
}

// یک شیء Date را به رشته‌ی میلادی YYYY-MM-DD تبدیل می‌کند.
// از toISOString استفاده نمی‌کنیم چون آن به وقت UTC است و نزدیک نیمه‌شب روز را عوض می‌کند
export function toIsoDate(date) {
  const y = date.getFullYear()
  const m = String(date.getMonth() + 1).padStart(2, '0')
  const d = String(date.getDate()).padStart(2, '0')
  return `${y}-${m}-${d}`
}

// لیست روزها از startOffset روز بعد از امروز (۰ = امروز، ۱ = فردا) به تعداد count.
// هر روز: مقدار میلادی برای API و متن‌های شمسی برای نمایش
export function daysFrom(startOffset, count) {
  const days = []
  const today = new Date()
  for (let i = 0; i < count; i += 1) {
    const date = new Date(
      today.getFullYear(),
      today.getMonth(),
      today.getDate() + startOffset + i,
    )
    const { weekday, day, month } = jalaliParts(date)
    days.push({ iso: toIsoDate(date), weekday, day, month })
  }
  return days
}

// «چند روز آینده» برای رزرو بیمار؛ از فردا شروع می‌شود
export function nextDays(count = 14) {
  return daysFrom(1, count)
}

// «یکشنبه ۲۹ آذر ۱۴۰۵» از روی یک رشته‌ی میلادی YYYY-MM-DD
export function formatJalali(isoDate) {
  const [y, m, d] = isoDate.split('-').map(Number)
  const { weekday, day, month, year } = jalaliParts(new Date(y, m - 1, d))
  return `${weekday} ${day} ${month} ${year}`
}

// از رشته‌ی کامل زمان که سرور می‌دهد (مثل 2026-12-20T09:30:00+03:30)
// تاریخ شمسی و ساعت را برای نمایش درمی‌آورد.
// همه‌چیز به وقت تهران نشان داده می‌شود، نه ساعت دستگاه کاربر
export function formatDateTime(isoString) {
  const date = new Date(isoString)
  const { weekday, day, month } = jalaliParts(date, 'Asia/Tehran')
  const time = new Intl.DateTimeFormat('fa-IR', {
    timeZone: 'Asia/Tehran',
    hour: '2-digit',
    minute: '2-digit',
    hour12: false,
  }).format(date)
  return `${weekday} ${day} ${month}، ساعت ${time}`
}
