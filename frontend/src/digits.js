// ارقام فارسی و عربی را به انگلیسی تبدیل می‌کند.
// منشی ممکن است شماره را با کیبورد فارسی بزند و سرور نام کاربری را همان شماره می‌گذارد،
// پس قبل از جستجو و ثبت باید انگلیسی شود
export function toEnglishDigits(text) {
  return text
    .replace(/[۰-۹]/g, (digit) => String(digit.charCodeAt(0) - 0x06f0))
    .replace(/[٠-٩]/g, (digit) => String(digit.charCodeAt(0) - 0x0660))
}
