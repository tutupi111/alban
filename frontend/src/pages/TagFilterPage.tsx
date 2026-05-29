import { useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { api, MediaAsset } from '../api/client';
import MediaGrid from '../components/MediaGrid';

export default function TagFilterPage() {
  const { tag } = useParams<{ tag: string }>();
  const [assets, setAssets] = useState<MediaAsset[]>([]);

  useEffect(() => {
    if (tag) {
      api.getAssets({ tag: decodeURIComponent(tag) }).then(res => setAssets(res.items));
    }
  }, [tag]);

  return (
    <div>
      <h2 className="text-xl font-semibold mb-4">标签：{decodeURIComponent(tag || '')}</h2>
      <MediaGrid assets={assets} />
    </div>
  );
}
