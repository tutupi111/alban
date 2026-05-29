# 家庭私有相册

面向陈航家庭自用的私有照片/视频管理系统 MVP。

## 项目结构

```
alban/
├── frontend/         # Vite + React → 部署到 Vercel
├── backend/          # FastAPI 参考实现（生产用 Hermes 服务器）
├── doc/              # 文档与开发日志
└── 家庭私有相册_照片管理MVP需求文档_2026-05-29.md
```

## 生产架构

```text
前端  Vercel   https://<your-app>.vercel.app
后端  Hermes   https://tuutpi.online/family-album
```

## 文档索引

| 文档 | 说明 |
|------|------|
| [family-album-vercel-deploy.md](doc/family-album-vercel-deploy.md) | **Vercel 前端部署指南** |
| [family-album-hermes-backend-requirements-v0.2.md](doc/family-album-hermes-backend-requirements-v0.2.md) | **Hermes 后端待办（给服务器端）** |
| [family-album-frontend-api-v0.1.md](doc/family-album-frontend-api-v0.1.md) | API 对接说明 |
| [family-album-deploy-v0.1.md](doc/family-album-deploy-v0.1.md) | Hermes 运维参考 |
| [开发日志.md](doc/开发日志.md) | 开发记录 |

## 本地开发

```bash
# 终端 1 — 后端（8095）
cd backend
venv\Scripts\uvicorn app.main:app --reload --host 127.0.0.1 --port 8095

# 终端 2 — 前端
cd frontend
npm install
npm run dev
```

访问 http://localhost:5173

## Vercel 部署（摘要）

1. Root Directory = `frontend`
2. 环境变量 `VITE_API_BASE=https://tuutpi.online/family-album`
3. 详见 [doc/family-album-vercel-deploy.md](doc/family-album-vercel-deploy.md)

默认管理员（**生产环境必须修改**）：`admin` / `admin123`
