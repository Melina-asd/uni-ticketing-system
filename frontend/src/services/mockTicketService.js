import { maxAttachmentSize, priorities, statuses } from '../features/tickets/ticketFields.js';
import { searchKey } from './accountFields.js';
import { createDirectory, legacyStudent, ticketStorageKey as storageKey } from './directoryService.js';
import { staffDirectory } from './mockDirectory.js';
const firstTrackingNumber = 10001;
const nextTrackingNumber = (tickets) => tickets.reduce(
  (next, ticket) => Math.max(next, (ticket.tracking_number ?? 0) + 1), firstTrackingNumber,
);
const assignmentId = (referrals) => referrals?.at(-1)?.id ?? null;
const currentStatus = (status) => status === 'registered' ? 'pending' : status;
function staffView({ referrals, messages, student_id, ...ticket }) {
  const assignment = assignmentId(referrals);
  return { ...ticket, status: currentStatus(ticket.status), messages: messages.filter((message) => (message.assignment_id ?? null) === assignment) };
}
function studentView({ referrals, student_id, messages, ...ticket }) {
  return { ...ticket, status: currentStatus(ticket.status), assigned_staff: referrals?.length ? null : ticket.assigned_staff,
    messages: messages?.map(({ assignment_id, ...message }) => message) };
}
function referredBy(ticket, account) {
  if (ticket.department.id !== account.department.id) return false;
  return ticket.referrals?.some((event) => {
    if (event.kind) return event.kind === 'referral' && event.actor_id === account.id;
    if (!event.actor || (!event.from && event.to === event.actor)) return false;
    return staffDirectory.some((member) => member.id === account.id && member.departmentId === account.department.id && member.name === event.actor);
  });
}
const referredSummary = ({ id, tracking_number, subject, priority, created_at }) => ({ id, tracking_number, subject, priority, created_at, status: 'referred' });

export function makeMockTicketService(storage, getAccount = () => ({ studentNumber: legacyStudent }), directory = createDirectory(storage)) {
  const findStaff = (departmentId, staffId) => {
    if (!staffId) return null;
    const member = directory.staffFor(departmentId).find(({ id }) => id === staffId);
    if (!member) throw new Error('کارشناس فعال باید از همان دپارتمان انتخاب شود');
    return { id: member.id, name: member.name };
  };
  const write = (tickets) => storage.setItem(storageKey, JSON.stringify(tickets));
  function read() {
    const tickets = JSON.parse(storage.getItem(storageKey) ?? '[]');
    if (tickets.some((ticket) => !Number.isSafeInteger(ticket.tracking_number))) {
      let next = nextTrackingNumber(tickets.filter((ticket) => Number.isSafeInteger(ticket.tracking_number)));
      for (let index = tickets.length - 1; index >= 0; index--) {
        if (!Number.isSafeInteger(tickets[index].tracking_number)) tickets[index].tracking_number = next++;
      }
      write(tickets);
    }
    return tickets;
  }

  function requireStaff() {
    const account = getAccount();
    if (account?.role !== 'staff') throw new Error('ورود با حساب کارمند الزامی است');
    return account;
  }
  function requireStudent() {
    const account = getAccount();
    if (!account?.studentNumber) throw new Error('ورود با حساب دانشجو الزامی است');
    return account.studentNumber;
  }
  const isOwner = (ticket, studentId) => (ticket.student_id ?? legacyStudent) === studentId;
  const canAccess = (ticket, account) => ticket.department.id === account.department.id &&
    (ticket.assigned_staff ? ticket.assigned_staff.id === account.id : account.coordinatesQueue);
  function updateStaffTicket(id, update) {
    const account = requireStaff();
    const tickets = read();
    const index = tickets.findIndex((ticket) => ticket.id === id && canAccess(ticket, account));
    if (index === -1) throw new Error('تیکت پیدا نشد');
    tickets[index] = update(tickets[index], account);
    write(tickets);
    return canAccess(tickets[index], account) ? staffView(tickets[index]) : undefined;
  }

  function transfer(ticket, account, destination, reason, kind) {
    const event = { id: crypto.randomUUID(), from: ticket.assigned_staff?.name ?? null, kind,
      to: destination?.name ?? null, actor_id: account.id, actor: account.fullName, reason, created_at: new Date().toISOString() };
    return { ...ticket, assigned_staff: destination, referrals: [...(ticket.referrals ?? []), event] };
  }

  return {
    async listDepartments() {
      requireStudent();
      return directory.listDepartments().filter(({ active }) => active).map(({ id, name }) => ({ id, name,
        staff: directory.staffFor(id).map(({ id: staffId, name: staffName }) => ({ id: staffId, name: staffName })) }));
    },
    async listTickets() { const studentId = requireStudent(); return read().filter((ticket) => isOwner(ticket, studentId)).map(studentView); },
    async getTicket(id) {
      const studentId = requireStudent();
      const ticket = read().find((entry) => entry.id === id && isOwner(entry, studentId));
      return ticket ? studentView(ticket) : null;
    },
    async createTicket({ subject, description, department_id, priority, attachment, staff_id }) {
      const studentId = requireStudent();
      const department = directory.getDepartment(department_id);
      if (!subject.trim() || !description.trim() || !department?.active || !Object.hasOwn(priorities, priority)) {
        throw new Error('موضوع، توضیحات، دپارتمان و اولویت معتبر لازم است');
      }
      if (attachment && (!(attachment.type.startsWith('image/') || attachment.type === 'application/pdf') || attachment.size > maxAttachmentSize)) {
        throw new Error('پیوست باید تصویر یا PDF و حداکثر ۵ مگابایت باشد');
      }
      const tickets = read();
      const ticket = {
        id: crypto.randomUUID(), tracking_number: nextTrackingNumber(tickets), subject: subject.trim(), description: description.trim(),
        student_id: studentId, department: { id: department.id, name: department.name }, assigned_staff: findStaff(department.id, staff_id), priority, status: 'pending', created_at: new Date().toISOString(),
        referrals: [],
        attachments: attachment ? [{ file_name: attachment.name }] : [],
        messages: [],
      };
      write([ticket, ...tickets]);
      return studentView(ticket);
    },
    async listDepartmentTickets() {
      const account = requireStaff();
      return read().flatMap((ticket) => canAccess(ticket, account) ? [staffView(ticket)] : referredBy(ticket, account) ? [referredSummary(ticket)] : []);
    },
    async getDepartmentTicket(id) {
      const account = requireStaff();
      const ticket = read().find((entry) => entry.id === id && canAccess(entry, account));
      return ticket ? staffView(ticket) : null;
    },
    async searchReferralRecipients(id, query) {
      const account = requireStaff();
      const ticket = read().find((entry) => entry.id === id && canAccess(entry, account));
      if (!ticket) throw new Error('تیکت پیدا نشد');
      if (ticket.status === 'closed') throw new Error('تیکت بسته قابل ارجاع نیست');
      const key = searchKey(query);
      return directory.staffFor(ticket.department.id)
        .filter((member) => member.id !== account.id && member.id !== ticket.assigned_staff?.id)
        .filter((member) => key.split(' ').every((part) => searchKey(`${member.name} ${member.id}`).includes(part)))
        .slice(0, 10).map(({ id, name }) => ({ id, name }));
    },
    async claimTicket(id) {
      return updateStaffTicket(id, (ticket, account) => {
        if (!account.coordinatesQueue || ticket.assigned_staff || ticket.status === 'closed') {
          throw new Error('فقط تیکت باز و بدون گیرنده قابل پذیرش است');
        }
        const destination = findStaff(ticket.department.id, account.id);
        return transfer(ticket, account, destination, 'پذیرش تیکت از صف دپارتمان', 'claim');
      });
    },
    async referTicket(id, staffId, reason) {
      updateStaffTicket(id, (ticket, account) => {
        if (ticket.status === 'closed') throw new Error('تیکت بسته قابل ارجاع نیست');
        if (staffId === account.id) throw new Error('ارجاع به خود مجاز نیست؛ برای تیکت صف از «پذیرش تیکت» استفاده کنید');
        const destination = findStaff(ticket.department.id, staffId);
        if ((destination?.id ?? null) === (ticket.assigned_staff?.id ?? null)) throw new Error('گیرنده جدید را انتخاب کنید');
        const text = reason.trim();
        if (!text) throw new Error('دلیل ارجاع را وارد کنید');
        return transfer(ticket, account, destination, text, 'referral');
      });
    },
    async replyToTicket(id, content, { close = false } = {}) {
      return updateStaffTicket(id, (ticket, account) => {
        if (ticket.status === 'closed') throw new Error('برای ارسال پاسخ، ابتدا تیکت را باز کنید');
        const text = content.trim();
        if (!text) throw new Error('متن پاسخ را وارد کنید');
        const message = { id: crypto.randomUUID(), sender_name: account.fullName, content: text,
          assignment_id: assignmentId(ticket.referrals), created_at: new Date().toISOString() };
        return { ...ticket, status: close ? 'closed' : 'in_progress', messages: [...ticket.messages, message] };
      });
    },
    async updateTicketStatus(id, status) {
      return updateStaffTicket(id, (ticket) => {
        if (!Object.hasOwn(statuses, status) || !['in_progress', 'closed'].includes(status)) {
          throw new Error('وضعیت انتخاب‌شده معتبر نیست');
        }
        return { ...ticket, status };
      });
    },
  };
}
