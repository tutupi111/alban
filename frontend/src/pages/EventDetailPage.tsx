import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api, EventItem, MediaAsset, appPath } from '../api/client';
import MediaGrid from '../components/MediaGrid';

export default function EventDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [event, setEvent] = useState<(EventItem & { assets: MediaAsset[] }) | null>(null);
  const [shareUrl, setShareUrl] = useState('');
  const [exporting, setExporting] = useState(false);

  useEffect(() => {
    if (id) api.getEvent(id).then(setEvent);
  }, [id]);

  const createShare = async () => {
    if (!id) return;
    const res = await api.createShareLink({ scope_type: 'event', scope_id: id, expires_in_days: 7 });
    setShareUrl(`${window.location.origin}${appPath(`/s/${res.token}`)}`);
  };

  const exportZip = async () => {
    if (!id) return;
    setExporting(true);
    try {
      const job = await api.createExport({ scope_type: 'event', scope_id: id });
      await api.downloadExport(job.id);
    } catch {
      alert('导出失败，请稍后重试');
    } finally {
      setExporting(false);
    }
  };

  if (!event) return <div className="py-16 text-center text-stone-400">加载中...</div>;

  return (
    <div>
      <h2 className="text-xl font-semibold">{event.title}</h2>
      {event.description && <p className="text-stone-500 mt-1">{event.description}</p>}
      {event.location_name && <p className="text-sm text-stone-400 mt-1">📍 {event.location_name}</p>}

      <div className="flex gap-2 mt-4 flex-wrap">
        <button onClick={createShare} className="px-4 py-2 border border-primary-200 text-primary-600 rounded-lg text-sm">
          生成分享链接
        </button>
        <button
          onClick={exportZip}
          disabled={exporting}
          className="px-4 py-2 border border-stone-200 rounded-lg text-sm"
        >
          {exporting ? '导出中...' : '导出 ZIP'}
        </button>
      </div>

      {shareUrl && (
        <div className="mt-3 p-3 bg-green-50 rounded-lg text-sm break-all">
          分享链接（7天有效）：<br />
          <a href={shareUrl} className="text-primary-600">{shareUrl}</a>
        </div>
      )}

      <div className="mt-6">
        <MediaGrid assets={event.assets || []} />
      </div>
    </div>
  );
}
