import { authService } from './authService.js';
import { directory } from './directoryService.js';

export function createAdminService(data, getAccount) {
  function allow() {
    if (getAccount()?.role !== 'admin') throw new Error('این عملیات فقط برای مدیر سامانه مجاز است');
  }
  return {
    snapshot() { allow(); return { accounts: data.listAccounts(), departments: data.listDepartments() }; },
    saveAccount(fields, target) { allow(); return data.saveAccount(fields, target); },
    saveDepartment(fields) { allow(); return data.saveDepartment(fields); },
  };
}
export const adminService = createAdminService(directory, authService.getAccount);
