import { departments, staffDirectory } from './mockDirectory.js';
import { minimumPasswordLength, normalizeDigits, searchKey, shortPasswordMessage } from './accountFields.js';

export const directoryKey = 'uniticket.demo.directory.v1';
export const legacyStudent = '14040001';
export const adminId = '90001';
export const ticketStorageKey = 'uniticket.student.tickets.v1';
export const roleNames = { student: 'دانشجو', staff: 'کارمند', admin: 'مدیر سامانه' };
const seed = {
  departments: departments.map((item) => ({ ...item, active: true })),
  accounts: [
    { id: legacyStudent, name: 'علی رضایی', role: 'student', password: '00000000', active: true },
    ...staffDirectory.map((item) => ({ ...item, role: 'staff', active: true, password: '11111111' })),
    { id: adminId, name: 'مدیر آزمایشی', role: 'admin', password: 'AdminDemo42', active: true },
  ],
};
const withoutPassword = ({ password, ...account }) => account;

export function createDirectory(storage) {
  let memory = structuredClone(seed);
  const read = () => storage ? JSON.parse(storage.getItem(directoryKey) ?? 'null') ?? structuredClone(seed) : memory;
  const write = (value) => { if (storage) storage.setItem(directoryKey, JSON.stringify(value)); else memory = value; };
  const openTickets = () => JSON.parse(storage?.getItem(ticketStorageKey) ?? '[]').filter((ticket) => ticket.status !== 'closed');
  return {
    getDepartment: (id) => read().departments.find((item) => item.id === id),
    listDepartments: () => read().departments,
    getAccount: (role, id) => read().accounts.find((item) => item.role === role && item.id === id),
    listAccounts: () => read().accounts.map(withoutPassword),
    staffFor(departmentId) {
      const { accounts, departments } = read();
      if (!departments.some((entry) => entry.id === departmentId && entry.active)) return [];
      return accounts.filter((entry) => entry.role === 'staff' && entry.active && entry.departmentId === departmentId).map(withoutPassword);
    },
    saveAccount(input, target) {
      const data = read();
      if (target && (Object.hasOwn(input, 'id') || Object.hasOwn(input, 'role'))) throw new Error('نقش و شماره حساب پس از ایجاد قابل تغییر نیستند');
      const role = target?.role ?? input.role;
      const id = target?.id ?? normalizeDigits((input.id ?? '').trim());
      const name = input.name.trim();
      const password = input.password ?? '';
      if (!['student', 'staff'].includes(role) || !/^\d{3,18}$/.test(id) || !name || name.length > 100) throw new Error('نام، نقش و شماره معتبر وارد کنید');
      const index = data.accounts.findIndex((entry) => entry.role === role && entry.id === id);
      const existing = data.accounts[index];
      if (existing && !target) throw new Error('این شماره برای این نقش قبلاً ثبت شده است');
      if (!existing && target) throw new Error('حساب پیدا نشد');
      if ((!existing || password) && (password.length < minimumPasswordLength || !password.trim())) throw new Error(shortPasswordMessage);
      const active = !!input.active;
      const departmentId = role === 'staff' ? Number(input.departmentId) : null;
      const coordinatesQueue = role === 'staff' && active && !!input.coordinatesQueue;
      if (role === 'staff' && !data.departments.some((entry) => entry.id === departmentId && (entry.active || (!active && existing?.departmentId === departmentId)))) throw new Error('دپارتمان فعال انتخاب کنید');
      if (coordinatesQueue && data.accounts.some((entry) => entry.id !== id && entry.role === 'staff' && entry.active && entry.departmentId === departmentId && entry.coordinatesQueue)) throw new Error('این دپارتمان مسئول صف دارد؛ ابتدا مسئولیت حساب قبلی را بردارید');
      if (existing?.role === 'staff' && (!active || existing.departmentId !== departmentId) && openTickets().some((ticket) => ticket.assigned_staff?.id === id)) throw new Error('ابتدا تیکت‌های باز این کارمند را به همکار یا صف ارجاع دهید');
      const account = { id, role, name, active, departmentId, coordinatesQueue, password: password || existing.password,
        passwordVersion: (existing?.passwordVersion ?? 0) + (password ? 1 : 0) };
      if (existing) data.accounts[index] = account; else data.accounts.push(account);
      write(data);
      return withoutPassword(account);
    },
    saveDepartment({ id, name, active }) {
      const data = read();
      const existing = id == null ? null : data.departments.find((entry) => entry.id === id);
      if (existing && name !== undefined) throw new Error('نام دپارتمان پس از ایجاد قابل تغییر نیست');
      name = existing?.name ?? (name ?? '').trim();
      if (!name || name.length > 80 || (id != null && !existing)) throw new Error('دپارتمان یا نام واردشده معتبر نیست');
      if (data.departments.some((entry) => entry.id !== id && searchKey(entry.name) === searchKey(name))) throw new Error('این نام قبلاً ثبت شده است');
      if (existing && !active && (data.accounts.some((entry) => entry.role === 'staff' && entry.active && entry.departmentId === id) || openTickets().some((ticket) => ticket.department.id === id))) throw new Error('دپارتمان دارای کارمند فعال یا تیکت باز است');
      const department = { id: existing?.id ?? Math.max(0, ...data.departments.map((entry) => entry.id)) + 1, name, active: !!active };
      if (existing) Object.assign(existing, department); else data.departments.push(department);
      write(data);
      return department;
    },
  };
}

export const browserStorage = typeof window === 'undefined' ? undefined : {
  getItem: (key) => window.localStorage.getItem(key),
  setItem: (key, value) => window.localStorage.setItem(key, value),
};
export const directory = createDirectory(browserStorage);
