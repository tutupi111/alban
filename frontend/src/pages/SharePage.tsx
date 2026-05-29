import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api, MediaAsset, publicThumbnailUrl } from '../api/client';
import TimelineView from '../components/TimelineView';

export default function SharePage() {
  const { token } = useParams<{ token: string }>();
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [assets, setAssets] = useState<MediaAsset[]>([]);
  const [error, setError] = useState('');

  useEffect(() => {
    if (!token) return;
    api.getPublicShare(token)
      .then(data => {
        setTitle(data.title || '家庭相册分享');
        setDescription(data.description || '');
        const list = data.assets || data.items || [];
        setAssets(list.map(a => ({ ...a, is_favorite: false })));
      })
      .catch(e => setError(e.message));
  }, [token]);

  if (error) {
    return (
      <div className="min-h-screen flex items-center justify-center px-4 pt-safe-top pb-safe-bottom">
        <div className="text-center">
          <p className="text-4xl mb-3">🔒</p>
          <p className="text-stone-600">{error}</p>
        </div>
      </div>
    );
  }

  if (!assets.length && !title) {
    return (
      <div className="min-h-screen flex items-center justify-center pt-safe-top pb-safe-bottom">
        加载中...
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-stone-50 pb-safe-bottom">
      <header className="bg-white border-b border-stone-200 px-4 py-4 pt-safe-top">
        <h1 className="text-lg font-semibold text-center">{title}</h1>
        {description && <p className="text-sm text-stone-400 text-center mt-1">{description}</p>}
        <p className="text-xs text-stone-300 text-center mt-2">家庭相册 · 只读分享</p>
      </header>
      <main className="max-w-3xl mx-auto px-4 py-4">
        <TimelineView
          assets={assets}
          thumbnailFn={(id) => publicThumbnailUrl(token!, id)}
        />
      </main>
    </div>
  );
}
