import { Link, useLocation, useParams } from 'react-router-dom';
import { useRequest } from '../features/tickets/useRequest.js';
import { formatDate, formatTrackingNumber, Status, RequestState } from '../features/tickets/TicketUI.jsx';
import { priorities } from '../features/tickets/ticketFields.js';
import { ticketService } from '../services/ticketService.js';
import Icon from '../Icon.jsx';

export default function TicketDetail() {
  const { id } = useParams();
  const { state } = useLocation();
  const { loading, error, data: ticket } = useRequest(ticketService.getTicket, id);
  return <section className="panel">
    <Link className="back-link" to="/tickets"><Icon name="back" size={17} /> بازگشت به تیکت‌های من</Link>
    <RequestState loading={loading} error={error} />
    {ticket === null && <h1>تیکت پیدا نشد</h1>}
    {ticket && <>
      {state?.created && <p role="status" className="success">تیکت ثبت شد</p>}
      <div className="heading detail-title"><h1>{ticket.subject}</h1><Status value={ticket.status} /></div>
      <dl className="fields metadata">
        <div><dt>شماره پیگیری</dt><dd><bdi dir="ltr">{formatTrackingNumber(ticket.tracking_number)}</bdi></dd></div>
        <div><dt>بخش گیرنده</dt><dd>{ticket.department.name}</dd></div>
        {ticket.assigned_staff && <div><dt>کارشناس انتخاب‌شده</dt><dd>{ticket.assigned_staff.name}</dd></div>}
        <div><dt>زمان ثبت</dt><dd>{formatDate(ticket.created_at)}</dd></div>
        <div><dt>اولویت</dt><dd>{priorities[ticket.priority]}</dd></div>
      </dl>
      <section className="detail-section"><h2>متن درخواست</h2><p className="prose">{ticket.description}</p></section>
      <section className="detail-section"><h2>نام پیوست‌ها</h2>{ticket.attachments.length ? <ul>{ticket.attachments.map((file, index) => <li key={file.id ?? index}><bdi>{file.file_name}</bdi></li>)}</ul> : <p className="muted">بدون پیوست</p>}</section>
      <section className="detail-section"><h2>گفت‌وگو</h2>{ticket.messages.length ? <ol>{ticket.messages.map((message) => <li key={message.id}><strong>{message.sender_name}</strong> · {formatDate(message.created_at)}<p className="prose">{message.content}</p></li>)}</ol> : <p className="muted">هنوز پیامی ثبت نشده است</p>}</section>
    </>}
  </section>;
}
