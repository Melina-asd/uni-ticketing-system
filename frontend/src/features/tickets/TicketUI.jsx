import { staffStatuses } from './ticketFields.js';

const dateFormat = new Intl.DateTimeFormat('fa-IR', { dateStyle: 'medium', timeStyle: 'short' });
const trackingFormat = new Intl.NumberFormat('fa-IR', { useGrouping: false });
export function formatTrackingNumber(value) { return trackingFormat.format(value); }
export function formatDate(value) { return dateFormat.format(new Date(value)); }

export function Status({ value }) {
  return <span className={`badge badge--${value}`}>{staffStatuses[value] ?? 'نامشخص'}</span>;
}

export function RequestState({ loading, error }) {
  if (loading) return <p role="status">در حال بارگذاری…</p>;
  if (error) return <p role="alert" className="error">دریافت اطلاعات ناموفق بود</p>;
  return null;
}
