import { useState } from 'react';
import { Link } from 'react-router-dom';
import { authService, minimumPasswordLength, shortPasswordMessage } from '../services/authService.js';

export default function AccountForm({ change = false, staff = false, admin = false, onSignIn }) {
  const [error, setError] = useState('');
  const [success, setSuccess] = useState(false);
  const [pending, setPending] = useState(false);

  async function submit(event) {
    event.preventDefault();
    if (pending) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    setError('');
    setSuccess(false);
    if (change && data.get('newPassword').length < minimumPasswordLength) {
      setError(shortPasswordMessage);
      return;
    }
    if (change && data.get('newPassword') !== data.get('confirmation')) {
      setError('رمز جدید و تکرار آن یکسان نیستند');
      return;
    }
    setPending(true);
    try {
      if (change) {
        await authService.changePassword({ currentPassword: data.get('password'), newPassword: data.get('newPassword') });
        form.reset();
        setSuccess(true);
      } else {
        onSignIn(await authService.signIn({ username: data.get('username'), password: data.get('password'), staff, admin }));
      }
    } catch (cause) {
      setError(cause.message || 'انجام عملیات ناموفق بود');
    } finally {
      setPending(false);
    }
  }

  return <section className="panel account-panel" aria-labelledby="account-title">
    <div className="page-intro">
      <h1 id="account-title">{change ? 'تغییر رمز عبور' : staff ? 'ورود کارمندان' : admin ? 'ورود مدیر سامانه' : 'ورود به سامانه'}</h1>
    </div>
    <form onSubmit={submit}>
      <fieldset disabled={pending}>
        {!change && <label>{admin ? 'شناسه مدیر' : staff ? 'شماره پرسنلی' : 'شماره دانشجویی'}<input name="username" autoComplete="username" inputMode="numeric" dir="ltr" required /></label>}
        <label>{change ? 'رمز فعلی' : 'رمز عبور'}<input name="password" type="password" autoComplete="current-password" dir="ltr" required /></label>
        {change && <>
          <label>رمز جدید<input name="newPassword" type="password" autoComplete="new-password" dir="ltr" required /></label>
          <label>تکرار رمز جدید<input name="confirmation" type="password" autoComplete="new-password" dir="ltr" required /></label>
        </>}
      </fieldset>
      {error && <p role="alert" className="error">{error}</p>}
      {success && <p role="status" className="success">رمز عبور تغییر کرد</p>}
      <button className="button" type="submit" disabled={pending}>{change ? 'ذخیره رمز جدید' : 'ورود'}</button>
      {change && <Link className="back-link" to={admin ? '/admin/account' : staff ? '/staff/account' : '/account'}>بازگشت به حساب کاربری</Link>}
      {!change && <div className="staff-actions"><Link className="back-link" to={staff || admin ? '/login' : '/staff/login'}>{staff || admin ? 'دانشجویان' : 'کارمندان'}</Link>
        {!admin && <Link className="back-link" to="/admin/login">ورود مدیر</Link>}</div>}
    </form>
  </section>;
}
