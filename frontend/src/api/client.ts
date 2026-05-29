/**
 * Hermes family-album API client
 * @see doc/family-album-frontend-api-v0.1.md
 */

const TOKEN_KEY = 'family_album_token';

/** 生产环境可设 VITE_API_BASE=https://tuutpi.online/family-album */
export const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined)?.replace(/\/$/, '') || '';
/** 部署子路径，如 /family-album */
export const BASE_PATH = (import.meta.env.VITE_BASE_PATH as string | undefined)?.replace(/\/$/, '') || '';

export function apiPath(path: string): string {
  return `${API_BASE}${path.startsWith('/') ? path : `/${path}`}`;
}

export function appPath(path: string): string {
  const p = path.startsWith('/') ? path : `/${path}`;
  return `${BASE_PATH}${p}`;
}

export function getToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

function unwrapItems<T>(data: T[] | { items?: T[] } | null | undefined): T[] {
  if (!data) return [];
  if (Array.isArray(data)) return data;
  if ('items' in data && Array.isArray(data.items)) return data.items;
  return [];
}

function normalizeFavorite(value: unknown): boolean {
  return value === true || value === 1 || value === '1';
}

function normalizeAsset(raw: Record<string, unknown>): MediaAsset {
  return {
    ...(raw as unknown as MediaAsset),
    is_favorite: normalizeFavorite(raw.is_favorite),
  };
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getToken();
  const headers: Record<string, string> = {
    ...(options.headers as Record<string, string> || {}),
  };
  if (token && !(options.body instanceof FormData)) {
    headers['Content-Type'] = headers['Content-Type'] || 'application/json';
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`;
  }
  const resp = await fetch(apiPath(path), { ...options, headers });
  if (resp.status === 401) {
    clearToken();
    window.location.href = appPath('/login');
    throw new Error('Unauthorized');
  }
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: resp.statusText }));
    const detail = err.detail;
    const message = typeof detail === 'string' ? detail : Array.isArray(detail) ? detail[0]?.msg : resp.statusText;
    throw new Error(message || 'Request failed');
  }
  if (resp.status === 204) return {} as T;
  return resp.json();
}

/** 解析 API 路径或完整 URL（避免重复拼接 API_BASE） */
export function resolveApiUrl(pathOrUrl: string): string {
  if (pathOrUrl.startsWith('http://') || pathOrUrl.startsWith('https://')) {
    return pathOrUrl;
  }
  return apiPath(pathOrUrl);
}

/** 带 Bearer 鉴权下载二进制（Vercel 跨域部署必需） */
export async function fetchAuthenticatedBlob(pathOrUrl: string): Promise<Blob> {
  const token = getToken();
  const resp = await fetch(resolveApiUrl(pathOrUrl), {
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  });
  if (resp.status === 401) {
    clearToken();
    window.location.href = appPath('/login');
    throw new Error('Unauthorized');
  }
  if (!resp.ok) {
    throw new Error(`Request failed: ${resp.status}`);
  }
  return resp.blob();
}

/** 触发浏览器下载（跨域安全） */
export async function downloadAuthenticatedFile(pathOrUrl: string, filename: string) {
  const blob = await fetchAuthenticatedBlob(pathOrUrl);
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  URL.revokeObjectURL(url);
}

/** 导出 ZIP：支持异步任务重试 */
export async function downloadExportFile(exportId: string, maxRetries = 8, intervalMs = 2000) {
  let lastError: Error | null = null;
  for (let attempt = 0; attempt < maxRetries; attempt++) {
    try {
      await downloadAuthenticatedFile(
        `/api/exports/${exportId}/download`,
        `export_${exportId}.zip`,
      );
      return;
    } catch (e) {
      lastError = e instanceof Error ? e : new Error('Export download failed');
      if (attempt < maxRetries - 1) {
        await new Promise(resolve => setTimeout(resolve, intervalMs));
      }
    }
  }
  throw lastError || new Error('Export not ready');
}

export const api = {
  login: (username: string, password: string) =>
    request<{ access_token: string; token_type: string; expires_at?: string; user: User }>(
      '/api/auth/login',
      {
        method: 'POST',
        body: JSON.stringify({ username, password }),
        headers: { 'Content-Type': 'application/json' },
      },
    ),

  me: () => request<User>('/api/auth/me'),

  getChildren: async () => {
    const data = await request<ChildProfile[] | { items: ChildProfile[] }>('/api/children');
    return unwrapItems(data);
  },

  getAssets: async (params: Record<string, string | number | boolean | undefined> = {}) => {
    const qs = new URLSearchParams();
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== '') qs.set(k, String(v));
    });
    const data = await request<Paginated<MediaAsset>>(`/api/assets?${qs}`);
    return {
      ...data,
      items: (data.items || []).map(a => normalizeAsset(a as unknown as Record<string, unknown>)),
    };
  },

  getAsset: async (id: string) => {
    const data = await request<MediaAsset & { tags?: Tag[] }>(`/api/assets/${id}`);
    const normalized = normalizeAsset(data as unknown as Record<string, unknown>);
    return { ...normalized, tags: data.tags || [] };
  },

  updateAsset: (id: string, data: { child_id?: string; note?: string; is_favorite?: boolean }) =>
    request(`/api/assets/${id}`, {
      method: 'PATCH',
      body: JSON.stringify({
        ...data,
        is_favorite: data.is_favorite === undefined ? undefined : data.is_favorite ? 1 : 0,
      }),
    }),

  deleteAsset: (id: string) => request(`/api/assets/${id}`, { method: 'DELETE' }),

  getTags: async () => {
    const data = await request<Tag[] | { items: Tag[] }>('/api/tags');
    return unwrapItems(data);
  },

  getEvents: async () => {
    const data = await request<EventItem[] | { items: EventItem[] }>('/api/events');
    return unwrapItems(data);
  },

  getEvent: async (id: string) => {
    const event = await request<EventItem>(`/api/events/${id}`);
    const assetsRes = await api.getAssets({ event_id: id, page_size: 200 });
    return { ...event, assets: assetsRes.items };
  },

  createEvent: (data: {
    title: string;
    description?: string;
    location_name?: string;
    starts_at?: string;
    ends_at?: string;
  }) => request<EventItem>('/api/events', { method: 'POST', body: JSON.stringify(data) }),

  getAlbums: async () => {
    const data = await request<AlbumItem[] | { items: AlbumItem[] }>('/api/albums');
    return unwrapItems(data);
  },

  getAlbum: async (id: string) => {
    const album = await request<AlbumItem>(`/api/albums/${id}`);
    const assetsRes = await api.getAssets({ album_id: id, page_size: 200 });
    return { ...album, assets: assetsRes.items };
  },

  createAlbum: (data: { title: string; description?: string }) =>
    request<AlbumItem>('/api/albums', { method: 'POST', body: JSON.stringify(data) }),

  /** Hermes 后端暂未提供成员管理，404 时返回空数组 */
  getMembers: async (): Promise<Member[]> => {
    try {
      const data = await request<Member[] | { items: Member[] }>('/api/auth/members');
      return unwrapItems(data);
    } catch {
      return [];
    }
  },

  createMember: (data: { username: string; password: string; display_name: string; role: string }) =>
    request('/api/auth/members', { method: 'POST', body: JSON.stringify(data) }),

  createShareLink: async (data: { scope_type: string; scope_id: string; expires_in_days?: number }) => {
    const res = await request<{
      token: string;
      url_path?: string;
      share_url?: string;
      share_link?: { id: string; expires_at?: string };
    }>('/api/share-links', { method: 'POST', body: JSON.stringify(data) });
    return {
      token: res.token,
      url_path: res.url_path || res.share_url || `/s/${res.token}`,
      expires_at: res.share_link?.expires_at,
    };
  },

  createExport: async (data: { scope_type: string; scope_id?: string }) => {
    const res = await request<{ export: { id: string }; id?: string }>('/api/exports', {
      method: 'POST',
      body: JSON.stringify(data),
    });
    return { id: res.export?.id || res.id || '' };
  },

  downloadExport: async (exportId: string) => {
    await downloadExportFile(exportId);
  },

  getPublicShare: (token: string) =>
    fetch(apiPath(`/api/public/shares/${token}`)).then(async (r) => {
      if (!r.ok) {
        if (r.status === 410) throw new Error('链接已过期');
        throw new Error('链接无效或已禁用');
      }
      return r.json() as Promise<PublicShareData>;
    }),
};

export function thumbnailUrl(id: string) {
  return apiPath(`/api/assets/${id}/thumbnail`);
}

export function fileUrl(id: string) {
  return apiPath(`/api/assets/${id}/file`);
}

/** 公开分享缩略图（Hermes 公开接口） */
export function publicThumbnailUrl(shareToken: string, assetId: string) {
  return apiPath(`/api/public/shares/${shareToken}/assets/${assetId}/thumbnail`);
}

export interface User {
  id: string;
  username: string;
  display_name: string;
  role: string;
  family_id?: string;
}

export interface ChildProfile {
  id: string;
  name: string;
  birthday?: string | null;
  sort_order: number;
}

export interface MediaAsset {
  id: string;
  media_type: string;
  original_filename: string;
  mime_type?: string;
  file_size?: number;
  width?: number;
  height?: number;
  captured_at?: string;
  captured_at_source?: string;
  note?: string;
  is_favorite: boolean;
  child_id?: string;
  gps_lat?: number;
  gps_lng?: number;
  device_make?: string;
  device_model?: string;
  thumbnail_url?: string;
}

export interface Tag {
  id: string;
  name: string;
  color?: string;
}

export interface EventItem {
  id: string;
  title: string;
  description?: string;
  location_name?: string;
  starts_at?: string;
  ends_at?: string;
  asset_count?: number;
}

export interface AlbumItem {
  id: string;
  title: string;
  description?: string;
  asset_count?: number;
}

export interface Member {
  id: string;
  username: string;
  display_name: string;
  role: string;
  is_active: number;
}

export interface Paginated<T> {
  items: T[];
  page: number;
  page_size: number;
  total: number;
  total_pages: number;
}

export interface PublicShareData {
  scope_type?: string;
  title?: string;
  description?: string;
  assets?: MediaAsset[];
  items?: MediaAsset[];
}

/** 逐文件上传（Hermes 规范：field=file，409=重复） */
export async function uploadFilesSequentially(
  files: FileList | File[],
  options: {
    child_id?: string;
    note?: string;
    tag_names?: string[];
    onProgress?: (done: number, total: number, filename: string) => void;
  } = {},
): Promise<Array<{ filename: string; status: string; asset_id?: string; message?: string }>> {
  const list = Array.from(files);
  const results: Array<{ filename: string; status: string; asset_id?: string; message?: string }> = [];
  const token = getToken();

  for (let i = 0; i < list.length; i++) {
    const file = list[i];
    options.onProgress?.(i, list.length, file.name);

    const form = new FormData();
    form.append('file', file);
    if (options.child_id) form.append('child_id', options.child_id);
    if (options.note) form.append('note', options.note);
    if (options.tag_names?.length) form.append('tags', options.tag_names.join(','));

    try {
      const resp = await fetch(apiPath('/api/assets/upload'), {
        method: 'POST',
        headers: token ? { Authorization: `Bearer ${token}` } : {},
        body: form,
      });

      if (resp.status === 401) {
        clearToken();
        window.location.href = appPath('/login');
        throw new Error('Unauthorized');
      }

      if (resp.status === 409) {
        results.push({ filename: file.name, status: 'duplicate', message: '重复文件' });
        continue;
      }

      if (!resp.ok) {
        const err = await resp.json().catch(() => ({}));
        results.push({ filename: file.name, status: 'error', message: err.detail || '上传失败' });
        continue;
      }

      const data = await resp.json();
      const asset = data.asset || data;
      results.push({ filename: file.name, status: 'success', asset_id: asset.id });
    } catch (e) {
      results.push({
        filename: file.name,
        status: 'error',
        message: e instanceof Error ? e.message : '网络错误',
      });
    }
  }

  options.onProgress?.(list.length, list.length, '');
  return results;
}
