import { useEffect, useMemo, useRef, useState } from 'react';
import { analyze, countdown } from './api';
import type { AnalyzeResult, Message } from './types';
import UploadForm from './components/UploadForm';
import SummaryTiles from './components/SummaryTiles';
import CategoryBreakdown from './components/CategoryBreakdown';
import AttentionList from './components/AttentionList';
import MessagesTable from './components/MessagesTable';

function validReceipt(m: Message) {
  return m.received_at !== null && !m.received_at_error && Number.isFinite(Date.parse(m.received_at));
}

function Report({result}: {result: AnalyzeResult}) {
  const candidates = useMemo(() => result.messages.filter(m =>
    m.severity === 'high' && m.duplicate_of === null && m.answered_at === null), [result]);
  const [minutes, setMinutes] = useState(() => new Map(candidates.flatMap(m =>
    validReceipt(m) && Number.isSafeInteger(m.business_minutes_left)
      ? [[m.message_id, m.business_minutes_left!] as const] : [])));
  const [stale, setStale] = useState(false);

  useEffect(() => {
    const payload = candidates.filter(validReceipt).map(({message_id, received_at}) => ({message_id, received_at}));
    if (!payload.length) return;
    let active: AbortController | null = null;
    let disposed = false;
    async function refresh() {
      if (active || disposed) return;
      active = new AbortController();
      const timeout = window.setTimeout(() => active?.abort(), 25000);
      try {
        const updated = await countdown(payload, active.signal);
        if (!disposed) { setMinutes(updated); setStale(false); }
      } catch {
        if (!disposed) setStale(true);
      } finally {
        window.clearTimeout(timeout);
        active = null;
      }
    }
    const timer = window.setInterval(refresh, 30000);
    window.addEventListener('focus', refresh);
    return () => {
      disposed = true;
      active?.abort();
      window.clearInterval(timer);
      window.removeEventListener('focus', refresh);
    };
  }, [candidates]);

  const sorted = [...candidates].sort((a,b) =>
    (minutes.get(a.message_id) ?? Infinity) - (minutes.get(b.message_id) ?? Infinity));
  const urgent = candidates.filter(m => (minutes.get(m.message_id) ?? Infinity) <= 0).length;
  return <>
    {stale && <p className="notice" role="status">به‌روزرسانی مهلت‌ها انجام نشد. آخرین مقادیر تأییدشده نمایش داده می‌شوند.</p>}
    <SummaryTiles total={result.total_unique_messages} urgent={urgent}/>
    <div className="work-grid">
      <AttentionList messages={sorted} minutes={minutes}/>
      <CategoryBreakdown total={result.total_unique_messages} counts={result.category_counts}/>
    </div>
    <MessagesTable messages={result.messages} minutes={minutes}/>
  </>;
}

export default function App() {
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(false);
  const request = useRef<AbortController | null>(null);
  useEffect(() => () => request.current?.abort(), []);
  function clear() {
    request.current?.abort();
    request.current = null;
    setResult(null); setLoading(false); setError(false);
  }
  async function submit(file: File) {
    if (request.current) return;
    const controller = new AbortController();
    request.current = controller;
    setResult(null); setError(false); setLoading(true);
    try {
      const report = await analyze(file, controller.signal);
      if (!controller.signal.aborted) setResult(report);
    } catch {
      if (!controller.signal.aborted) setError(true);
    } finally {
      if (request.current === controller) { request.current = null; setLoading(false); }
    }
  }
  return <main className="container"><header className="page-header">
    <div className="brand"><span className="brand-mark" aria-hidden="true"><svg viewBox="0 0 32 32" fill="none"><path d="M6 17v-2a10 10 0 0 1 20 0v2M6 16H5a2 2 0 0 0-2 2v3a2 2 0 0 0 2 2h3v-7H6Zm20 0h1a2 2 0 0 1 2 2v3a2 2 0 0 1-2 2h-3v-7h2ZM24 23c0 3-3 5-7 5" stroke="currentColor" strokeWidth="2.3" strokeLinecap="round" strokeLinejoin="round"/></svg></span>
      <div><span className="eyebrow">مدیریت عملیات پشتیبانی</span><h1>داشبورد پشتیبانی مشتریان</h1></div></div>
    <span className="header-note">مدیریت پیام‌ها و مهلت پاسخ</span>
  </header>
    <UploadForm onSelect={clear} onSubmit={submit} loading={loading}/>
    {error && <p role="alert" className="error">بررسی فایل انجام نشد. فایل پیام‌ها را بررسی کنید و دوباره تلاش کنید.</p>}
    {!result && !loading && !error && <div className="card empty-state"><h2>گزارش پیام‌ها</h2><p className="muted">برای مشاهده گزارش، فایل پیام‌ها را انتخاب و بررسی کنید.</p></div>}
    {result && <Report result={result}/>}
  </main>;
}
