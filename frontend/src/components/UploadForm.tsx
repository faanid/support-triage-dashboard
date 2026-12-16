import { useState } from 'react';

interface Props {
  onSubmit: (file: File) => void;
  onSelect: () => void;
  loading: boolean;
}

export default function UploadForm({onSelect, onSubmit, loading}: Props) {
  const [file, setFile] = useState<File | null>(null);
  return <form className="card upload" onSubmit={e => {e.preventDefault(); if (file && !loading) onSubmit(file);}}>
    <div className="upload-intro"><strong>گزارش روزانه</strong><span>فایل خروجی پیام‌ها را وارد کنید.</span></div>
    <label className="file-picker">انتخاب فایل پیام‌ها (CSV)
      <input type="file" accept=".csv,text/csv" data-testid="upload-input" onChange={e => {
        onSelect();
        setFile(e.target.files?.[0] ?? null);
      }}/>
      <span dir="auto">{file?.name ?? 'فایلی انتخاب نشده'}</span>
    </label>
    <button data-testid="analyze-button" disabled={!file || loading}>{loading ? 'در حال بررسی…' : 'بررسی پیام‌ها'}</button>
  </form>;
}
