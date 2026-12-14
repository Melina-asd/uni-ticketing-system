import { useCallback, useEffect, useRef, useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import Icon from '../Icon.jsx';
import { formatDate, formatTrackingNumber, RequestState } from '../features/tickets/TicketUI.jsx';
import { priorities, statuses } from '../features/tickets/ticketFields.js';
import { useRequest } from '../features/tickets/useRequest.js';
import { ticketService } from '../services/ticketService.js';

function ReferralForm({ ticket, pending, onSubmit }) {
  const [query, setQuery] = useState('');
  const [debouncedQuery, setDebouncedQuery] = useState('');
  const [recipient, setRecipient] = useState('');
  const search = useCallback((value) => ticketService.searchReferralRecipients(ticket.id, value), [ticket.id]);
  const { loading, error, data } = useRequest(search, debouncedQuery);
  useEffect(() => {
    const timer = setTimeout(() => setDebouncedQuery(query), 250);
    return () => clearTimeout(timer);
  }, [query]);
  const searching = loading || query !== debouncedQuery;
  const colleagues = searching ? [] : (data ?? []);

  return <form id="referral-form" onSubmit={onSubmit}>
    <fieldset disabled={pending}>
      <label>جست‌وجوی همکار<input type="search" autoFocus value={query} placeholder="نام یا شماره پرسنلی" onChange={(event) => {
        setQuery(event.target.value);
        setRecipient('');
      }} /></label>
      <RequestState loading={searching} error={searching ? null : error} />
      {!searching && !error && !colleagues.length && <p className="muted" role="status">همکار واجد شرایطی پیدا نشد.</p>}
      {!searching && colleagues.length === 10 && <p className="muted">نتایج محدودند. برای پیدا کردن فرد موردنظر، نام کامل یا شماره پرسنلی را وارد کنید.</p>}
      <label htmlFor="referral-destination">گیرنده جدید</label>
      <select id="referral-destination" name="staff_id" value={recipient} onChange={(event) => setRecipient(event.target.value)} required>
        <option value="" disabled>انتخاب گیرنده</option>
        {colleagues.map(({ id, name }) => <option key={id} value={id}>{name} — {id}</option>)}
        {ticket.assigned_staff && <option value="queue">بازگشت به صف دپارتمان</option>}
      </select>
      <label>دلیل ارجاع<textarea name="reason" rows={2} required /></label>
      <small className="muted">دلیل ارجاع داخلی است و به دانشجو نمایش داده نمی‌شود.</small>
    </fieldset>
  </form>;
}

function StaffTicket({ initialTicket, account }) {
  const [ticket, setTicket] = useState(initialTicket);
  const [reply, setReply] = useState('');
  const [pending, setPending] = useState(false);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [referralError, setReferralError] = useState('');
  const referralDialog = useRef(null);
  const completed = ticket.status === 'closed';
  const navigate = useNavigate();
  const [referralOpen, setReferralOpen] = useState(false);
  const canClaim = account.coordinatesQueue && !ticket.assigned_staff && !completed;

  async function save(action, success, reportError = setError) {
    if (pending) return;
    setPending(true);
    setError('');
    reportError('');
    setNotice('');
    try {
      const updated = await action();
      if (updated) setTicket(updated);
      if (success) setNotice(success);
    } catch (cause) {
      reportError(cause.message || 'ذخیره تغییرات ناموفق بود');
    } finally {
      setPending(false);
    }
  }

  function submitReply(event) {
    event.preventDefault();
    const close = event.nativeEvent.submitter?.value === 'close';
    void save(async () => {
      const updated = await ticketService.replyToTicket(ticket.id, reply, { close });
      setReply('');
      return updated;
    }, close ? 'پاسخ ارسال شد و رسیدگی پایان یافت' : 'پاسخ ارسال شد');
  }

  function openReferral() {
    setReferralError('');
    setReferralOpen(true);
    referralDialog.current.showModal();
  }

  function submitReferral(event) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    void save(async () => {
      const recipient = data.get('staff_id');
      await ticketService.referTicket(ticket.id, recipient === 'queue' ? null : recipient, data.get('reason'));
      navigate('/staff/tickets', { replace: true, state: { referred: true } });
    }, null, setReferralError);
  }

  function claim() {
    void save(() => ticketService.claimTicket(ticket.id), 'تیکت به شما واگذار شد');
  }

  function changeStatus(status) {
    void save(() => ticketService.updateTicketStatus(ticket.id, status), 'وضعیت تیکت به‌روزرسانی شد');
  }

  return <>
    <div className="heading detail-title"><h1>{ticket.subject}</h1>
      {!completed && <div className="staff-actions">
        {canClaim && <button className="secondary-button" type="button" disabled={pending} onClick={claim}>پذیرش تیکت</button>}
        <button className="secondary-button" type="button" disabled={pending} onClick={openReferral}>ارجاع تیکت</button>
      </div>}
    </div>
    <dl className="fields metadata">
      <div><dt>شماره پیگیری</dt><dd><bdi dir="ltr">{formatTrackingNumber(ticket.tracking_number)}</bdi></dd></div>
      <div><dt>دپارتمان</dt><dd>{ticket.department.name}</dd></div>
      <div><dt>کارشناس رسیدگی</dt><dd>{ticket.assigned_staff?.name ?? 'در صف دپارتمان'}</dd></div>
      <div><dt>زمان ثبت</dt><dd>{formatDate(ticket.created_at)}</dd></div>
      <div><dt>اولویت</dt><dd>{priorities[ticket.priority]}</dd></div>
    </dl>
    <section className="detail-section"><h2>متن درخواست</h2><p className="prose">{ticket.description}</p></section>
    <section className="detail-section"><h2>نام پیوست‌ها</h2>{ticket.attachments.length
      ? <ul>{ticket.attachments.map((file, index) => <li key={file.id ?? index}><bdi>{file.file_name}</bdi></li>)}</ul>
      : <p className="muted">بدون پیوست</p>}</section>
    <section className="detail-section"><h2>گفت‌وگوی این مرحله از رسیدگی</h2>{ticket.messages.length
      ? <ol>{ticket.messages.map((message) => <li key={message.id}><strong>{message.sender_name}</strong> · {formatDate(message.created_at)}<p className="prose">{message.content}</p></li>)}</ol>
      : <p className="muted">در این مرحله هنوز پیامی ثبت نشده است</p>}</section>
    <section className="detail-section" aria-label="وضعیت رسیدگی">
      <div className="staff-status">
        <label htmlFor="ticket-status">وضعیت تیکت</label>
        <select id="ticket-status" className={completed ? 'select--closed' : undefined} value={ticket.status} disabled={pending} onChange={(event) => changeStatus(event.target.value)}>
          {['pending', 'answered'].includes(ticket.status) && <option value={ticket.status} disabled>{statuses[ticket.status]}</option>}
          <option value="in_progress">{statuses.in_progress}</option>
          <option value="closed">{statuses.closed}</option>
        </select>
      </div>
    </section>
    <section className="detail-section" aria-labelledby="staff-reply-title">
      <h2 id="staff-reply-title">پاسخ به دانشجو</h2>
      {completed ? <p className="muted">برای ادامه رسیدگی، وضعیت را به «در حال بررسی» تغییر دهید.</p> : <form onSubmit={submitReply}>
        <label>متن پاسخ<textarea rows={4} required value={reply} disabled={pending} onChange={(event) => setReply(event.target.value)} /></label>
        <div className="staff-actions">
          <button className="button" type="submit" disabled={pending}>ارسال پاسخ</button>
          <button className="secondary-button" type="submit" value="close" disabled={pending}>ارسال پاسخ و اتمام کار</button>
        </div>
      </form>}
    </section>
    {!completed && <dialog className="referral-dialog" ref={referralDialog} aria-labelledby="staff-referral-title"
      onClose={() => setReferralOpen(false)} onCancel={(event) => { if (pending) event.preventDefault(); }}>
      <h2 id="staff-referral-title">ارجاع تیکت</h2>
      <p className="muted">اگر رسیدگی به این درخواست با شما نیست، آن را به همکار مربوط یا صف دپارتمان ارجاع دهید.</p>
      {referralOpen && <ReferralForm ticket={ticket} pending={pending} onSubmit={submitReferral} />}
      {referralError && <p className="error" role="alert">{referralError}</p>}
      <div className="staff-actions referral-actions">
        <button className="button" type="submit" form="referral-form" disabled={pending}>ثبت ارجاع</button>
        <button className="secondary-button" type="button" disabled={pending} onClick={() => referralDialog.current.close()}>انصراف</button>
      </div>
    </dialog>}
    {error && <p className="error" role="alert">{error}</p>}
    {notice && <p className="success" role="status">{notice}</p>}
  </>;
}

export default function StaffTicketDetail({ account }) {
  const { id } = useParams();
  const { loading, error, data: ticket } = useRequest(ticketService.getDepartmentTicket, id);
  return <section className="panel">
    <Link className="back-link" to="/staff/tickets"><Icon name="back" size={17} /> بازگشت به تیکت‌های دپارتمان</Link>
    <RequestState loading={loading} error={error} />
    {ticket === null && <h1>تیکت پیدا نشد</h1>}
    {ticket && <StaffTicket key={ticket.id} initialTicket={ticket} account={account} />}
  </section>;
}
