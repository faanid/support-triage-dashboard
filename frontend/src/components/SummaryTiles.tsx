interface Props {
  total: number;
  urgent: number;
}

export default function SummaryTiles({ total, urgent }: Props) {
  return (
    <section className="tiles">
      <div className="card tile">
        <div className="tile-label">پیام‌های یکتا</div>
        <div className="tile-value" data-testid="total">{total.toLocaleString()}</div>
        <p className="tile-description">پس از حذف پیام‌های تکراری</p>
      </div>
      <div className="card tile urgent" data-testid="urgent-count">
        <div className="tile-label">مهلت گذشته</div>
        <div className="tile-value" data-testid="urgent">{urgent.toLocaleString()}</div>
        <p className="tile-description">پیام‌های فوریِ بدون پاسخ</p>
      </div>
    </section>
  );
}
