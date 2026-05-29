# 家庭私有相册 — Vercel 前端部署指南

> 架构：前端 Vercel + 后端 Hermes（`tuutpi.online/family-album`）  
> 前端目录：`frontend/`  
> 更新：2026-05-29

---

## 1. 前置条件

- Hermes 后端已 HTTPS 可访问（见 `family-album-hermes-backend-requirements-v0.2.md`）
- 已有 [Vercel](https://vercel.com) 账号
- 本仓库已推送到 GitHub / GitLab

---

## 2. Vercel 项目配置

### 2.1 Import 项目

1. Vercel Dashboard → **Add New Project**
2. 选择本仓库
3. **Root Directory** 设为 `frontend`（重要）
4. Framework Preset：**Vite**
5. Build Command：`npm run build`（默认）
6. Output Directory：`dist`（默认）

### 2.2 环境变量

在 **Settings → Environment Variables** 添加：

| 变量 | 值 | 环境 |
|------|-----|------|
| `VITE_API_BASE` | `https://tuutpi.online/family-album` | Production, Preview |

**不要设置** `VITE_BASE_PATH`（Vercel 独立域名使用根路径 `/`）。

### 2.3 SPA 路由

项目已包含 `frontend/vercel.json`，将所有非静态路径 rewrite 到 `index.html`，支持：

- `/login`
- `/assets/:id`
- `/s/:token`（分享页）
- 等 React Router 路由

---

## 3. 部署

```bash
# 本地验证构建
cd frontend
npm install
VITE_API_BASE=https://tuutpi.online/family-album npm run build

# 或通过 Vercel CLI
npm i -g vercel
cd frontend
vercel --prod
```

部署成功后访问 Vercel 提供的域名，例如 `https://family-album-xxx.vercel.app`。

---

## 4. 自定义域名（可选）

1. Vercel → Project → **Domains** → 添加域名
2. 按提示配置 DNS CNAME
3. 将新域名告知 Hermes，加入后端 CORS 白名单
4. 无需修改 `VITE_API_BASE`（仍指向 Hermes API 域名）

---

## 5. 分享链接说明

分享链接格式为：

```text
https://<vercel-域名>/s/<token>
```

由前端 `window.location.origin` 自动生成，家人通过 Vercel 域名访问只读分享页；分享页内的缩略图仍从 Hermes API 加载。

---

## 6. 跨域鉴权说明

前端部署在 Vercel、API 在 Hermes 属于跨域架构。以下能力已通过 **fetch + Bearer Token + blob** 实现，不依赖 `<img src>` / `window.open` 带鉴权：

| 功能 | 实现 |
|------|------|
| 缩略图 / 原图 | `AuthImage` + `fetchAuthenticatedBlob` |
| 视频播放 | `AuthVideo` + blob URL |
| 原图下载 | `downloadAuthenticatedFile` |
| ZIP 导出 | `downloadExportFile`（含重试） |

Hermes 必须在 CORS 中允许 Vercel 域名并暴露 `Authorization` 请求头。

---

## 7. 验收清单

部署后请逐项验证：

- [ ] 打开 Vercel 域名，登录页正常
- [ ] 使用管理员账号登录成功
- [ ] 首页照片流、孩子 Tab 切换正常
- [ ] 上传照片成功
- [ ] 照片详情页大图、下载正常
- [ ] 视频详情页可播放
- [ ] 事件页导出 ZIP 可下载
- [ ] 分享链接 `/s/:token` 无需登录可访问
- [ ] iPhone Safari 底部导航不被 Home 条遮挡

---

## 8. 常见问题

### Q: 登录后 API 全部失败？

检查 `VITE_API_BASE` 是否正确，且 Hermes CORS 已包含 Vercel 域名。

### Q: 刷新子路由 404？

确认 `vercel.json` 已提交，且 Root Directory 为 `frontend`。

### Q: Mixed Content 错误？

Hermes 后端必须使用 HTTPS，不能是 `http://` IP 地址。

### Q: 图片/视频加载慢？

跨域 blob 方案会整文件下载到浏览器内存，大视频可考虑后续 Hermes 提供 signed URL（见后端需求 v0.2）。

---

## 9. 相关文档

- `family-album-frontend-api-v0.1.md` — API 对接
- `family-album-hermes-backend-requirements-v0.2.md` — Hermes 服务器待办
- `开发日志.md` — 开发记录
