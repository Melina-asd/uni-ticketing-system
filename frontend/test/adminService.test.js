import test from 'node:test';
import assert from 'node:assert/strict';
import { createAdminService } from '../src/services/adminService.js';
import { createDirectory } from '../src/services/directoryService.js';

const adminService = () => createAdminService(createDirectory(), () => ({ role: 'admin' }));

test('account updates preserve the original role and identifier', () => {
  const service = adminService();
  const target = { role: 'staff', id: '20002' };
  const changes = { name: 'سارا کریمی‌پور', active: true, departmentId: 1 };
  for (const identity of [{ id: '23456' }, { role: 'student' }]) {
    assert.throws(() => service.saveAccount({ ...changes, ...identity }, target), /قابل تغییر نیستند/);
  }
  assert.throws(() => service.saveAccount(changes, { ...target, id: '23456' }), /حساب پیدا نشد/);
  const updated = service.saveAccount(changes, target);
  assert.equal(updated.id, target.id);
  assert.equal(updated.role, target.role);
  assert.equal(updated.name, changes.name);
  assert.equal(Object.hasOwn(updated, 'password'), false);
  assert.equal(service.saveAccount({ id: '۱۴۰۴۰۰۰۲', role: 'student', name: 'رضا امیری', password: '12345678', active: true }).id, '14040002');
});

test('department creation accepts a name, but existing departments only accept status updates', () => {
  const service = adminService();
  const department = service.saveDepartment({ name: 'پژوهش', active: true });
  assert.throws(() => service.saveDepartment({ id: department.id, name: 'پشتیبانی', active: false }), /قابل تغییر نیست/);
  assert.throws(() => service.saveDepartment({ id: 1, active: false }), /کارمند فعال/);
  assert.deepEqual(service.saveDepartment({ id: department.id, active: false }), { ...department, active: false });
});
