import { StrictMode, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { HashRouter, Link, NavLink, Navigate, Outlet, Route, Routes } from 'react-router-dom';
import AccountForm from './pages/AccountForm.jsx';
import AccountProfile from './pages/AccountProfile.jsx';
import { authService } from './services/authService.js';
import TicketList from './pages/TicketList.jsx';
import NewTicket from './pages/NewTicket.jsx';
import TicketDetail from './pages/TicketDetail.jsx';
import StaffTicketList from './pages/StaffTicketList.jsx';
import StaffTicketDetail from './pages/StaffTicketDetail.jsx';
import AdminPanel from './pages/AdminPanel.jsx';
import Icon from './Icon.jsx';
import ThemeToggle from './ThemeToggle.jsx';
import './styles.css';

function App() {
  const [account, setAccount] = useState(null);
  const isStaff = account?.role === 'staff';
  const isAdmin = account?.role === 'admin';
  const isStudent = !!account?.studentNumber;
  const home = isAdmin ? '/admin/accounts' : isStaff ? '/staff/tickets' : '/tickets';

  async function signOut() {
    await authService.signOut();
    setAccount(null);
  }

  return <HashRouter>
    <header className="site-header">
      <div className="shell topbar">
        <Link to={account ? home : '/login'} className="brand">
          <span className="brand-mark"><Icon name="ticket" size={23} /></span>
          <span><strong lang="en" dir="ltr">UniTicket</strong><small>پشتیبانی دانشگاه</small></span>
        </Link>
        {isStaff && <nav className="account-nav" aria-label="منوی کارمند">
          <NavLink to="/staff/tickets"><Icon name="list" /> تیکت‌های دپارتمان</NavLink>
          <NavLink to="/staff/account">حساب کاربری</NavLink>
          <button type="button" className="nav-exit" onClick={signOut}>خروج</button>
        </nav>}
        {isAdmin && <nav className="account-nav" aria-label="منوی مدیر">
          <NavLink to="/admin/accounts">حساب‌ها</NavLink>
          <NavLink to="/admin/departments">دپارتمان‌ها</NavLink>
          <NavLink to="/admin/account">حساب کاربری</NavLink>
          <button type="button" className="nav-exit" onClick={signOut}>خروج</button>
        </nav>}
        {isStudent && <nav className="account-nav" aria-label="منوی دانشجو">
          <NavLink to="/tickets" end><Icon name="list" /> تیکت‌های من</NavLink>
          <NavLink to="/tickets/new"><Icon name="plus" /> ثبت تیکت</NavLink>
          <NavLink to="/account">حساب کاربری</NavLink>
          <button type="button" className="nav-exit" onClick={signOut}>خروج</button>
        </nav>}
        <ThemeToggle />
      </div>
    </header>
    <main className="shell workspace">
      <Routes>
        <Route path="/" element={<Navigate to={account ? home : '/login'} replace />} />
        <Route path="/login" element={account ? <Navigate to={home} replace /> : <AccountForm key="login" onSignIn={setAccount} />} />
        <Route path="/staff/login" element={account ? <Navigate to={home} replace /> : <AccountForm key="staff-login" staff onSignIn={setAccount} />} />
        <Route element={isStaff ? <Outlet /> : <Navigate to={account ? home : '/staff/login'} replace />}>
          <Route path="/staff/tickets" element={<StaffTicketList account={account} />} />
          <Route path="/staff/tickets/:id" element={<StaffTicketDetail account={account} />} />
          <Route path="/staff/account" element={<AccountProfile account={account} />} />
          <Route path="/staff/account/password" element={<AccountForm key="staff-password" staff change />} />
        </Route>
        <Route path="/admin/login" element={account ? <Navigate to={home} replace /> : <AccountForm key="admin-login" admin onSignIn={setAccount} />} />
        <Route element={isAdmin ? <Outlet /> : <Navigate to={account ? home : '/admin/login'} replace />}>
          <Route path="/admin" element={<Navigate to="/admin/accounts" replace />} />
          <Route path="/admin/accounts" element={<AdminPanel key="accounts" section="accounts" />} />
          <Route path="/admin/departments" element={<AdminPanel key="departments" section="departments" />} />
          <Route path="/admin/account" element={<AccountProfile account={account} />} />
          <Route path="/admin/account/password" element={<AccountForm key="admin-password" admin change />} />
        </Route>
        <Route element={isStudent ? <Outlet /> : <Navigate to={account ? home : '/login'} replace />}>
          <Route path="/account" element={<AccountProfile account={account} />} />
          <Route path="/account/password" element={<AccountForm key="password" change />} />
          <Route path="/tickets" element={<TicketList />} />
          <Route path="/tickets/new" element={<NewTicket />} />
          <Route path="/tickets/:id" element={<TicketDetail />} />
          <Route path="*" element={<section className="panel"><h1>صفحه پیدا نشد</h1><Link to="/tickets">بازگشت به تیکت‌های من</Link></section>} />
        </Route>
      </Routes>
    </main>
  </HashRouter>;
}

createRoot(document.getElementById('root')).render(<StrictMode><App /></StrictMode>);
