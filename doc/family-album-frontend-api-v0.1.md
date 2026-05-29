# 家庭私有相册后端：前端对接说明 v0.1

> 项目目录：`/home/hermes/family-album`  
> 后端框架：FastAPI + SQLite  
> 当前状态：MVP API 已实现并通过自动化测试。  
> 建议前端：移动端 Web / PWA，Cursor 可按本文档直接对接。

---

## 1. 本地启动

```bash
cd /home/hermes/family-album
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8095
```

健康检查：

```http
GET http://127.0.0.1:8095/health
```

返回：

```json
{"status":"ok","service":"family-album","version":"0.1.0"}
```

交互式接口文档：

```text
http://127.0.0.1:8095/docs
```

---

## 2. 认证方式

### 2.1 登录

```http
POST /api/auth/login
Content-Type: application/json
```

请求：

```json
{
  "username": "admin",
  "password": "admin123"
}
```

说明：开发默认密码是 `admin123`；正式部署前必须通过环境变量 `FAMILY_ALBUM_ADMIN_PASSWORD` 修改，或初始化后新增改密接口。

返回：

```json
{
  "access_token": "...",
  "token_type": "bearer",
  "expires_at": "2026-06-12T...Z",
  "user": {
    "id": "usr_admin",
    "username": "admin",
    "display_name": "管理员",
    "role": "admin"
  }
}
```

### 2.2 后续请求 Header

除公开分享接口外，所有接口都带：

```http
Authorization: Bearer <access_token>
```

### 2.3 当前用户

```http
GET /api/auth/me
```

### 2.4 退出

```http
POST /api/auth/logout
```

---

## 3. 数据模型概要

### 3.1 ChildProfile 孩子档案

```ts
type ChildProfile = {
  id: string;
  family_id: string;
  name: string;        // 陈铭 / 陈希 / 全家
  birthday?: string;
  avatar_asset_id?: string;
  sort_order: number;
  created_at: string;
  updated_at: string;
}
```

默认初始化三个档案：`陈铭`、`陈希`、`全家`。

### 3.2 MediaAsset 媒体资源

```ts
type MediaAsset = {
  id: string;
  family_id: string;
  uploader_user_id: string;
  child_id?: string;
  media_type: 'photo' | 'video';
  original_filename: string;
  mime_type: string;
  file_size: number;
  sha256: string;
  width?: number;
  height?: number;
  duration_seconds?: number;
  captured_at: string;              // 优先 EXIF；没有则上传时间
  captured_at_source: 'exif' | 'upload_time';
  gps_lat?: number;
  gps_lng?: number;
  device_make?: string;
  device_model?: string;
  note?: string;
  is_favorite: 0 | 1;
  is_deleted: 0 | 1;
  created_at: string;
  updated_at: string;
}
```

注意：API 返回不会暴露服务器内部 `stored_path`。

### 3.3 Album / Event

- Album：精选相册，例如“2026春节精选”。
- Event：事件，例如“陈铭生日”“杭州旅行”“学校运动会”。

两者都可以绑定多张照片/视频。

---

## 4. 核心接口

### 4.1 孩子档案

#### 列表

```http
GET /api/children
```

返回：

```json
{
  "items": [
    {"id":"child_xxx","name":"陈铭","birthday":null,"sort_order":0}
  ]
}
```

#### 新增

```http
POST /api/children
Content-Type: application/json
```

```json
{
  "name": "全家",
  "birthday": null,
  "sort_order": 2
}
```

---

### 4.2 上传照片/视频

```http
POST /api/assets/upload
Content-Type: multipart/form-data
Authorization: Bearer <token>
```

Form fields：

| 字段 | 必填 | 说明 |
|---|---:|---|
| `file` | 是 | 图片/视频文件 |
| `child_id` | 否 | 关联孩子 ID，不填表示暂未归类 |
| `note` | 否 | 备注/成长日记 |
| `tags` | 否 | 英文逗号或中文逗号前端可先转英文逗号，例如 `学校,日常` |

前端示例：

```ts
const fd = new FormData();
fd.append('file', file);
fd.append('child_id', childId);
fd.append('note', note);
fd.append('tags', '学校,日常');

const res = await fetch(`${API_BASE}/api/assets/upload`, {
  method: 'POST',
  headers: { Authorization: `Bearer ${token}` },
  body: fd,
});
```

成功：`201`

```json
{
  "asset": {
    "id": "asset_xxx",
    "child_id": "child_xxx",
    "media_type": "photo",
    "original_filename": "IMG_001.jpg",
    "captured_at": "2026-05-29T15:00:00+00:00",
    "note": "学校活动",
    "is_favorite": 0
  }
}
```

重复文件：`409 Duplicate file`。后端按 SHA256 去重。

---

### 4.3 照片/视频列表

```http
GET /api/assets?page=1&page_size=50
```

可选查询参数：

| 参数 | 说明 |
|---|---|
| `child_id` | 按孩子筛选 |
| `year` | 年份，如 `2026` |
| `month` | 月份，如 `5` |
| `tag` | 标签名 |
| `event_id` | 事件 ID |
| `album_id` | 相册 ID |
| `favorite` | `true` / `false` |
| `page` | 页码，默认 1 |
| `page_size` | 每页数量，默认 50，最大 200 |

返回：

```json
{
  "items": [
    {"id":"asset_xxx","media_type":"photo","captured_at":"...","note":"..."}
  ],
  "page": 1,
  "page_size": 50,
  "total": 123,
  "total_pages": 3
}
```

---

### 4.4 单个资源详情/原图/缩略图

详情：

```http
GET /api/assets/{asset_id}
```

原文件：

```http
GET /api/assets/{asset_id}/file
```

缩略图：

```http
GET /api/assets/{asset_id}/thumbnail
```

前端图片显示示例：

```tsx
<img src={`${API_BASE}/api/assets/${asset.id}/thumbnail`} />
```

注意：图片请求也需要鉴权 Header。若直接 `<img>` 不能带 Header，前端可：

1. 用 fetch 带 Authorization 获取 blob；
2. `URL.createObjectURL(blob)` 后给 `<img>`；
3. 或后续让后端增加短期签名图片 URL。

---

### 4.5 更新/删除资源

更新备注、孩子、收藏：

```http
PATCH /api/assets/{asset_id}
Content-Type: application/json
```

```json
{
  "child_id": "child_xxx",
  "note": "新的备注",
  "is_favorite": 1
}
```

软删除：

```http
DELETE /api/assets/{asset_id}
```

---

## 5. 事件 Event

### 5.1 列表

```http
GET /api/events
```

### 5.2 新建

```http
POST /api/events
Content-Type: application/json
```

```json
{
  "title": "陈铭生日",
  "description": "家庭生日记录",
  "location_name": "上海",
  "starts_at": "2026-07-23T00:00:00+08:00",
  "ends_at": "2026-07-23T23:59:59+08:00"
}
```

### 5.3 添加资源到事件

```http
POST /api/events/{event_id}/assets
Content-Type: application/json
```

```json
{
  "asset_ids": ["asset_1", "asset_2"]
}
```

---

## 6. 相册 Album

### 6.1 列表

```http
GET /api/albums
```

### 6.2 新建

```http
POST /api/albums
Content-Type: application/json
```

```json
{
  "title": "2026暑假精选",
  "description": "精选照片"
}
```

### 6.3 添加资源到相册

```http
POST /api/albums/{album_id}/assets
Content-Type: application/json
```

```json
{
  "asset_ids": ["asset_1", "asset_2"]
}
```

---

## 7. 标签 Tags

### 7.1 标签列表

```http
GET /api/tags
```

### 7.2 给资源添加标签

```http
POST /api/assets/{asset_id}/tags
Content-Type: application/json
```

```json
{
  "tags": ["生日", "学校", "旅行"]
}
```

---

## 8. 私密分享

### 8.1 创建分享链接

```http
POST /api/share-links
Content-Type: application/json
```

```json
{
  "scope_type": "event",
  "scope_id": "evt_xxx",
  "expires_in_days": 7
}
```

`scope_type` 可选：`asset` / `event` / `album`。

返回：

```json
{
  "share_link": {
    "id": "shr_xxx",
    "scope_type": "event",
    "scope_id": "evt_xxx",
    "expires_at": "..."
  },
  "token": "public_token",
  "url_path": "/s/public_token"
}
```

前端可以把最终链接拼成：

```text
https://your-domain/family-album/s/<token>
```

### 8.2 公开读取分享内容

```http
GET /api/public/shares/{token}
```

无需 Authorization。

返回该分享范围下的资源列表。

### 8.3 公开分享页读取缩略图/原文件

公开分享页不能调用需要登录的 `/api/assets/{asset_id}/thumbnail`，应使用分享 token 作用域下的公开媒体接口：

```http
GET /api/public/shares/{token}/assets/{asset_id}/thumbnail
GET /api/public/shares/{token}/assets/{asset_id}/file
```

这两个接口无需 Authorization，但后端会校验 `asset_id` 必须属于该分享链接对应的 asset/event/album 范围。

---

## 9. 导出 ZIP

### 9.1 创建导出

```http
POST /api/exports
Content-Type: application/json
```

```json
{
  "scope_type": "event",
  "scope_id": "evt_xxx"
}
```

返回：

```json
{
  "export": {
    "id": "exp_xxx",
    "scope_type": "event",
    "scope_id": "evt_xxx",
    "created_at": "..."
  }
}
```

### 9.2 下载导出 ZIP

```http
GET /api/exports/{export_id}/download
```

ZIP 内包含：

```text
media/<asset_id>_<original_filename>
metadata.json
```

---

## 10. 推荐前端页面

### 第一版必须页

1. 登录页 `/login`
2. 首页 `/`：最近照片流
3. 孩子时间线 `/children/:childId`
4. 上传页 `/upload`
5. 资源详情页 `/assets/:assetId`
6. 事件列表 `/events`
7. 事件详情 `/events/:eventId`
8. 相册列表 `/albums`
9. 相册详情 `/albums/:albumId`
10. 分享页 `/s/:token`

### 移动端交互建议

- 首页顶部：陈铭 / 陈希 / 全家切换。
- 时间线按月份分组。
- 上传支持多选，但前端逐个调用上传接口，便于显示进度和处理重复文件。
- 图片展示先使用缩略图，点击后再加载原图。
- 分享页只读，不显示编辑按钮。

---

## 11. 错误码约定

| 状态码 | 含义 |
|---:|---|
| 200 | 成功 |
| 201 | 创建成功 |
| 400 | 参数错误 |
| 401 | 未登录 / token 失效 |
| 404 | 资源不存在 |
| 409 | 重复文件 |
| 422 | FastAPI 参数校验失败 |
| 500 | 服务器错误 |

---

## 12. 当前 MVP 已实现能力

- 登录/退出/当前用户
- 默认家庭和孩子档案初始化
- 上传图片/视频文件
- SHA256 去重
- 图片 EXIF 拍摄时间/设备基础提取
- 图片缩略图生成
- 按孩子/年月/标签/事件/相册/收藏分页筛选
- 备注、收藏、归属孩子更新
- 软删除
- 事件、相册创建与绑定资源
- 标签自动创建与查询
- 私密分享 token
- 事件/相册/单资源 ZIP 导出
- 本地备份脚本，可同步到 OneDrive Hermes 资料库

---

## 13. 第二阶段建议补充

- 多成员账号与权限：只读、可上传、管理员。
- 短期签名图片 URL，解决 `<img>` Header 问题。
- 视频缩略图：引入 ffmpeg。
- 批量上传接口或前端上传队列。
- 人脸/场景 AI 标签，先离线跑，不自动外传。
- 月度成长小结、家庭年鉴导出。
- 后台任务队列：缩略图、AI 标签、OneDrive 备份异步执行。
