import { Link } from 'react-router-dom';

export default function StudentProfile({ account }) {
  return <section className="panel account-panel" aria-labelledby="profile-title">
    <div className="page-intro"><h1 id="profile-title">حساب کاربری</h1></div>
    <dl className="fields metadata">
      <div><dt>نام و نام خانوادگی</dt><dd>{account.fullName}</dd></div>
      <div><dt>شماره دانشجویی</dt><dd><bdi>{account.studentNumber}</bdi></dd></div>
    </dl>
    <Link className="secondary-button" to="/account/password">تغییر رمز عبور</Link>
  </section>;
}
