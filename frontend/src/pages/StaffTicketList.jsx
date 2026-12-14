import { useState } from 'react';
import { Link, useLocation } from 'react-router-dom';
import Icon from '../Icon.jsx';
import { formatDate, RequestState, Status } from '../features/tickets/TicketUI.jsx';
import { priorities, staffStatuses } from '../features/tickets/ticketFields.js';
import { useRequest } from '../features/tickets/useRequest.js';
import { ticketService } from '../services/ticketService.js';

export default function StaffTicketList({ account }) {
  const { loading, error, data: tickets } = useRequest(ticketService.listDepartmentTickets);
  const { state } = useLocation();
  const [status, setStatus] = useState('');
  const visibleTickets = tickets?.filter((ticket) => !status || ticket.status === status);
  return <>
    <section className="hero" aria-labelledby="department-tickets-title">
      <div className="hero-copy">
        <p className="eyebrow"><Icon name="ticket" size={17} /> پنل کارمند</p>
        <h1 id="department-tickets-title">تیکت‌های دپارتمان {account.department.name}</h1>
        <p>{account.fullName}، {account.coordinatesQueue ? 'مسئول ارجاع دپارتمان' : 'کارشناس دپارتمان'}</p>
      </div>
    </section>
    <section className="panel" aria-label="فهرست تیکت‌های دپارتمان">
      {state?.referred && <p className="success" role="status">ارجاع تیکت ثبت شد</p>}
      <RequestState loading={loading} error={error} />
      {!!tickets?.length && <div className="staff-filter">
        <label htmlFor="staff-status-filter">فیلتر وضعیت</label>
        <select id="staff-status-filter" value={status} onChange={(event) => setStatus(event.target.value)}>
          <option value="">همه وضعیت‌ها</option>
          {Object.entries(staffStatuses).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </div>}
      {visibleTickets?.length === 0 && <div className="empty" role="status">
        <span className="empty-mark"><Icon name="ticket" size={34} /></span>
        <h2>{status ? 'تیکتی با این وضعیت پیدا نشد' : 'تیکتی برای رسیدگی در فهرست شما نیست'}</h2>
      </div>}
      {!!visibleTickets?.length && <ul className="tickets">
        {visibleTickets.map((ticket) => {
          const archived = ticket.status === 'referred';
          const Row = archived ? 'div' : Link;
          return <li key={ticket.id}>
          <Row className={`ticket${archived ? ' ticket--archived' : ''}`} {...(!archived && { to: `/staff/tickets/${ticket.id}` })}>
            <span className="ticket-mark"><Icon name="ticket" /></span>
            <div className="ticket-copy">
              <h3>{ticket.subject}</h3>
              <p className="muted">{archived ? 'برای پیگیری در فهرست شما باقی می‌ماند' : ticket.assigned_staff ? 'واگذارشده به شما' : 'در صف ارجاع'}</p>
              <p className="muted">اولویت {priorities[ticket.priority]} · {formatDate(ticket.created_at)}</p>
            </div>
            <Status value={ticket.status} />
            {!archived && <span className="ticket-arrow"><Icon name="next" size={17} /></span>}
          </Row>
        </li>;
        })}
      </ul>}
    </section>
  </>;
}
