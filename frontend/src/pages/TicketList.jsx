import { Link } from 'react-router-dom';
import { ticketService } from '../services/ticketService.js';
import { useRequest } from '../features/tickets/useRequest.js';
import { formatDate, Status, RequestState } from '../features/tickets/TicketUI.jsx';
import Icon from '../Icon.jsx';

function NewTicketLink() {
  return <Link className="button" to="/tickets/new"><Icon name="plus" /> ثبت تیکت جدید</Link>;
}

export default function TicketList() {
  const { loading, error, data: tickets } = useRequest(ticketService.listTickets);
  return <>
    <section className="hero" aria-labelledby="tickets-title">
      <div className="hero-copy"><p className="eyebrow"><Icon name="ticket" size={17} /> پنل دانشجو</p><h1 id="tickets-title">تیکت‌های من</h1><p>ثبت و پیگیری درخواست‌های دانشجویی</p></div>
      {tickets?.length !== 0 && <NewTicketLink />}
    </section>
    <section className="panel" aria-label="فهرست درخواست‌ها">
      <RequestState loading={loading} error={error} />
      {tickets?.length === 0 && <div className="empty">
        <span className="empty-mark"><Icon name="ticket" size={34} /></span>
        <h2>هنوز تیکتی ثبت نشده است</h2>
        <NewTicketLink />
      </div>}
      {!!tickets?.length && <><h2 className="section-title">درخواست‌های ثبت‌شده</h2><ul className="tickets">{tickets.map((ticket) => <li key={ticket.id}>
        <Link className="ticket" to={`/tickets/${ticket.id}`}>
          <span className="ticket-mark"><Icon name="ticket" /></span>
          <div className="ticket-copy"><h3>{ticket.subject}</h3><p className="muted">{ticket.department.name} <span aria-hidden="true">·</span> {formatDate(ticket.created_at)}</p></div>
          <Status value={ticket.status} />
          <span className="ticket-arrow"><Icon name="next" size={17} /></span>
        </Link>
      </li>)}</ul></>}
    </section>
  </>;
}
