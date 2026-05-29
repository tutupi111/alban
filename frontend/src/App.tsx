import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { BASE_PATH } from './api/client';
import Layout from './components/Layout';
import LoginPage from './pages/LoginPage';
import HomePage from './pages/HomePage';
import ChildrenPage from './pages/ChildrenPage';
import ChildTimelinePage from './pages/ChildTimelinePage';
import UploadPage from './pages/UploadPage';
import AssetDetailPage from './pages/AssetDetailPage';
import EventsPage from './pages/EventsPage';
import EventDetailPage from './pages/EventDetailPage';
import AlbumsPage from './pages/AlbumsPage';
import AlbumDetailPage from './pages/AlbumDetailPage';
import SharePage from './pages/SharePage';
import MembersPage from './pages/MembersPage';
import TagFilterPage from './pages/TagFilterPage';

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const { user, loading } = useAuth();
  if (loading) return <div className="min-h-screen flex items-center justify-center">加载中...</div>;
  if (!user) return <Navigate to="/login" replace />;
  return <Layout>{children}</Layout>;
}

function AppRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/s/:token" element={<SharePage />} />
      <Route path="/" element={<PrivateRoute><HomePage /></PrivateRoute>} />
      <Route path="/children" element={<PrivateRoute><ChildrenPage /></PrivateRoute>} />
      <Route path="/children/:id" element={<PrivateRoute><ChildTimelinePage /></PrivateRoute>} />
      <Route path="/upload" element={<PrivateRoute><UploadPage /></PrivateRoute>} />
      <Route path="/assets/:id" element={<PrivateRoute><AssetDetailPage /></PrivateRoute>} />
      <Route path="/events" element={<PrivateRoute><EventsPage /></PrivateRoute>} />
      <Route path="/events/:id" element={<PrivateRoute><EventDetailPage /></PrivateRoute>} />
      <Route path="/albums" element={<PrivateRoute><AlbumsPage /></PrivateRoute>} />
      <Route path="/albums/:id" element={<PrivateRoute><AlbumDetailPage /></PrivateRoute>} />
      <Route path="/tags/:tag" element={<PrivateRoute><TagFilterPage /></PrivateRoute>} />
      <Route path="/settings/members" element={<PrivateRoute><MembersPage /></PrivateRoute>} />
    </Routes>
  );
}

export default function App() {
  return (
    <BrowserRouter basename={BASE_PATH || undefined}>
      <AuthProvider>
        <AppRoutes />
      </AuthProvider>
    </BrowserRouter>
  );
}
