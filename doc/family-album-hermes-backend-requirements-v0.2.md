# 家庭私有相册 — Hermes 后端需求更新 v0.2

> 面向：Hermes 服务器端开发/运维  
> 前置文档：`family-album-frontend-api-v0.1.md`、`family-album-deploy-v0.1.md`  
> 前端部署：Vercel（见 `family-album-vercel-deploy.md`）  
> 日期：2026-05-29  
> 状态：**待 Hermes 实施**

---

## 1. 架构变更说明

v0.1 假设前后端同域部署（Nginx 挂载 `/family-album/`）。

**v0.2 起前端改为 Vercel 独立部署**，后端仍在 Hermes 服务器：

```text
用户浏览器
  ├─ 页面/UI     →  https://<vercel-app>.vercel.app
  └─ API/媒体    →  https://tuutpi.online/family-album/api/...
```

这意味着：

1. 浏览器会发起**跨域**请求（CORS 必须正确配置）
2. 前端使用 JWT Bearer，**不会**通过 Cookie 同源传递
3. 私有媒体文件由前端 `fetch + Authorization` 拉取，**暂不使用** `<img src>` 直连（除非后续提供 signed URL）

---

## 2. P0 — 上线前必须完成

### 2.1 HTTPS 公网访问

| 项 | 要求 |
|----|------|
| API 基址 | `https://tuutpi.online/family-album` |
| 健康检查 | `GET https://tuutpi.online/family-album/health` 返回 200 |
| 证书 | 有效 TLS，不可仅 HTTP |

**原因：** Vercel 前端为 HTTPS，调用 HTTP 后端会被浏览器拦截（Mixed Content）。

---

### 2.2 CORS 跨域配置

环境变量 `FAMILY_ALBUM_CORS` 需包含 **所有前端 Origin**（逗号分隔）：

```bash
FAMILY_ALBUM_CORS=https://your-app.vercel.app,https://album.custom-domain.com,http://localhost:5173
```

#### 必须允许的请求头

```text
Authorization
Content-Type
```

#### 必须允许的 HTTP 方法

```text
GET, POST, PATCH, DELETE, OPTIONS
```

#### 必须暴露的行为

- `OPTIONS` 预检请求正常返回 204/200
- 上传 `multipart/form-data` 的预检可通过
- 允许携带 `Authorization: Bearer <token>` 的跨域 GET（媒体文件、导出 ZIP）

#### 验收

从 Vercel 域名打开浏览器 DevTools → Network：

- `POST /api/auth/login` 无 CORS 错误
- `GET /api/assets/{id}/thumbnail` 带 Authorization 成功
- `POST /api/assets/upload` 成功

---

### 2.3 修改默认管理员密码

部署前**必须**修改：

```bash
FAMILY_ALBUM_ADMIN_PASSWORD=<强密码>
```

禁止使用文档默认值 `admin123`。

---

### 2.4 Nginx 反向代理

确认以下路径可用（与 v0.1 一致）：

```text
https://tuutpi.online/family-album/api/     → 127.0.0.1:8095/api/
https://tuutpi.online/family-album/health    → 127.0.0.1:8095/health
```

**注意：** v0.2 不再要求 Nginx 托管前端静态文件（前端由 Vercel 提供）。

公开分享 API 必须可从浏览器跨域访问（无需 Authorization）：

```text
GET /api/public/shares/{token}
GET /api/public/shares/{token}/assets/{asset_id}/thumbnail
```

---

### 2.5 systemd 服务自启动

```bash
sudo systemctl enable --now family-album.service
sudo systemctl status family-album.service
```

服务异常时家庭相册完全不可用，需配置开机自启。

---

## 3. P1 — 上线后尽快完成

### 3.1 每日数据库备份

```bash
# 手动验证
cd /home/hermes/family-album
./backup.sh
```

要求：

- 备份文件写入 `backups/family-album-backup-YYYYMMDD-HHMMSS.tar.gz`
- 配置 cron 或 systemd timer 每日执行
- rclone 可用时同步到 `onedrive:Hermes资料库/家庭私有相册/backups/`
- 失败时有日志，不影响 API 正常服务

---

### 3.2 导出 ZIP 异步任务

前端导出流程：

1. `POST /api/exports` → 返回 `{ export: { id } }`
2. 轮询 `GET /api/exports/{id}/download`（带 Bearer，最多重试约 16 秒）

请确认：

- 导出任务在合理时间内完成（建议 < 30 秒，事件级 ZIP）
- 未完成时 download 返回 404；完成后返回 `application/zip`
- 大事件导出不会阻塞 uvicorn worker 过久（可考虑后台任务队列）

---

### 3.3 上传限制与安全

| 项 | 建议 |
|----|------|
| 单文件大小上限 | 100MB（或与 Nginx `client_max_body_size` 一致） |
| 允许 MIME | image/jpeg, image/png, image/webp, video/mp4, video/quicktime |
| 拒绝可执行文件 | 必须有扩展名/MIME 白名单 |

---

## 4. P2 — 建议增强（非阻塞上线）

### 4.1 短期 Signed Media URL

**背景：** 前端 Vercel 跨域部署时，私有视频/大图目前通过 blob 整文件下载，大文件体验差。

**建议 API：**

```http
POST /api/assets/{asset_id}/signed-url
Authorization: Bearer <token>
```

响应：

```json
{
  "url": "https://tuutpi.online/family-album/api/media/signed/...",
  "expires_at": "2026-05-29T12:10:00Z"
}
```

- 有效期 5–15 分钟
- 仅授权用户可生成
- 可用于 `<video src>` / `<img src>` 直连，减少前端内存占用

---

### 4.2 家庭成员账号 API

前端已有 `/settings/members` 页面，当前 Hermes 若未实现则静默降级。

建议补充（与 v0.1 需求文档 §2 一致）：

```http
GET  /api/auth/members
POST /api/auth/members
PATCH /api/auth/members/{id}
```

角色：`admin` / `family_admin` / `member`

---

### 4.3 视频缩略图 / ffprobe

MVP 可不转码，但建议：

- 上传 mp4/mov 后异步生成封面缩略图
- ffprobe 提取 duration、宽高写入 `media_assets`

---

### 4.4 分享链接审计

- 记录分享创建/撤销/访问次数
- 支持管理员查看活跃分享列表

---

## 5. API 契约确认清单

请 Hermes 确认以下接口与 `family-album-frontend-api-v0.1.md` 一致，前端已对接：

| 接口 | 前端用途 |
|------|----------|
| `POST /api/auth/login` | 登录 |
| `GET /api/auth/me` | 会话恢复 |
| `GET /api/children` → `{ items }` | 孩子 Tab |
| `POST /api/assets/upload` field=`file` | 上传 |
| `GET /api/assets` | 时间线 |
| `GET /api/assets/{id}/thumbnail` | 缩略图（需 Bearer） |
| `GET /api/assets/{id}/file` | 原图/视频（需 Bearer） |
| `POST /api/share-links` field=`expires_in_days` | 生成分享 |
| `GET /api/public/shares/{token}` | 公开分享页 |
| `GET /api/public/shares/{token}/assets/{id}/thumbnail` | 分享缩略图 |
| `POST /api/exports` body=`scope_type` | 创建导出 |
| `GET /api/exports/{id}/download` | 下载 ZIP（需 Bearer） |

---

## 6. Hermes 交付物

| 交付物 | 说明 |
|--------|------|
| 可访问的 HTTPS API | `https://tuutpi.online/family-album/health` OK |
| CORS 已配置 | 含 Vercel 生产域名 |
| 密码已修改 | 非默认 admin123 |
| systemd 运行 | `systemctl status family-album` active |
| 备份脚本可执行 | `./backup.sh` 成功 |
| 联调确认 | 配合前端完成 §7 验收 |

---

## 7. 联调验收（与 Vercel 前端）

由陈航或 Cursor 在 Vercel 部署完成后，与 Hermes 联合验收：

1. Vercel 登录页 → 登录成功
2. 上传 3 张照片 → 时间线可见
3. 照片详情 → 大图、下载 OK
4. 上传 1 个短视频 → 详情页可播放
5. 创建事件 → 导出 ZIP 下载 OK
6. 生成分享链接 → 无痕窗口打开 `/s/:token` OK
7. iPhone Safari 全流程 smoke test

---

## 8. 不在 Hermes 范围内

以下由 Cursor / Vercel 负责，Hermes 无需实施：

- Vercel 项目配置、`vercel.json`
- 前端环境变量 `VITE_API_BASE`
- 前端 blob 鉴权下载逻辑
- 移动端 UI（孩子 Tab、月份分组、安全区）

---

## 9. 变更记录

| 版本 | 日期 | 说明 |
|------|------|------|
| v0.1 | 2026-05-29 | 初版 API + 同域部署 |
| v0.2 | 2026-05-29 | 前端改 Vercel 跨域部署，明确 CORS/HTTPS/联调要求 |

---

*如有接口变更，请同步更新 `family-album-frontend-api-v0.1.md` 并通知前端。*
