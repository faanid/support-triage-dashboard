import type { Message } from '../types';
import { formatCategory, formatDate } from '../format';

export default function MessagesTable({ messages, minutes }: { messages: Message[]; minutes: Map<string, number> }) {
  return <section className="card messages-card"><div className="panel-heading"><div><h2>همه پیام‌ها <small>({messages.length})</small></h2><p className="muted">جزئیات پیام‌های فایل، شامل موارد تکراری</p></div></div>
    {!messages.length ? <p>پیامی در فایل وجود ندارد.</p> :
    <div className="table-wrap" tabIndex={0} aria-label="جدول پیام‌ها"><table><thead><tr>
      {['شناسه','موضوع','وضعیت','سفارش','کانال','دریافت (UTC)','عنوان','متن پیام'].map(label => <th key={label}>{label}</th>)}
    </tr></thead><tbody>{messages.map((m, index) => <tr key={index}>
      <td><bdi dir="ltr">{m.message_id}</bdi></td><td>{formatCategory(m.category)}</td>
      <td>{m.duplicate_of !== null ? <><span className="status-tag">تکرار</span><bdi className="duplicate-id" dir="ltr">{m.duplicate_of}</bdi></> :
        m.answered_at !== null ? <span className="status-tag answered">پاسخ داده شده</span> : (minutes.get(m.message_id) ?? Infinity) <= 0 ? <span className="status-tag overdue">مهلت گذشته</span> : <span className="status-tag unanswered">بی‌پاسخ</span>}</td>
      <td><bdi dir="ltr">{m.order_ref ?? '—'}</bdi></td><td><bdi>{m.channel}</bdi></td>
      <td><bdi dir="ltr">{formatDate(m.received_at)}</bdi></td><td dir="auto">{m.subject}</td><td dir="auto">{m.body}</td>
    </tr>)}</tbody></table></div>}
  </section>;
}
