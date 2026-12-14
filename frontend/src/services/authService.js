import { directory, createDirectory } from './directoryService.js';
import { normalizeDigits, minimumPasswordLength, shortPasswordMessage } from './accountFields.js';
export { normalizeDigits, minimumPasswordLength, shortPasswordMessage } from './accountFields.js';

// Demo-only sessions and user-initiated password changes live in memory.
export function createMockAuthService(accounts = createDirectory()) {
  const changedPasswords = new Map();
  let session = null;
  const keyOf = ({ role, id }) => `${role}:${id}`;
  const matches = (record, value) => {
    const changed = changedPasswords.get(keyOf(record));
    return changed && changed.version === (record.passwordVersion ?? 0)
      ? value === changed.value : value === record.password || normalizeDigits(value) === record.password;
  };

  function getAccount() {
    if (!session) return null;
    const record = accounts.getAccount(session.role, session.id);
    if (!record?.active || (record.passwordVersion ?? 0) !== session.version) return null;
    if (record.role === 'student') return { studentNumber: record.id, fullName: record.name };
    if (record.role === 'admin') return { role: 'admin', id: record.id, fullName: record.name };
    const department = accounts.getDepartment(record.departmentId);
    return department?.active ? { role: 'staff', id: record.id, fullName: record.name,
      department: { id: department.id, name: department.name }, coordinatesQueue: !!record.coordinatesQueue } : null;
  }

  return {
    async signIn({ username, password, staff = false, admin = false }) {
      const role = admin ? 'admin' : staff ? 'staff' : 'student';
      const record = accounts.getAccount(role, normalizeDigits(username.trim()));
      if (!record?.active || !matches(record, password) || (staff && !accounts.getDepartment(record.departmentId)?.active)) {
        throw new Error(`${admin ? 'شناسه مدیر' : staff ? 'شماره پرسنلی' : 'شماره دانشجویی'} یا رمز عبور نامعتبر است`);
      }
      session = { role, id: record.id, version: record.passwordVersion ?? 0 };
      return getAccount();
    },
    getAccount,
    async changePassword({ currentPassword, newPassword }) {
      if (!getAccount()) throw new Error('برای تغییر رمز، ورود به حساب کاربری الزامی است');
      const record = accounts.getAccount(session.role, session.id);
      if (!matches(record, currentPassword)) throw new Error('رمز فعلی نامعتبر است');
      if (newPassword.length < minimumPasswordLength || !newPassword.trim()) throw new Error(shortPasswordMessage);
      if (matches(record, newPassword)) throw new Error('رمز جدید باید با رمز فعلی متفاوت باشد');
      changedPasswords.set(keyOf(record), { version: session.version, value: newPassword });
    },
    async signOut() { session = null; },
  };
}

export const authService = createMockAuthService(directory);
