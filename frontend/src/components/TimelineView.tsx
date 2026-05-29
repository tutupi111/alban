import { MediaAsset } from '../api/client';
import { groupAssetsByMonth } from '../utils/timeline';
import MediaGrid from './MediaGrid';

interface Props {
  assets: MediaAsset[];
  thumbnailFn?: (id: string) => string;
  emptyText?: string;
}

export default function TimelineView({ assets, thumbnailFn, emptyText = '暂无照片' }: Props) {
  const groups = groupAssetsByMonth(assets);

  if (assets.length === 0) {
    return (
      <div className="text-center py-16 text-stone-400">
        <p className="text-4xl mb-3">📷</p>
        <p>{emptyText}</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      {groups.map(group => (
        <section key={group.key}>
          <h3 className="text-base font-semibold text-stone-700 mb-2 sticky top-[calc(3.25rem+var(--safe-top))] z-10 bg-stone-50/95 backdrop-blur py-1 -mx-1 px-1">
            {group.label}
            <span className="ml-2 text-sm font-normal text-stone-400">{group.assets.length} 张</span>
          </h3>
          <MediaGrid assets={group.assets} thumbnailFn={thumbnailFn} />
        </section>
      ))}
    </div>
  );
}
