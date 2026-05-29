import { Link } from 'react-router-dom';
import { MediaAsset, thumbnailUrl } from '../api/client';
import AuthImage from './AuthImage';

interface Props {
  assets: MediaAsset[];
  thumbnailFn?: (id: string) => string;
}

export default function MediaGrid({ assets, thumbnailFn }: Props) {
  const thumb = thumbnailFn || ((id: string) => thumbnailUrl(id));

  if (assets.length === 0) {
    return (
      <div className="text-center py-16 text-stone-400">
        <p className="text-4xl mb-3">📷</p>
        <p>暂无照片</p>
      </div>
    );
  }

  return (
    <div className="grid grid-cols-3 sm:grid-cols-4 gap-1.5">
      {assets.map(asset => (
        <Link
          key={asset.id}
          to={`/assets/${asset.id}`}
          className="aspect-square relative overflow-hidden rounded-lg bg-stone-200"
        >
          {thumbnailFn ? (
            <img src={thumb(asset.id)} alt={asset.original_filename} className="w-full h-full object-cover" loading="lazy" />
          ) : (
            <AuthImage src={thumb(asset.id)} alt={asset.original_filename} className="w-full h-full object-cover" />
          )}
          {asset.media_type === 'video' && (
            <span className="absolute bottom-1 right-1 bg-black/60 text-white text-xs px-1.5 py-0.5 rounded">▶</span>
          )}
          {asset.is_favorite && (
            <span className="absolute top-1 right-1 text-sm">⭐</span>
          )}
        </Link>
      ))}
    </div>
  );
}
