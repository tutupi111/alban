# Family Album 后端部署与运维说明 v0.1

## 1. 项目位置

```text
/home/hermes/family-album
```

目录结构：

```text
app/main.py                 FastAPI 主程序
requirements.txt            Python 依赖
tests/test_api.py           API 自动化测试
docs/frontend-api.md        前端对接说明
deploy/family-album.service systemd 示例
deploy/nginx-family-album.conf nginx 示例
backup.sh                   本地压缩 + OneDrive 备份脚本
data/                       SQLite、媒体、缩略图、导出 ZIP
```

## 2. 安装依赖

当前 Hermes venv 已可运行测试。如需独立 venv：

```bash
cd /home/hermes/family-album
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 3. 开发运行

```bash
cd /home/hermes/family-album
python3 -m uvicorn app.main:app --host 127.0.0.1 --port 8095
```

健康检查：

```bash
curl http://127.0.0.1:8095/health
```

接口文档：

```text
http://127.0.0.1:8095/docs
```

## 4. 环境变量

参考 `.env.example`。

关键变量：

```bash
FAMILY_ALBUM_ROOT=/home/hermes/family-album
FAMILY_ALBUM_DB=/home/hermes/family-album/data/family_album.db
FAMILY_ALBUM_DATA=/home/hermes/family-album/data
FAMILY_ALBUM_ADMIN_PASSWORD=change-before-public-deploy
FAMILY_ALBUM_CORS=http://localhost:5173,http://localhost:3000
```

正式暴露公网前必须修改管理员密码，并收紧 CORS。

## 5. systemd 部署

示例文件：

```text
/home/hermes/family-album/deploy/family-album.service
```

安装方式示例：

```bash
sudo cp /home/hermes/family-album/deploy/family-album.service /etc/systemd/system/family-album.service
sudo systemctl daemon-reload
sudo systemctl enable --now family-album.service
sudo systemctl status family-album.service
```

注意：示例 service 里的 `FAMILY_ALBUM_ADMIN_PASSWORD` 必须先改掉。

## 6. Nginx 反代

示例文件：

```text
/home/hermes/family-album/deploy/nginx-family-album.conf
```

建议路径：

```text
https://tuutpi.online/family-album/
```

后端 API 反代：

```text
/family-album/api/ -> http://127.0.0.1:8095/api/
/family-album/health -> http://127.0.0.1:8095/health
```

若部署前端静态文件，可让 Nginx：

```text
/family-album/ -> 前端 dist 目录
```

## 7. 备份

手动备份：

```bash
cd /home/hermes/family-album
./backup.sh
```

脚本会将 `data/` 打包到：

```text
/home/hermes/family-album/backups/family-album-backup-YYYYMMDD-HHMMSS.tar.gz
```

如果 rclone 可用，会尝试同步到：

```text
onedrive:Hermes资料库/家庭私有相册/backups/
```

## 8. 测试

```bash
cd /home/hermes/family-album
python3 -m pytest tests/test_api.py -q
python3 -m py_compile app/main.py
```

当前已通过：

```text
3 passed
```

## 9. 安全边界

- 这是家庭私有资料系统，不建议接第三方外部 AI/云识别服务作为默认流程。
- 后端当前只本地保存文件，不主动上传原始照片到第三方。
- OneDrive 备份只通过本机 rclone 执行，配置和 token 不写入代码/文档。
- 分享链接目前是 bearer-token 式公开访问，适合家庭临时分享；正式长期使用建议增加失效、撤销和访问日志。

## 10. 下一步后端增强建议

1. 增加账号管理：家人账号、权限角色、改密码。
2. 增加 signed media URL，方便前端直接 `<img src>`。
3. 引入后台任务：大文件上传后异步缩略图、视频封面、备份。
4. 增加上传大小限制和文件类型白名单。
5. 增加日志审计：谁查看/下载/分享。
6. 增加软删除回收站与真正清理任务。
