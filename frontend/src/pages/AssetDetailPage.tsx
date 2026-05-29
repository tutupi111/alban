import { useEffect, useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api, MediaAsset, Tag, fileUrl, downloadAuthenticatedFile } from '../api/client';
import AuthImage from '../components/AuthImage';
import AuthVideo from '../components/AuthVideo';

export default function AssetDetailPage() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [asset, setAsset] = useState<(MediaAsset & { tags: Tag[] }) | null>(null);
  const [note, setNote] = useState('');
  const [saving, setSaving] = useState(false);
  const [downloading, setDownloading] = useState(false);

  useEffect(() => {
    if (id) {
      api.getAsset(id).then(a => {
        setAsset(a);
        setNote(a.note || '');
      });
    }
  }, [id]);

  const saveNote = async () => {
    if (!id) return;
    setSaving(true);
    await api.updateAsset(id, { note });
    setSaving(false);
  };

  const toggleFavorite = async () => {
    if (!id || !asset) return;
    await api.updateAsset(id, { is_favorite: !asset.is_favorite });
    setAsset({ ...asset, is_favorite: !asset.is_favorite });
  };

  const handleDelete = async () => {
    if (!id || !confirm('确定移入回收站？')) return;
    await api.deleteAsset(id);
    navigate(-1);
  };

  const handleDownload = async () => {
    if (!asset) return;
    setDownloading(true);
    try {
      await downloadAuthenticatedFile(fileUrl(asset.id), asset.original_filename);
    } catch {
      alert('下载失败，请稍后重试');
    } finally {
      setDownloading(false);
    }
  };

  if (!asset) return <div className="py-16 text-center text-stone-400">加载中...</div>;

  const mediaSrc = fileUrl(asset.id);

  return (
    <div>
      <button onClick={() => navigate(-1)} className="text-primary-600 mb-3 text-base">← 返回</button>

      <div className="rounded-xl overflow-hidden bg-black mb-4">
        {asset.media_type === 'video' ? (
          <AuthVideo src={mediaSrc} className="w-full max-h-[70vh]" />
        ) : (
          <AuthImage src={mediaSrc} alt={asset.original_filename} className="w-full max-h-[70vh] object-contain" />
        )}
      </div>

      <div className="space-y-4">
        <div className="flex gap-2 flex-wrap">
          <button
            onClick={toggleFavorite}
            className={`px-4 py-2.5 rounded-lg border text-sm ${
              asset.is_favorite ? 'bg-yellow-50 border-yellow-300' : 'border-stone-200'
            }`}
          >
            {asset.is_favorite ? '⭐ 已收藏' : '☆ 收藏'}
          </button>
          <button
            onClick={handleDownload}
            disabled={downloading}
            className="px-4 py-2.5 rounded-lg border border-stone-200 text-sm disabled:opacity-50"
          >
            {downloading ? '下载中...' : '下载'}
          </button>
          <button onClick={handleDelete} className="px-4 py-2.5 rounded-lg border border-red-200 text-red-500 text-sm">
            删除
          </button>
        </div>

        <div>
          <label className="block text-sm font-medium text-stone-600 mb-1">备注</label>
          <textarea
            value={note}
            onChange={e => setNote(e.target.value)}
            rows={2}
            className="w-full px-3 py-2 rounded-lg border border-stone-200 text-base"
          />
          <button
            onClick={saveNote}
            disabled={saving}
            className="mt-2 px-4 py-2 bg-primary-600 text-white rounded-lg text-sm"
          >
            {saving ? '保存中...' : '保存备注'}
          </button>
        </div>

        {asset.tags?.length > 0 && (
          <div className="flex flex-wrap gap-2">
            {asset.tags.map(t => (
              <span key={t.id} className="px-3 py-1 bg-stone-100 rounded-full text-sm">{t.name}</span>
            ))}
          </div>
        )}

        <div className="bg-white rounded-xl p-4 border border-stone-100 text-sm space-y-1.5 text-stone-500">
          <p>文件名：{asset.original_filename}</p>
          <p>拍摄时间：{asset.captured_at ? new Date(asset.captured_at).toLocaleString('zh-CN') : '未知'}
            {asset.captured_at_source === 'upload_time' && ' (上传时间)'}
          </p>
          {asset.width && <p>尺寸：{asset.width} × {asset.height}</p>}
          {asset.file_size != null && <p>大小：{(asset.file_size / 1024 / 1024).toFixed(2)} MB</p>}
          {asset.device_make && <p>设备：{asset.device_make} {asset.device_model}</p>}
          {asset.gps_lat && <p>位置：{asset.gps_lat.toFixed(4)}, {asset.gps_lng?.toFixed(4)}</p>}
        </div>
      </div>
    </div>
  );
}
