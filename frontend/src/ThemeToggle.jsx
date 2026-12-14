import { useEffect, useState } from 'react';
import Icon from './Icon.jsx';

const key = 'uniticket.theme';
const darkQuery = '(prefers-color-scheme: dark)';

function savedTheme() {
  try {
    const value = localStorage.getItem(key);
    if (value === 'dark' || value === 'light') return value;
  } catch { /* The theme still works when storage is blocked. */ }
  return null;
}

export default function ThemeToggle() {
  const [choice, setChoice] = useState(savedTheme);
  const [systemDark, setSystemDark] = useState(() => window.matchMedia(darkQuery).matches);
  const dark = choice ? choice === 'dark' : systemDark;
  const label = dark ? 'حالت روشن' : 'حالت تاریک';

  useEffect(() => {
    const media = window.matchMedia(darkQuery);
    const update = () => setSystemDark(media.matches);
    media.addEventListener('change', update);
    update();
    return () => media.removeEventListener('change', update);
  }, []);

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    document.querySelector('meta[name="theme-color"]')?.setAttribute('content', dark ? '#111828' : '#f4f6fc');
  }, [dark]);

  function toggle() {
    const next = dark ? 'light' : 'dark';
    setChoice(next);
    try { localStorage.setItem(key, next); } catch { /* Keep the in-memory choice. */ }
  }

  return <button type="button" className="theme-toggle" onClick={toggle} aria-label={`تغییر به ${label}`} title={label}>
    <Icon name={dark ? 'sun' : 'moon'} /><span>{label}</span>
  </button>;
}
