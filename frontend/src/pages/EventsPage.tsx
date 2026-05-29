import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, EventItem } from '../api/client';

export default function EventsPage() {
  const [events, setEvents] = useState<EventItem[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');

  const load = () => api.getEvents().then(setEvents);
  useEffect(() => { load(); }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.createEvent({ title, description: description || undefined });
    setTitle('');
    setDescription('');
    setShowForm(false);
    load();
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold">事件</h2>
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
            placeholder="事件标题，如：陈希生日"
            className="w-full px-3 py-2.5 rounded-lg border text-base"
            required
          />
          <textarea
            value={description}
            onChange={e => setDescription(e.target.value)}
            placeholder="描述（可选）"
            rows={2}
            className="w-full px-3 py-2 rounded-lg border text-base"
          />
          <button type="submit" className="w-full py-2.5 bg-primary-600 text-white rounded-lg">创建</button>
        </form>
      )}

      <div className="space-y-3">
        {events.map(ev => (
          <Link
            key={ev.id}
            to={`/events/${ev.id}`}
            className="block p-4 bg-white rounded-xl border border-stone-100 shadow-sm"
          >
            <p className="font-medium text-lg">{ev.title}</p>
            {ev.starts_at && (
              <p className="text-sm text-stone-400 mt-1">
                {new Date(ev.starts_at).toLocaleDateString('zh-CN')}
              </p>
            )}
            <p className="text-sm text-primary-600 mt-1">{ev.asset_count || 0} 张照片</p>
          </Link>
        ))}
        {events.length === 0 && <p className="text-center text-stone-400 py-8">暂无事件</p>}
      </div>
    </div>
  );
}
