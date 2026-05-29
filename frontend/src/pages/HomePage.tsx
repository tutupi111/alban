import { useEffect, useState } from 'react';
import { api, ChildProfile, MediaAsset } from '../api/client';
import ChildTabs from '../components/ChildTabs';
import TimelineView from '../components/TimelineView';

export default function HomePage() {
  const [children, setChildren] = useState<ChildProfile[]>([]);
  const [selectedChildId, setSelectedChildId] = useState<string | null>(null);
  const [assets, setAssets] = useState<MediaAsset[]>([]);
  const [loading, setLoading] = useState(true);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  useEffect(() => {
    api.getChildren().then(setChildren);
  }, []);

  const handleChildSelect = (id: string | null) => {
    setSelectedChildId(id);
    setPage(1);
    setAssets([]);
  };

  useEffect(() => {
    setLoading(true);
    const params: Record<string, string | number> = { page, page_size: 50 };
    if (selectedChildId) params.child_id = selectedChildId;

    api.getAssets(params)
      .then(res => {
        setAssets(prev => (page === 1 ? res.items : [...prev, ...res.items]));
        setTotalPages(res.total_pages);
      })
      .finally(() => setLoading(false));
  }, [page, selectedChildId]);

  const selectedName = selectedChildId
    ? children.find(c => c.id === selectedChildId)?.name
    : null;

  return (
    <div>
      <h2 className="text-xl font-semibold mb-3">
        {selectedName ? `${selectedName}的时间线` : '最近照片'}
      </h2>

      {children.length > 0 && (
        <div className="mb-4">
          <ChildTabs
            children={children}
            selectedId={selectedChildId}
            onSelect={handleChildSelect}
          />
        </div>
      )}

      <TimelineView assets={assets} />

      {page < totalPages && (
        <button
          onClick={() => setPage(p => p + 1)}
          disabled={loading}
          className="w-full mt-6 py-3.5 text-primary-600 border border-primary-200 rounded-xl text-base font-medium active:bg-primary-50"
        >
          {loading ? '加载中...' : '加载更多'}
        </button>
      )}
    </div>
  );
}
