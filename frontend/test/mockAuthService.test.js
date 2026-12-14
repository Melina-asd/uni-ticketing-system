import assert from 'node:assert/strict';
import { test } from 'node:test';
import { createMockAuthService } from '../src/services/authService.js';

test('fictional account can sign in, change its password, and sign in again', async () => {
  const auth = createMockAuthService();
  const original = { username: '۱۴۰۴۰۰۰۱', password: '۰۰۰۰۰۰۰۰' };
  const changed = { currentPassword: original.password, newPassword: 'Ticket42' };
  await assert.rejects(auth.changePassword(changed));
  await assert.rejects(auth.signIn({ ...original, password: 'wrong' }));
  assert.deepEqual(await auth.signIn(original), { studentNumber: '14040001', fullName: 'علی رضایی' });
  await assert.rejects(auth.changePassword({ ...changed, currentPassword: 'wrong' }));
  await assert.rejects(auth.changePassword({ ...changed, newPassword: 'short' }), /حداقل ۸ کاراکتر/);
  await assert.rejects(auth.changePassword({ ...changed, newPassword: '00000000' }));
  await auth.changePassword(changed);
  await auth.signOut();
  await assert.rejects(auth.changePassword(changed));
  await assert.rejects(auth.signIn(original));
  assert.deepEqual(await auth.signIn({ ...original, password: changed.newPassword }), { studentNumber: '14040001', fullName: 'علی رضایی' });
});

test('staff password changes apply only to the signed-in staff account', async () => {
  const auth = createMockAuthService();
  const staff = { username: '20001', password: '11111111', staff: true };
  const changed = { currentPassword: staff.password, newPassword: 'StaffPass42' };
  await auth.signIn(staff);
  await assert.rejects(auth.changePassword({ ...changed, currentPassword: 'wrong' }));
  await auth.changePassword(changed);
  await auth.signOut();
  await assert.rejects(auth.signIn(staff));
  assert.equal((await auth.signIn({ ...staff, password: changed.newPassword })).id, staff.username);
  assert.equal((await auth.signIn({ ...staff, username: '20002' })).id, '20002');
  assert.equal((await auth.signIn({ username: '14040001', password: '00000000' })).studentNumber, '14040001');
});
