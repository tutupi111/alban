import { Link, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

const navItems = [
  { path: '/', label: '首页', icon: '🏠' },
  { path: '/children', label: '孩子', icon: '👶' },
  { path: '/upload', label: '上传', icon: '📷' },
  { path: '/events', label: '事件', icon: '📅' },
  { path: '/albums', label: '相册', icon: '📁' },
];

export default function Layout({ children }: { children: React.ReactNode }) {
  const { user, logout, isAdmin } = useAuth();
  const location = useLocation();

  return (
    <div className="min-h-screen pb-safe-nav">
      <header className="sticky top-0 z-40 bg-white/90 backdrop-blur border-b border-stone-200 pt-safe-top">
        <div className="max-w-3xl mx-auto px-4 py-3 flex items-center justify-between">
          <h1 className="text-lg font-semibold text-primary-700">家庭相册</h1>
          <div className="flex items-center gap-3 text-sm">
            <span className="text-stone-500 hidden sm:inline">{user?.display_name}</span>
            {isAdmin && (
              <Link to="/settings/members" className="text-primary-600 py-1">成员</Link>
            )}
            <button onClick={logout} className="text-stone-400 hover:text-stone-600 py-1 px-1">退出</button>
          </div>
        </div>
      </header>

      <main className="max-w-3xl mx-auto px-4 py-4">{children}</main>

      <nav className="fixed bottom-0 inset-x-0 bg-white/95 backdrop-blur border-t border-stone-200 z-40 pb-safe-bottom">
        <div className="max-w-3xl mx-auto flex">
          {navItems.map(item => {
            const active = location.pathname === item.path ||
              (item.path !== '/' && location.pathname.startsWith(item.path));
            return (
              <Link
                key={item.path}
                to={item.path}
                className={`flex-1 flex flex-col items-center py-2 min-h-[3.25rem] justify-center text-xs ${
                  active ? 'text-primary-600 font-medium' : 'text-stone-400'
                }`}
              >
                <span className="text-xl mb-0.5">{item.icon}</span>
                {item.label}
              </Link>
            );
          })}
        </div>
      </nav>
    </div>
  );
}
