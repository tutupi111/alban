import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api, AlbumItem, MediaAsset, appPath } from '../api/client';
import MediaGrid from '../components/MediaGrid';

export default function AlbumDetailPage() {
  const { id } = useParams<{ id: string }>();
  const [album, setAlbum] = useState<(AlbumItem & { assets: MediaAsset[] }) | null>(null);
  const [shareUrl, setShareUrl] = useState('');

  useEffect(() => {
    if (id) api.getAlbum(id).then(setAlbum);
  }, [id]);

  const createShare = async () => {
    if (!id) return;
    const res = await api.createShareLink({ scope_type: 'album', scope_id: id, expires_in_days: 30 });
    setShareUrl(`${window.location.origin}${appPath(`/s/${res.token}`)}`);
  };

  if (!album) return <div className="py-16 text-center text-stone-400">加载中...</div>;

  return (
    <div>
      <h2 className="text-xl font-semibold">{album.title}</h2>
      {album.description && <p className="text-stone-500 mt-1">{album.description}</p>}

      <button
        onClick={createShare}
        className="mt-4 px-4 py-2 border border-primary-200 text-primary-600 rounded-lg text-sm"
      >
        生成分享链接
      </button>

      {shareUrl && (
        <div className="mt-3 p-3 bg-green-50 rounded-lg text-sm break-all">
          分享链接（30天有效）：<br />
          <a href={shareUrl} className="text-primary-600">{shareUrl}</a>
        </div>
      )}

      <div className="mt-6">
        <MediaGrid assets={album.assets || []} />
      </div>
    </div>
  );
}
