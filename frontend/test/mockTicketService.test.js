import test from 'node:test';
import assert from 'node:assert/strict';
import { makeMockTicketService } from '../src/services/mockTicketService.js';
import { createMockAuthService } from '../src/services/authService.js';

function memoryStorage() {
  const values = new Map();
  return { getItem: (key) => values.get(key), setItem: (key, value) => values.set(key, value) };
}
const form = { subject: ' خطای انتخاب واحد ', description: 'خطا در ثبت درس', department_id: 1, priority: 'normal' };
const signInStudent = (auth) => auth.signIn({ username: '14040001', password: '00000000' });

test('a newly created ticket is pending and survives a new service instance', async () => {
  const storage = memoryStorage();
  const created = await makeMockTicketService(storage).createTicket(form);
  const reopened = makeMockTicketService(storage);
  assert.equal(created.status, 'pending');
  assert.equal(created.subject, 'خطای انتخاب واحد');
  assert.ok(created.id);
  assert.equal(created.tracking_number, 10001);
  assert.deepEqual(await reopened.listTickets(), [created]);
  assert.deepEqual(await reopened.getTicket(created.id), created);
  assert.equal(await reopened.getTicket('missing'), null);
});

test('legacy tickets keep their links and receive persistent numeric tracking numbers', async () => {
  const storage = memoryStorage();
  const key = 'uniticket.student.tickets.v1';
  storage.setItem(key, JSON.stringify([{ id: 'old-newer' }, { id: 'old-older' }]));
  const service = makeMockTicketService(storage);
  assert.equal((await service.getTicket('old-older')).tracking_number, 10001);
  assert.equal((await service.getTicket('old-newer')).tracking_number, 10002);
  const created = await service.createTicket(form);
  assert.equal(created.tracking_number, 10003);
  const reopened = makeMockTicketService(storage);
  assert.equal((await reopened.getTicket('old-newer')).tracking_number, 10002);
  assert.equal((await reopened.getTicket(created.id)).tracking_number, 10003);
});

test('invalid requests and unsupported attachments are not saved', async () => {
  const service = makeMockTicketService(memoryStorage());
  await assert.rejects(service.createTicket({ ...form, description: ' ' }));
  await assert.rejects(service.createTicket({ ...form, department_id: 99 }));
  await assert.rejects(service.createTicket({ ...form, attachment: { name: 'note.txt', type: 'text/plain', size: 50 } }));
  assert.deepEqual(await service.listTickets(), []);
});

test('staff can only view and update tickets for their own department', async () => {
  const auth = createMockAuthService();
  const service = makeMockTicketService(memoryStorage(), auth.getAccount);
  await assert.rejects(service.createTicket(form));
  await assert.rejects(service.listDepartmentTickets());
  await signInStudent(auth);
  const education = await service.createTicket(form);
  const finance = await service.createTicket({ ...form, department_id: 2 });
  await assert.rejects(service.getDepartmentTicket(education.id));
  await assert.rejects(service.updateTicketStatus(education.id, 'closed'));
  await assert.rejects(auth.signIn({ username: '20001', password: '11111111' }));
  await auth.signIn({ username: '۲۰۰۰۱', password: '۱۱۱۱۱۱۱۱', staff: true });
  assert.deepEqual(await service.listDepartmentTickets(), [education]);
  assert.deepEqual(await service.getDepartmentTicket(education.id), education);
  await assert.rejects(service.getTicket(education.id));
  await assert.rejects(service.listTickets());
  assert.equal(await service.getDepartmentTicket(finance.id), null);
  await assert.rejects(service.replyToTicket(finance.id, 'پاسخ'));
  await assert.rejects(service.updateTicketStatus(finance.id, 'closed'));
  await auth.signOut();
  await assert.rejects(service.replyToTicket(education.id, 'پاسخ'));
});

test('staff reply and status changes are visible when the student signs back in', async () => {
  const auth = createMockAuthService();
  const storage = memoryStorage();
  const staffService = makeMockTicketService(storage, auth.getAccount);
  await signInStudent(auth);
  const created = await staffService.createTicket(form);
  await auth.signIn({ username: '20001', password: '11111111', staff: true });
  assert.equal((await staffService.updateTicketStatus(created.id, 'in_progress')).status, 'in_progress');
  await assert.rejects(staffService.updateTicketStatus(created.id, 'answered'));
  await assert.rejects(staffService.replyToTicket(created.id, '   '));
  const answered = await staffService.replyToTicket(created.id, '  مشکل برطرف شد  ');
  assert.equal(answered.status, 'in_progress');
  assert.equal(answered.messages[0].content, 'مشکل برطرف شد');
  assert.equal(answered.messages[0].sender_name, 'مریم احمدی');
  await staffService.updateTicketStatus(created.id, 'closed');
  await assert.rejects(staffService.replyToTicket(created.id, 'پاسخ'));
  await staffService.updateTicketStatus(created.id, 'in_progress');
  const latest = await staffService.replyToTicket(created.id, 'نتیجه بررسی تکمیلی', { close: true });
  assert.equal(latest.status, 'closed');
  await auth.signOut();
  await auth.signIn({ username: '14040001', password: '00000000' });
  const studentService = makeMockTicketService(storage, auth.getAccount);
  const studentTicket = await studentService.getTicket(created.id);
  assert.deepEqual(studentTicket, { ...latest, messages: latest.messages.map(({ assignment_id, ...message }) => message) });
  assert.equal(latest.messages.length, 2);
});

test('referral isolates messages by assignment, including on return to a former assignee', async () => {
  const auth = createMockAuthService();
  const storage = memoryStorage();
  const service = makeMockTicketService(storage, auth.getAccount);
  const signIn = (username) => auth.signIn({ username, password: '11111111', staff: true });
  await signInStudent(auth);
  await assert.rejects(service.createTicket({ ...form, staff_id: '20003' }));
  const direct = await service.createTicket({ ...form, staff_id: '20002' });
  const queued = await service.createTicket(form);
  assert.equal(direct.assigned_staff.name, 'سارا کریمی');
  assert.equal(queued.assigned_staff, null);
  await signIn('20002');
  assert.deepEqual((await service.listDepartmentTickets()).map(({ id }) => id), [direct.id]);
  await assert.rejects(service.referTicket(queued.id, '20002', 'ارجاع'));
  await assert.rejects(service.claimTicket(queued.id));
  await service.replyToTicket(direct.id, 'پیام اولیه');
  await assert.rejects(service.referTicket(direct.id, '20003', 'تغییر دپارتمان'));
  await assert.rejects(service.referTicket(direct.id, null, '   '));
  await service.referTicket(direct.id, null, 'نیاز به تعیین مسئول');
  assert.deepEqual(await service.listDepartmentTickets(), [{ id: direct.id, subject: direct.subject, tracking_number: direct.tracking_number,
    priority: direct.priority, created_at: direct.created_at, status: 'referred' }]);
  assert.equal(await service.getDepartmentTicket(direct.id), null);
  await signIn('20001');
  assert.deepEqual((await service.getDepartmentTicket(direct.id)).messages, []);
  assert.deepEqual(await service.searchReferralRecipients(queued.id, ''), [{ id: '20002', name: 'سارا کریمی' }]);
  assert.deepEqual(await service.searchReferralRecipients(queued.id, '۲۰۰۰۲'), [{ id: '20002', name: 'سارا کریمی' }]);
  assert.deepEqual(await service.searchReferralRecipients(queued.id, 'كريمي'), [{ id: '20002', name: 'سارا کریمی' }]);
  assert.deepEqual(await service.searchReferralRecipients(queued.id, '20003'), []);
  await assert.rejects(service.referTicket(queued.id, '20001', 'ارجاع به خود'), /ارجاع به خود/);
  assert.equal((await service.claimTicket(queued.id)).assigned_staff.id, '20001');
  await assert.rejects(service.claimTicket(queued.id));
  assert.equal(await service.referTicket(direct.id, '20002', 'ارجاع مجدد'), undefined);
  assert.equal(await service.getDepartmentTicket(direct.id), null);
  await signIn('20002');
  assert.deepEqual((await service.getDepartmentTicket(direct.id)).messages, []);
  const replied = await service.replyToTicket(direct.id, 'پاسخ مرحله جدید');
  assert.deepEqual(replied.messages.map(({ content }) => content), ['پاسخ مرحله جدید']);
  assert.deepEqual((await service.updateTicketStatus(direct.id, 'in_progress')).messages, replied.messages);
  assert.deepEqual((await service.listDepartmentTickets())[0].messages, replied.messages);
  assert.equal(await service.referTicket(direct.id, '20001', 'ارجاع مستقیم به همکار'), undefined);
  await signIn('20001');
  assert.deepEqual((await service.getDepartmentTicket(direct.id)).messages, []);
  await auth.signIn({ username: '14040001', password: '00000000' });
  const studentTicket = await service.getTicket(direct.id);
  assert.equal(studentTicket.assigned_staff, null);
  assert.deepEqual(studentTicket.messages.map(({ content }) => content), ['پیام اولیه', 'پاسخ مرحله جدید']);
  assert.equal(Object.hasOwn(studentTicket, 'referrals'), false);
  assert.ok(studentTicket.messages.every((message) => !Object.hasOwn(message, 'assignment_id')));
});

test('unscoped messages on legacy transferred tickets remain student-only', async () => {
  const auth = createMockAuthService();
  const storage = memoryStorage();
  const service = makeMockTicketService(storage, auth.getAccount);
  await signInStudent(auth);
  const ticket = await service.createTicket({ ...form, staff_id: '20002' });
  storage.setItem('uniticket.student.tickets.v1', JSON.stringify([{
    ...ticket, referrals: [{ id: 'old-transfer' }], messages: [{ id: 'old-message', content: 'سابقه قدیمی' }],
  }]));
  await auth.signIn({ username: '20002', password: '11111111', staff: true });
  assert.deepEqual((await service.getDepartmentTicket(ticket.id)).messages, []);
  await auth.signIn({ username: '14040001', password: '00000000' });
  assert.equal((await service.getTicket(ticket.id)).messages[0].content, 'سابقه قدیمی');
});
