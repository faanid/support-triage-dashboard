import { CATEGORIES, type Category } from '../types';
import { formatPercent, formatCategory } from '../format';

interface Props {
  counts: Record<Category, number>;
  total: number;
}

export default function CategoryBreakdown({ counts, total }: Props) {
  return (
    <section className="card categories-card">
      <div className="panel-heading"><div><h2>موضوع پیام‌ها</h2><p className="muted">توزیع پیام‌های یکتا</p></div></div>
      <ul className="breakdown">
        {CATEGORIES.map((cat) => {
          const pct = formatPercent(counts[cat] || 0, total);
          return (
            <li key={cat}>
              <span className="cat-name">{formatCategory(cat)}</span>
              <span className="bar">
                <span className="bar-fill" style={{ width: pct }} />
              </span>
              <span className="cat-count">{counts[cat].toLocaleString()}</span>
              <span className="cat-pct">{pct}</span>
            </li>
          );
        })}
      </ul>
    </section>
  );
}
