import { useEffect, useState, useRef } from 'react';
import { api, ChildProfile, Tag, EventItem, uploadFilesSequentially } from '../api/client';

export default function UploadPage() {
  const [children, setChildren] = useState<ChildProfile[]>([]);
  const [tags, setTags] = useState<Tag[]>([]);
  const [events, setEvents] = useState<EventItem[]>([]);
  const [childId, setChildId] = useState('');
  const [note, setNote] = useState('');
  const [selectedTagNames, setSelectedTagNames] = useState<string[]>([]);
  const [progress, setProgress] = useState({ done: 0, total: 0, filename: '' });
  const [uploading, setUploading] = useState(false);
  const [results, setResults] = useState<Array<{ filename: string; status: string; message?: string }>>([]);
  const fileRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    api.getChildren().then(setChildren);
    api.getTags().then(setTags);
    api.getEvents().then(setEvents);
  }, []);

  const toggleTag = (name: string) => {
    setSelectedTagNames(prev =>
      prev.includes(name) ? prev.filter(t => t !== name) : [...prev, name],
    );
  };

  const handleUpload = async () => {
    const files = fileRef.current?.files;
    if (!files?.length) return;
    setUploading(true);
    setProgress({ done: 0, total: files.length, filename: '' });
    setResults([]);
    try {
      const res = await uploadFilesSequentially(files, {
        child_id: childId || undefined,
        note: note || undefined,
        tag_names: selectedTagNames.length ? selectedTagNames : undefined,
        onProgress: (done, total, filename) => setProgress({ done, total, filename }),
      });
      setResults(res);
      if (fileRef.current) fileRef.current.value = '';
    } catch {
      setResults([{ filename: '', status: 'error', message: '上传失败' }]);
    } finally {
      setUploading(false);
    }
  };

  const progressPercent = progress.total
    ? Math.round((progress.done / progress.total) * 100)
    : 0;

  return (
    <div>
      <h2 className="text-xl font-semibold mb-4">上传照片/视频</h2>

      <div className="space-y-4">
        <div>
          <label className="block text-sm font-medium text-stone-600 mb-1">选择文件</label>
          <input
            ref={fileRef}
            type="file"
            multiple
            accept="image/jpeg,image/png,image/webp,video/mp4,video/quicktime,.jpg,.jpeg,.png,.webp,.mp4,.mov"
            className="w-full text-base"
          />
          <p className="text-xs text-stone-400 mt-1">多文件将逐个上传，便于显示进度和处理重复文件</p>
        </div>

        <div>
          <label className="block text-sm font-medium text-stone-600 mb-1">关联孩子</label>
          <select
            value={childId}
            onChange={e => setChildId(e.target.value)}
            className="w-full px-3 py-2.5 rounded-lg border border-stone-200 bg-white text-base"
          >
            <option value="">不指定</option>
            {children.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
        </div>

        <div>
          <label className="block text-sm font-medium text-stone-600 mb-1">标签</label>
          <div className="flex flex-wrap gap-2">
            {tags.map(t => (
              <button
                key={t.id}
                type="button"
                onClick={() => toggleTag(t.name)}
                className={`px-3 py-1.5 rounded-full text-sm border ${
                  selectedTagNames.includes(t.name)
                    ? 'bg-primary-100 border-primary-400 text-primary-700'
                    : 'bg-white border-stone-200 text-stone-600'
                }`}
              >
                {t.name}
              </button>
            ))}
          </div>
        </div>

        <div>
          <label className="block text-sm font-medium text-stone-600 mb-1">备注</label>
          <textarea
            value={note}
            onChange={e => setNote(e.target.value)}
            rows={2}
            className="w-full px-3 py-2.5 rounded-lg border border-stone-200 text-base"
            placeholder="写一句成长记录..."
          />
        </div>

        {uploading && (
          <div>
            <div className="w-full bg-stone-200 rounded-full h-3">
              <div
                className="bg-primary-500 h-3 rounded-full transition-all"
                style={{ width: `${progressPercent}%` }}
              />
            </div>
            <p className="text-xs text-stone-400 mt-1">
              {progress.done}/{progress.total} {progress.filename && `· ${progress.filename}`}
            </p>
          </div>
        )}

        <button
          onClick={handleUpload}
          disabled={uploading}
          className="w-full py-3.5 bg-primary-600 text-white rounded-xl font-medium text-base hover:bg-primary-700 disabled:opacity-50"
        >
          {uploading ? `上传中 ${progressPercent}%` : '开始上传'}
        </button>

        {results.length > 0 && (
          <div className="space-y-2">
            {results.map((r, i) => (
              <div key={i} className={`p-3 rounded-lg text-sm ${
                r.status === 'success' ? 'bg-green-50 text-green-700' :
                r.status === 'duplicate' ? 'bg-yellow-50 text-yellow-700' :
                'bg-red-50 text-red-700'
              }`}>
                {r.filename}: {r.status === 'success' ? '上传成功' : r.status === 'duplicate' ? '重复文件' : r.message || '失败'}
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
