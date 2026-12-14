import { Link } from 'react-router-dom';

export default function AccountProfile({ account }) {
  const staff = account.role === 'staff';
  return <section className="panel account-panel" aria-labelledby="profile-title">
    <div className="page-intro"><h1 id="profile-title">حساب کاربری</h1></div>
    <dl className="fields metadata">
      <div><dt>نام و نام خانوادگی</dt><dd>{account.fullName}</dd></div>
      <div><dt>{staff ? 'شماره پرسنلی' : 'شماره دانشجویی'}</dt><dd><bdi>{staff ? account.id : account.studentNumber}</bdi></dd></div>
      {staff && <>
        <div><dt>دپارتمان</dt><dd>{account.department.name}</dd></div>
        <div><dt>نقش</dt><dd>{account.coordinatesQueue ? 'مسئول ارجاع دپارتمان' : 'کارشناس دپارتمان'}</dd></div>
      </>}
    </dl>
    <Link className="secondary-button" to={staff ? '/staff/account/password' : '/account/password'}>تغییر رمز عبور</Link>
  </section>;
}
