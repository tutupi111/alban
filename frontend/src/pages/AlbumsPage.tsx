import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, AlbumItem } from '../api/client';

export default function AlbumsPage() {
  const [albums, setAlbums] = useState<AlbumItem[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState('');

  const load = () => api.getAlbums().then(setAlbums);
  useEffect(() => { load(); }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.createAlbum({ title });
    setTitle('');
    setShowForm(false);
    load();
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold">相册</h2>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm"
        >
          {showForm ? '取消' : '+ 新建'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="mb-4 p-4 bg-white rounded-xl border space-y-3">
          <input
            value={title}
            onChange={e => setTitle(e.target.value)}
            placeholder="相册名称"
            className="w-full px-3 py-2.5 rounded-lg border text-base"
            required
          />
          <button type="submit" className="w-full py-2.5 bg-primary-600 text-white rounded-lg">创建</button>
        </form>
      )}

      <div className="space-y-3">
        {albums.map(album => (
          <Link
            key={album.id}
            to={`/albums/${album.id}`}
            className="block p-4 bg-white rounded-xl border border-stone-100 shadow-sm"
          >
            <p className="font-medium text-lg">{album.title}</p>
            <p className="text-sm text-primary-600 mt-1">{album.asset_count || 0} 张照片</p>
          </Link>
        ))}
        {albums.length === 0 && <p className="text-center text-stone-400 py-8">暂无相册</p>}
      </div>
    </div>
  );
}
