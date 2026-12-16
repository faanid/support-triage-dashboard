/// <reference types="vite/client" />
import { act, cleanup, fireEvent, render, screen, within } from '@testing-library/react';
import { afterEach, beforeEach, expect, it, vi } from 'vitest';
import App from './App';
import html from '../index.html?raw';
import type { Message } from './types';

const now = '2026-10-26T07:29:30.000Z';
const message: Message = { message_id:'A', customer_id:'C', channel:'app', subject:'English subject',
  body:'<em>Sample text</em>', order_ref:'BZ-1', severity:'high', severity_hint:'high', category:'other',
  duplicate_of:null, answered_at:null, received_at:'2026-10-26T05:30:00Z', received_at_error:null,
  business_minutes_left:1, is_urgent:false, draft_language:'en' };
const rows: Message[] = [message, {...message,message_id:'B',business_minutes_left:-5},
  {...message,message_id:'T'}, {...message,message_id:'X',received_at:null,received_at_error:'invalid',business_minutes_left:null},
  {...message,message_id:'D',duplicate_of:'A'}, {...message,message_id:'M',severity:'medium'},
  {...message,message_id:'Y',answered_at:now}];
const report = {messages:rows, total_unique_messages:6, category_counts:{other:6,account:0,refund:0,delivery:0,payment:0,product_quality:0},
  urgent_message_ids:[]};
const success = {message_id:'A',draft:'We will review your request.',language:'en',blocked:false,warnings:[]};
const fetcher = vi.fn();
const response = (data:unknown) => Promise.resolve({ok:true,json:async()=>data});
const order = () => screen.getAllByTestId('attention-row').map(el=>el.dataset.messageId);
const first = () => within(screen.getAllByTestId('attention-row').find(el=>el.dataset.messageId==='A')!);
const select = () => fireEvent.change(screen.getByTestId('upload-input'),{target:{files:[new File(['csv'],'export.csv')]}});
async function upload() {
  select();
  await act(async()=> {fireEvent.click(screen.getByTestId('analyze-button'));});
}
async function clickDraft() {
  await act(async()=> {fireEvent.click(first().getByTestId('draft-button'));});
}
beforeEach(()=> {
  vi.useFakeTimers(); vi.setSystemTime(new Date(now)); vi.stubGlobal('fetch',fetcher);
  fetcher.mockReset().mockImplementation(()=>response(report));
});
afterEach(()=> { cleanup(); vi.useRealTimers(); vi.unstubAllGlobals(); vi.restoreAllMocks(); });

it('renders RTL, safe bidirectional text, every eligible row, stable ties and browser time',async()=>{
  const doc = new DOMParser().parseFromString(html,'text/html');
  expect([doc.documentElement.lang,doc.documentElement.dir]).toEqual(['fa','rtl']);
  render(<App/>); await upload();
  expect(fetcher).toHaveBeenCalledTimes(1);
  expect(new URL(fetcher.mock.calls[0][0],'http://test').searchParams.get('now')).toBe(now);
  expect(fetcher.mock.calls[0][1].body).toBeInstanceOf(FormData);
  expect(order()).toEqual(['B','A','T','X']);
  expect(screen.getByTestId('urgent')).toHaveTextContent('1');
  expect(first().getByText(message.body)).toHaveAttribute('dir','auto');
  expect(document.querySelector('em')).toBeNull();
  const invalid=screen.getAllByTestId('attention-row')[3];
  expect(invalid).not.toHaveAttribute('data-business-minutes-left');
  expect(invalid).toHaveTextContent('زمان دریافت نامعتبر؛ مهلت نامشخص');
  expect(screen.getAllByTestId('attention-row')[0]).toHaveAttribute('data-business-minutes-left','-5');
  expect(screen.getAllByRole('row')).toHaveLength(rows.length+1);
});

it('refreshes only timestamps, reorders at threshold, keeps edits and copies only edited text',async()=>{
  const copy=vi.fn().mockResolvedValue(undefined);
  Object.defineProperty(navigator,'clipboard',{value:{writeText:copy}, configurable:true});
  render(<App/>); await upload();
  fetcher.mockImplementationOnce(()=>response(success)); await clickDraft();
  const editor=first().getByTestId('draft-text');
  expect(editor).toHaveAttribute('dir','auto'); expect(editor).toHaveAttribute('lang','en');
  fireEvent.change(editor,{target:{value:'   '}}); expect(first().getByTestId('draft-approve')).toBeDisabled();
  const edited=' Edited by the support agent. ';
  fireEvent.change(editor,{target:{value:edited}});
  fetcher.mockImplementationOnce(()=>response({minutes_left:{A:0,B:2,T:3}}));
  await act(async()=>{await vi.advanceTimersByTimeAsync(30000);});
  expect(order()).toEqual(['A','B','T','X']);
  expect(first().getByTestId('draft-text')).toHaveValue(edited);
  expect(screen.getByTestId('urgent')).toHaveTextContent('1');
  const [url,init]=fetcher.mock.calls[2]; expect(url).toBe('/api/countdown');
  expect(JSON.parse(init.body)).toEqual({now:'2026-10-26T07:30:00.000Z',
    messages:['A','B','T'].map(message_id=>({message_id,received_at:message.received_at}))});
  expect(screen.getAllByTestId('attention-row')[0]).toHaveAttribute('data-business-minutes-left','0');
  await act(async()=>{fireEvent.click(first().getByTestId('draft-approve'));});
  expect(copy).toHaveBeenCalledWith(edited); expect(first().getByRole('status')).toHaveTextContent('کپی شد');
  expect(fetcher.mock.calls.map(c=>c[0].split('?')[0])).toEqual(['/api/analyze','/api/draft','/api/countdown']);
  fetcher.mockRejectedValueOnce(new Error('private'));
  await act(async()=>{await vi.advanceTimersByTimeAsync(30000);});
  expect(screen.getByText(/آخرین مقادیر/)).toBeInTheDocument();
  fetcher.mockImplementationOnce(()=>response({minutes_left:{A:-1,B:0,T:2}}));
  await act(async()=>{await vi.advanceTimersByTimeAsync(30000);});
  expect(screen.getByTestId('urgent')).toHaveTextContent('2');
  expect(screen.queryByText(/آخرین مقادیر/)).toBeNull();
});

it.each(['blocked','http','network','wrong id','wrong language','malformed'])('clears previous draft on %s',async(kind)=>{
  render(<App/>); await upload(); fetcher.mockImplementationOnce(()=>response(success)); await clickDraft();
  fetcher.mockImplementationOnce(()=>{
    if(kind==='network') return Promise.reject(new Error('private'));
    if(kind==='http') return Promise.resolve({ok:false});
    if(kind==='malformed') return response({});
    return response({...success, blocked:kind==='blocked',message_id:kind==='wrong id'?'X':'A',language:kind==='wrong language'?'fa':'en'});
  });
  await clickDraft();
  expect(first().getByTestId('draft-warning')).toBeInTheDocument();
  expect(first().queryByTestId('draft-approve')).toBeNull(); expect(first().queryByTestId('draft-text')).toBeNull();
});

it.each([true,false])('handles clipboard failure, missing=%s',async(missing)=>{
  Object.defineProperty(navigator,'clipboard',{value:missing?undefined:{writeText:vi.fn().mockRejectedValue(new Error())},configurable:true});
  render(<App/>); await upload(); fetcher.mockImplementationOnce(()=>response(success)); await clickDraft();
  await act(async()=>{fireEvent.click(first().getByTestId('draft-approve'));});
  expect(first().getByRole('status')).toHaveTextContent('دستی کپی کنید');
  expect(first().getByTestId('draft-text')).toHaveValue(success.draft);
});

it('ignores a pending draft and refresh across replacement, preventing duplicate requests',async()=>{
  render(<App/>); await upload();
  let resolveDraft!: (data:unknown)=>void;
  let resolveTime!: (data:unknown)=>void;
  fetcher.mockImplementationOnce(()=>new Promise(r=>{resolveDraft=r;}));
  await clickDraft(); fireEvent.click(first().getByTestId('draft-button'));
  fetcher.mockImplementationOnce(()=>new Promise(r=>{resolveTime=r;}));
  await act(async()=>{await vi.advanceTimersByTimeAsync(30000); window.dispatchEvent(new Event('focus'));});
  expect(fetcher).toHaveBeenCalledTimes(3);
  await upload();
  expect(fetcher.mock.calls[1][1].signal.aborted).toBe(true);
  expect(fetcher.mock.calls[2][1].signal.aborted).toBe(true);
  await act(async()=>{resolveDraft(await response(success));resolveTime(await response({minutes_left:{A:0,B:0,T:0}}));});
  expect(screen.queryByTestId('draft-text')).toBeNull(); expect(order()).toEqual(['B','A','T','X']);
  cleanup(); await vi.advanceTimersByTimeAsync(60000); expect(fetcher).toHaveBeenCalledTimes(4);
});

it('shows loading and sanitized errors and ignores an old analysis after selection',async()=>{
  render(<App/>); let resolve!: (value:unknown)=>void;
  fetcher.mockImplementationOnce(()=>new Promise(r=>{resolve=r;})); await upload();
  expect(screen.getByTestId('analyze-button')).toBeDisabled();
  select(); await act(async()=>{resolve(await response(report));});
  expect(screen.queryByTestId('total')).toBeNull();
  fetcher.mockRejectedValueOnce(new Error('secret failure')); await upload();
  expect(screen.getByRole('alert')).not.toHaveTextContent('secret');
  fetcher.mockImplementationOnce(()=>response({...report,messages:[],total_unique_messages:0,
    category_counts:Object.fromEntries(Object.keys(report.category_counts).map(k=>[k,0]))}));
  await upload(); expect(screen.getAllByText('0.0%')).toHaveLength(6);
  await vi.advanceTimersByTimeAsync(60000); expect(fetcher).toHaveBeenCalledTimes(3);
});

it.each([
  ['Draft provider is unavailable.', 'سرویس تولید پیش‌نویس پاسخ هنوز فعال نشده است.'],
  ['A subject or message body is required.', 'برای تهیه پیش‌نویس، عنوان یا متن پیام لازم است.'],
  ['A verified draft could not be generated.', 'پیش‌نویس قابل تأیید تولید نشد.'],
  ['private provider error', 'پیش‌نویس قابل تأیید نیست و نمایش داده نشد.'],
])('shows a localized, sanitized blocked-draft warning: %s', async (warning, expected) => {
  render(<App/>); await upload();
  fetcher.mockImplementationOnce(()=>response({...success, blocked:true, draft:'', warnings:[warning]}));
  await clickDraft();
  expect(first().getByTestId('draft-warning')).toHaveTextContent(expected);
  expect(first().queryByTestId('draft-approve')).toBeNull();
  expect(first().queryByTestId('draft-text')).toBeNull();
});
