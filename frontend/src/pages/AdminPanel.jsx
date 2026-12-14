import { useId, useLayoutEffect, useRef, useState } from 'react';
import { adminService } from '../services/adminService.js';
import { roleNames } from '../services/directoryService.js';
import { searchKey } from '../services/accountFields.js';

const number = new Intl.NumberFormat('fa-IR');
const pageSize = 15;

function EditorDialog({ title, error, onCancel, children }) {
  const dialog = useRef(null);
  const headingId = useId();
  useLayoutEffect(() => {
    const element = dialog.current;
    element.showModal();
    return () => element.close();
  }, []);
  return <dialog className="admin-dialog" ref={dialog} aria-labelledby={headingId} onCancel={(event) => { event.preventDefault(); onCancel(); }}>
    <header className="admin-dialog-header">
      <h2 id={headingId}>{title}</h2>
      <button type="button" className="secondary-button admin-dialog-close" aria-label="بستن پنجره" onClick={onCancel}>×</button>
    </header>
    {error && <p role="alert" className="error">{error}</p>}
    {children}
  </dialog>;
}

function AccountEditor({ account, departments, onSave, onCancel }) {
  const [role, setRole] = useState(account.role ?? 'student');
  const [active, setActive] = useState(account.active ?? true);
  const [coordinatesQueue, setCoordinatesQueue] = useState(!!account.coordinatesQueue);
  const [departmentId, setDepartmentId] = useState(String(account.departmentId ?? ''));
  const [confirmed, setConfirmed] = useState(false);
  const willCoordinate = role === 'staff' && active && coordinatesQueue;
  const queueChange = !!account.id && (willCoordinate !== !!account.coordinatesQueue ||
    (willCoordinate && departmentId !== String(account.departmentId)));
  const numberLabel = role === 'staff' ? 'شماره پرسنلی' : 'شماره دانشجویی';
  return <form className="admin-edit" onSubmit={(event) => {
    event.preventDefault();
    if (queueChange && !confirmed) return;
    const values = new FormData(event.currentTarget);
    onSave({ ...(!account.id && { id: values.get('id'), role }), name: values.get('name'), password: values.get('password'), departmentId,
      active, coordinatesQueue: willCoordinate });
  }}>
    {account.id && <div className="admin-fixed">
      <dl className="fields metadata"><div><dt>نقش حساب</dt><dd>{roleNames[role]}</dd></div>
        <div><dt>{numberLabel}</dt><dd><bdi>{account.id}</bdi></dd></div></dl>
      <p className="muted">نقش حساب و شماره آن پس از ایجاد قابل تغییر نیستند.</p>
    </div>}
    <div className="fields">
      {!account.id && <><label>نقش<select value={role} onChange={(event) => setRole(event.target.value)}>
        <option value="student">دانشجو</option><option value="staff">کارمند</option>
      </select></label>
      <label>{numberLabel}<input name="id" dir="ltr" inputMode="numeric" maxLength={18} required /></label></>}
      <label>نام و نام خانوادگی<input name="name" defaultValue={account.name} maxLength={100} required /></label>
      <label>{account.id ? 'رمز جایگزین (اختیاری)' : 'رمز اولیه'}<input name="password" type="password" dir="ltr" autoComplete="new-password" required={!account.id} minLength={8} /></label>
      {role === 'staff' && <label>دپارتمان<select name="departmentId" value={departmentId} onChange={(event) => { setDepartmentId(event.target.value); setConfirmed(false); }} required>
        <option value="">انتخاب دپارتمان</option>
        {departments.filter(({ id, active }) => active || id === account.departmentId).map(({ id, name, active }) => <option key={id} value={id}>{name}{active ? '' : ' (غیرفعال)'}</option>)}
      </select></label>}
    </div>
    <label className="admin-check"><input name="active" type="checkbox" checked={active} onChange={(event) => { setActive(event.target.checked); setConfirmed(false); }} /> حساب فعال</label>
    {role === 'staff' && <label className="admin-check"><input name="coordinatesQueue" type="checkbox" checked={active && coordinatesQueue} disabled={!active} onChange={(event) => { setCoordinatesQueue(event.target.checked); setConfirmed(false); }} /> مسئول صف و ارجاع دپارتمان</label>}
    {queueChange && <label className="admin-check admin-fixed"><input type="checkbox" required checked={confirmed} onChange={(event) => setConfirmed(event.target.checked)} /> تغییر دسترسی مسئول صف این کارمند را تأیید می‌کنم.</label>}
    <div className="staff-actions"><button className="button">ذخیره حساب</button><button type="button" className="secondary-button" onClick={onCancel}>انصراف</button></div>
  </form>;
}

function DepartmentEditor({ department, onSave, onCancel }) {
  return <form className="admin-edit" onSubmit={(event) => {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    onSave(department.id ? { id: department.id, active: values.has('active') } : { name: values.get('name'), active: values.has('active') });
  }}>
    {department.id ? <div className="admin-fixed">
      <dl className="metadata"><div><dt>نام دپارتمان</dt><dd>{department.name}</dd></div></dl>
      <p className="muted">نام دپارتمان پس از ایجاد قابل تغییر نیست.</p>
    </div> : <label>نام دپارتمان<input name="name" maxLength={80} required /></label>}
    <label className="admin-check"><input name="active" type="checkbox" defaultChecked={department.active ?? true} /> دپارتمان فعال</label>
    <div className="staff-actions"><button className="button">ذخیره دپارتمان</button><button type="button" className="secondary-button" onClick={onCancel}>انصراف</button></div>
  </form>;
}

export default function AdminPanel({ section }) {
  const [data, setData] = useState(adminService.snapshot);
  const [editing, setEditing] = useState(null);
  const [query, setQuery] = useState('');
  const [role, setRole] = useState('');
  const [page, setPage] = useState(0);
  const [notice, setNotice] = useState('');
  const [error, setError] = useState('');
  const accounts = section === 'accounts';
  const label = accounts ? 'حساب' : 'دپارتمان';
  const title = accounts ? 'مدیریت حساب‌ها' : 'مدیریت دپارتمان‌ها';
  const departmentMap = new Map(data.departments.map((department) => [department.id, department]));
  const coordinators = new Map(data.accounts.filter((entry) => entry.active && entry.coordinatesQueue).map((entry) => [entry.departmentId, entry.name]));
  const result = (accounts ? data.accounts : data.departments).filter((entry) => (!role || entry.role === role) &&
    searchKey(`${entry.name} ${entry.id} ${departmentMap.get(entry.departmentId)?.name ?? ''}`).includes(searchKey(query)));
  const lastPage = Math.max(0, Math.ceil(result.length / pageSize) - 1);
  const current = Math.min(page, lastPage);

  function open(entry) { setEditing(entry); setError(''); setNotice(''); }
  function save(values) {
    try {
      if (accounts) adminService.saveAccount(values, editing.id ? { id: editing.id, role: editing.role } : undefined);
      else adminService.saveDepartment(values);
      setData(adminService.snapshot());
      open(null);
      setNotice(`${label} ذخیره شد`);
    } catch (cause) { setError(cause.message); }
  }

  return <>
    <section className="hero"><div className="hero-copy"><p className="eyebrow">پنل مدیر سامانه</p><h1>{title}</h1></div></section>
    <section className="panel" aria-label={title}>
      <button className="button" type="button" aria-haspopup="dialog" onClick={() => open({})}>ایجاد {label}</button>
      {editing && <EditorDialog title={editing.id ? (accounts ? 'ویرایش حساب' : 'تغییر وضعیت دپارتمان') : `ایجاد ${label}`} error={error} onCancel={() => open(null)}>
        {accounts ? <AccountEditor account={editing} departments={data.departments} onSave={save} onCancel={() => open(null)} />
          : <DepartmentEditor department={editing} onSave={save} onCancel={() => open(null)} />}
      </EditorDialog>}
      {notice && <p role="status" className="success">{notice}</p>}
      <div className="fields admin-tools">
        <label>{accounts ? 'جست‌وجوی حساب' : 'جست‌وجوی دپارتمان'}<input type="search" value={query} onChange={(event) => { setQuery(event.target.value); setPage(0); }} /></label>
        {accounts && <label>فیلتر نقش<select value={role} onChange={(event) => { setRole(event.target.value); setPage(0); }}><option value="">همه نقش‌ها</option>
          {Object.entries(roleNames).map(([key, name]) => <option key={key} value={key}>{name}</option>)}
        </select></label>}
      </div>
      {!result.length ? <p role="status" className="muted">موردی پیدا نشد.</p> : <ul className="admin-list">
        {result.slice(current * pageSize, (current + 1) * pageSize).map((entry) => <li key={`${entry.role ?? 'department'}:${entry.id}`}>
          <div><h3>{entry.name}</h3><p className="muted">
            {accounts ? <>{roleNames[entry.role]} · <bdi>{entry.id}</bdi>{entry.departmentId ? ` · ${departmentMap.get(entry.departmentId)?.name ?? '—'}` : ''}{entry.coordinatesQueue ? ' · مسئول صف' : ''}</>
              : <>مسئول صف: {coordinators.get(entry.id) ?? 'تعیین نشده'}</>}
            {' · '}{entry.active ? 'فعال' : 'غیرفعال'}</p></div>
          {entry.role !== 'admin' && <button className="secondary-button" type="button" aria-haspopup="dialog" aria-label={`${accounts ? 'ویرایش' : 'تغییر وضعیت'} ${entry.name}`} onClick={() => open(entry)}>{accounts ? 'ویرایش' : 'تغییر وضعیت'}</button>}
        </li>)}
      </ul>}
      {lastPage > 0 && <div className="staff-actions" aria-label="صفحه‌بندی">
        <button className="secondary-button" type="button" disabled={!current} onClick={() => setPage(current - 1)}>صفحه قبل</button>
        <span>صفحه {number.format(current + 1)} از {number.format(lastPage + 1)}</span>
        <button className="secondary-button" type="button" disabled={current === lastPage} onClick={() => setPage(current + 1)}>صفحه بعد</button>
      </div>}
    </section>
  </>;
}
