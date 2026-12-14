import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { maxAttachmentSize, priorities } from '../features/tickets/ticketFields.js';
import { RequestState } from '../features/tickets/TicketUI.jsx';
import { useRequest } from '../features/tickets/useRequest.js';
import { ticketService } from '../services/ticketService.js';
import Icon from '../Icon.jsx';

export default function NewTicket() {
  const { loading, error, data: departments } = useRequest(ticketService.listDepartments);
  const [destination, setDestination] = useState('');
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState('');
  const navigate = useNavigate();
  const recipient = departments?.find(({ id }) => String(id) === destination);

  async function submit(event) {
    event.preventDefault();
    if (saving) return;
    setFormError('');
    const data = new FormData(event.currentTarget);
    const file = data.get('attachment');
    if (file?.name && file.size > maxAttachmentSize) {
      setFormError('حداکثر حجم فایل پیوست ۵ مگابایت است');
      return;
    }
    setSaving(true);
    try {
      const ticket = await ticketService.createTicket({
        subject: data.get('subject'), description: data.get('description'),
        department_id: Number(data.get('department_id')), staff_id: data.get('staff_id'), priority: data.get('priority'),
        attachment: file?.name ? file : null,
      });
      navigate(`/tickets/${ticket.id}`, { replace: true, state: { created: true } });
    } catch (error) {
      setFormError(error.name === 'Error' ? error.message : 'ثبت تیکت ناموفق بود');
      setSaving(false);
    }
  }

  return <section className="panel form-panel">
    <Link className="back-link" to="/tickets"><Icon name="back" size={17} /> بازگشت به تیکت‌های من</Link>
    <div className="page-intro"><h1>ثبت تیکت جدید</h1></div>
    <RequestState loading={loading} error={error} />
    {departments?.length === 0 && <p role="status">دپارتمانی برای ثبت درخواست در دسترس نیست</p>}
    {!!departments?.length && <form onSubmit={submit}>
      <fieldset disabled={saving}>
        <div className="fields">
          <div><label htmlFor="ticket-department">دپارتمان</label><select id="ticket-department" name="department_id" value={destination} onChange={(event) => setDestination(event.target.value)} aria-describedby="recipient-hint" required><option value="">انتخاب دپارتمان</option>{departments.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}</select></div>
          <label>اولویت<select name="priority" defaultValue="normal">{Object.entries(priorities).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>
        </div>
        {recipient && <label>کارشناس موردنظر <span className="muted optional">(اختیاری)</span>
          <select key={recipient.id} name="staff_id" defaultValue="" aria-describedby="recipient-hint">
            <option value="">کارشناس را نمی‌شناسم</option>
            {recipient.staff.map(({ id, name }) => <option key={id} value={id}>{name}</option>)}
          </select>
        </label>}
        <p id="recipient-hint" className="recipient-note"><Icon name="info" size={18} /><span>اگر کارشناسی انتخاب نکنید، مسئول دپارتمان تیکت را ارجاع می‌دهد.</span></p>
        <label>موضوع<input name="subject" required /></label>
        <label>توضیحات<textarea name="description" rows="5" required /></label>
        <div className="attachment"><label>نام پیوست <span className="muted optional">(اختیاری)</span><input name="attachment" type="file" accept="image/*,application/pdf" aria-describedby="attachment-hint" /></label>
          <small id="attachment-hint" className="muted">تصویر یا PDF تا ۵ مگابایت</small></div>
      </fieldset>
      {formError && <p role="alert" className="error">{formError}</p>}
      <div className="actions"><button className="button" type="submit" disabled={saving}>{saving ? 'در حال ثبت…' : 'ثبت تیکت'}</button><Link className="secondary-button" to="/tickets">انصراف</Link></div>
    </form>}
  </section>;
}
