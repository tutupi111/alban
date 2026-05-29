import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api, ChildProfile } from '../api/client';

export default function ChildrenPage() {
  const [children, setChildren] = useState<ChildProfile[]>([]);

  useEffect(() => {
    api.getChildren().then(setChildren);
  }, []);

  return (
    <div>
      <h2 className="text-xl font-semibold mb-4">孩子档案</h2>
      <div className="space-y-3">
        {children.map(child => (
          <Link
            key={child.id}
            to={`/children/${child.id}`}
            className="flex items-center gap-4 p-4 bg-white rounded-xl border border-stone-100 shadow-sm hover:shadow-md transition"
          >
            <div className="w-14 h-14 rounded-full bg-primary-100 flex items-center justify-center text-2xl">
              {child.name.includes('全家') ? '👨‍👩‍👧‍👦' : '👶'}
            </div>
            <div>
              <p className="font-medium text-lg">{child.name}</p>
              {child.birthday && <p className="text-sm text-stone-400">生日：{child.birthday}</p>}
            </div>
            <span className="ml-auto text-stone-300">›</span>
          </Link>
        ))}
      </div>
    </div>
  );
}
