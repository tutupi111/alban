import { useEffect, useState } from 'react';
import { api, Member } from '../api/client';

export default function MembersPage() {
  const [members, setMembers] = useState<Member[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ username: '', password: '', display_name: '', role: 'member' });

  const load = () => api.getMembers().then(setMembers);
  useEffect(() => { load(); }, []);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    await api.createMember(form);
    setForm({ username: '', password: '', display_name: '', role: 'member' });
    setShowForm(false);
    load();
  };

  return (
    <div>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-semibold">家庭成员</h2>
        <button
          onClick={() => setShowForm(!showForm)}
          className="px-4 py-2 bg-primary-600 text-white rounded-lg text-sm"
        >
          {showForm ? '取消' : '+ 添加'}
        </button>
      </div>

      {showForm && (
        <form onSubmit={handleCreate} className="mb-4 p-4 bg-white rounded-xl border space-y-3">
          <input value={form.display_name} onChange={e => setForm({ ...form, display_name: e.target.value })}
            placeholder="显示名称" className="w-full px-3 py-2.5 rounded-lg border text-base" required />
          <input value={form.username} onChange={e => setForm({ ...form, username: e.target.value })}
            placeholder="用户名" className="w-full px-3 py-2.5 rounded-lg border text-base" required />
          <input value={form.password} onChange={e => setForm({ ...form, password: e.target.value })}
            placeholder="密码" type="password" className="w-full px-3 py-2.5 rounded-lg border text-base" required />
          <select value={form.role} onChange={e => setForm({ ...form, role: e.target.value })}
            className="w-full px-3 py-2.5 rounded-lg border text-base">
            <option value="member">家庭成员</option>
            <option value="family_admin">家庭管理员</option>
            <option value="admin">系统管理员</option>
          </select>
          <button type="submit" className="w-full py-2.5 bg-primary-600 text-white rounded-lg">创建账号</button>
        </form>
      )}

      <div className="space-y-3">
        {members.map(m => (
          <div key={m.id} className="p-4 bg-white rounded-xl border flex items-center justify-between">
            <div>
              <p className="font-medium">{m.display_name}</p>
              <p className="text-sm text-stone-400">@{m.username} · {m.role}</p>
            </div>
            <span className={`text-xs px-2 py-1 rounded-full ${
              m.is_active ? 'bg-green-50 text-green-600' : 'bg-red-50 text-red-500'
            }`}>
              {m.is_active ? '活跃' : '已禁用'}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
