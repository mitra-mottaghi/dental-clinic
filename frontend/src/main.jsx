import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'

// فونت وزیرمتن (وزن معمولی و ضخیم) از بسته‌ی npm، بدون نیاز به اینترنت خارجی
import '@fontsource/vazirmatn/400.css'
import '@fontsource/vazirmatn/700.css'

import './styles.css'
import App from './App.jsx'

// برنامه‌ی React را به div ی با id برابر root وصل می‌کند
createRoot(document.getElementById('root')).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
