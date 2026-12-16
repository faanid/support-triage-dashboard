import type { AnalyzeResult, Draft, Message } from './types';

async function readJson(url: string, init: RequestInit) {
  const response = await fetch(url, init);
  if (!response.ok) throw new Error('Request failed');
  return response.json();
}

function postJson(url: string, data: unknown, signal: AbortSignal) {
  return readJson(url, {method: 'POST', signal, headers: {'Content-Type': 'application/json'}, body: JSON.stringify(data)});
}

export function analyze(file: File, signal: AbortSignal): Promise<AnalyzeResult> {
  const form = new FormData();
  form.append('file', file);
  return readJson('/api/analyze?now=' + encodeURIComponent(new Date().toISOString()), {method: 'POST', body: form, signal});
}

export async function countdown(messages: Pick<Message, 'message_id' | 'received_at'>[], signal: AbortSignal) {
  const now = new Date().toISOString();
  const values = new Map<string, number>();
  for (let i = 0; i < messages.length; i += 1000) {
    const batch = messages.slice(i, i + 1000);
    const data = await postJson('/api/countdown', {now, messages: batch}, signal);
    for (const {message_id} of batch) {
      const value = data?.minutes_left?.[message_id];
      if (!Number.isSafeInteger(value)) throw new Error('Invalid countdown');
      values.set(message_id, value);
    }
  }
  return values;
}

export class DraftRequestError extends Error {}

const blockedWarnings: Record<string, string> = {
  'Draft provider is unavailable.': 'سرویس تولید پیش‌نویس پاسخ هنوز فعال نشده است.',
  'A subject or message body is required.': 'برای تهیه پیش‌نویس، عنوان یا متن پیام لازم است.',
  'A verified draft could not be generated.': 'پیش‌نویس قابل تأیید تولید نشد. اگر مشکل ادامه دارد، تنظیمات سرویس را بررسی کنید.',
};

export async function requestDraft(m: Message, signal: AbortSignal): Promise<Draft> {
  const {message_id, customer_id, subject, body} = m;
  let data;
  try {
    data = await postJson('/api/draft', {message_id, customer_id, subject, body}, signal);
  } catch {
    throw new DraftRequestError('دریافت پاسخ از سرویس پیش‌نویس ممکن نشد. لطفاً دوباره تلاش کنید.');
  }
  if (data?.message_id === message_id && data.language === m.draft_language &&
      ['en','fa'].includes(data.language) && data.blocked === true && data.draft === '' &&
      Array.isArray(data.warnings) && data.warnings.length === 1 &&
      typeof data.warnings[0] === 'string' && Object.prototype.hasOwnProperty.call(blockedWarnings, data.warnings[0])) {
    throw new DraftRequestError(blockedWarnings[data.warnings[0]]);
  }
  if (data?.blocked !== false || data.message_id !== message_id ||
      !['en','fa'].includes(data.language) || data.language !== m.draft_language ||
      typeof data.draft !== 'string' || !data.draft.trim() ||
      !Array.isArray(data.warnings) || data.warnings.length !== 0) {
    throw new DraftRequestError('پیش‌نویس قابل تأیید نیست و نمایش داده نشد.');
  }
  return data;
}
