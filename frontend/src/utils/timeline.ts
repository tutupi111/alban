import { MediaAsset } from '../api/client';

export interface MonthGroup {
  key: string;
  label: string;
  assets: MediaAsset[];
}

export function groupAssetsByMonth(assets: MediaAsset[]): MonthGroup[] {
  const map = new Map<string, MediaAsset[]>();

  for (const asset of assets) {
    const date = asset.captured_at ? new Date(asset.captured_at) : new Date(0);
    const y = date.getFullYear();
    const m = date.getMonth() + 1;
    const key = y > 1970 ? `${y}-${String(m).padStart(2, '0')}` : 'unknown';
    if (!map.has(key)) map.set(key, []);
    map.get(key)!.push(asset);
  }

  return Array.from(map.entries())
    .sort((a, b) => {
      if (a[0] === 'unknown') return 1;
      if (b[0] === 'unknown') return -1;
      return b[0].localeCompare(a[0]);
    })
    .map(([key, items]) => ({
      key,
      label: key === 'unknown' ? '未标注日期' : formatMonthLabel(key),
      assets: items,
    }));
}

function formatMonthLabel(key: string): string {
  const [y, m] = key.split('-');
  return `${y}年${Number(m)}月`;
}

export function childTabIcon(name: string): string {
  if (name.includes('全家') || name.includes('家庭')) return '👨‍👩‍👧‍👦';
  return '👶';
}
