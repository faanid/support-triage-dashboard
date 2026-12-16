import { useEffect, useRef, useState } from 'react';
import type { Draft, Message } from '../types';
import { DraftRequestError, requestDraft } from '../api';
import { formatCategory } from '../format';

function AttentionRow({message, minutes}: {message: Message; minutes?: number}) {
  const [draft, setDraft] = useState<Draft | null>(null);
  const [busy, setBusy] = useState(false);
  const [warning, setWarning] = useState<string | null>(null);
  const [copyState, setCopyState] = useState<'idle'|'copying'|'done'|'error'>('idle');
  const pending = useRef<AbortController | null>(null);
  useEffect(() => () => pending.current?.abort(), []);

  async function generate() {
    if (pending.current) return;
    const controller = new AbortController();
    pending.current = controller;
    setBusy(true); setDraft(null); setWarning(null); setCopyState('idle');
    try {
      const reply = await requestDraft(message, controller.signal);
      if (!controller.signal.aborted) setDraft(reply);
    } catch (error) {
      if (!controller.signal.aborted) setWarning(error instanceof DraftRequestError ? error.message : 'پیش‌نویس قابل تأیید نیست و نمایش داده نشد.');
    } finally {
      pending.current = null;
      if (!controller.signal.aborted) setBusy(false);
    }
  }

  async function approve() {
    if (!draft?.draft.trim() || busy || copyState === 'copying') return;
    setCopyState('copying');
    try {
      await navigator.clipboard.writeText(draft.draft);
      setCopyState('done');
    } catch {
      setCopyState('error');
    }
  }
  return <li data-testid="attention-row" data-message-id={message.message_id} data-business-minutes-left={minutes}>
    <div className="row-head"><strong dir="auto">{message.subject || 'بدون عنوان'}</strong>
      <bdi dir="ltr">{message.message_id}</bdi></div>
    <div className="row-meta"><span className="category-tag">{formatCategory(message.category)}</span>{message.order_ref && <bdi dir="ltr">{message.order_ref}</bdi>}</div>
    <p className="customer-message" dir="auto">{message.body}</p>
    <div className="row-actions"><p className={minutes === undefined ? 'unknown-deadline' : minutes <= 0 ? 'overdue' : 'remaining'}>
      {minutes === undefined ? 'زمان دریافت نامعتبر؛ مهلت نامشخص' :
        minutes > 0 ? minutes + ' دقیقه کاری باقی مانده' : Math.abs(minutes) + ' دقیقه کاری از مهلت گذشته'}
    </p>
    <button type="button" data-testid="draft-button" disabled={busy || copyState === 'copying'} onClick={generate}>
      {busy ? 'در حال تهیه پیش‌نویس…' : draft ? 'تهیه دوباره پیش‌نویس' : 'تهیه پیش‌نویس پاسخ'}</button></div>
    {warning && <p data-testid="draft-warning" role="alert" className="error">{warning}</p>}
    {draft && <div className="draft-box"><label>متن پاسخ برای بازبینی
      <textarea data-testid="draft-text" lang={draft.language} dir="auto" value={draft.draft}
        disabled={copyState === 'copying'} onChange={e => {setDraft({...draft, draft:e.target.value}); setCopyState('idle');}}/>
      </label>
      <button data-testid="draft-approve" disabled={!draft.draft.trim() || copyState === 'copying'} onClick={approve}>تأیید و کپی متن</button>
      {copyState === 'done' && <p role="status">متن تأییدشده کپی شد.</p>}
      {copyState === 'error' && <p role="status">کپی خودکار ممکن نشد. متن را انتخاب و دستی کپی کنید.</p>}
    </div>}
  </li>;
}

export default function AttentionList({messages, minutes}: {messages: Message[]; minutes: Map<string, number>}) {
  return <section className="card attention-card"><div className="panel-heading"><div><h2>نیازمند پیگیری <small>({messages.length})</small></h2><p className="muted">اولویت‌بندی بر اساس مهلت کاری</p></div><span className="live-label">به‌روزرسانی خودکار</span></div>
    {!messages.length ? <p>پیامی برای پیگیری وجود ندارد.</p> :
      <ul className="attention-list" tabIndex={0} aria-label="فهرست پیام‌های نیازمند پیگیری">{messages.map(m =>
        <AttentionRow key={m.message_id} message={m} minutes={minutes.get(m.message_id)}/>)}</ul>}
  </section>;
}
