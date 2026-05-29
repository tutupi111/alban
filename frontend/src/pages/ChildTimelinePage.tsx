import { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { api, MediaAsset, ChildProfile } from '../api/client';
import ChildTabs from '../components/ChildTabs';
import TimelineView from '../components/TimelineView';

export default function ChildTimelinePage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [children, setChildren] = useState<ChildProfile[]>([]);
  const [child, setChild] = useState<ChildProfile | null>(null);
  const [assets, setAssets] = useState<MediaAsset[]>([]);
  const [year, setYear] = useState(new Date().getFullYear());
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.getChildren().then(list => {
      setChildren(list);
      setChild(list.find(c => c.id === id) || null);
    });
  }, [id]);

  useEffect(() => {
    if (!id) return;
    setLoading(true);
    api.getAssets({ child_id: id, year, page_size: 200 })
      .then(res => setAssets(res.items))
      .finally(() => setLoading(false));
  }, [id, year]);

  const years = Array.from({ length: 5 }, (_, i) => new Date().getFullYear() - i);

  const handleTabSelect = (childId: string | null) => {
    if (childId) navigate(`/children/${childId}`);
    else navigate('/');
  };

  return (
    <div>
      <h2 className="text-xl font-semibold mb-1">{child?.name || '...'}</h2>
      <p className="text-stone-400 text-sm mb-3">成长时间线</p>

      {children.length > 0 && (
        <div className="mb-4">
          <ChildTabs
            children={children}
            selectedId={id || null}
            onSelect={handleTabSelect}
          />
        </div>
      )}

      <div className="mb-4">
        <select
          value={year}
          onChange={e => setYear(Number(e.target.value))}
          className="w-full sm:w-auto px-4 py-2.5 rounded-xl border border-stone-200 bg-white text-base"
        >
          {years.map(y => <option key={y} value={y}>{y}年</option>)}
        </select>
      </div>

      {loading ? (
        <div className="py-16 text-center text-stone-400">加载中...</div>
      ) : (
        <TimelineView assets={assets} emptyText={`${year}年暂无照片`} />
      )}
    </div>
  );
}
