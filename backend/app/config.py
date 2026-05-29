import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
DATABASE_PATH = os.getenv("DATABASE_PATH", str(BASE_DIR / "data" / "family_album.db"))
MEDIA_DIR = Path(os.getenv("MEDIA_DIR", str(BASE_DIR / "data" / "media")))
THUMBNAIL_DIR = Path(os.getenv("THUMBNAIL_DIR", str(BASE_DIR / "data" / "thumbnails")))
EXPORT_DIR = Path(os.getenv("EXPORT_DIR", str(BASE_DIR / "data" / "exports")))
BACKUP_DIR = Path(os.getenv("BACKUP_DIR", str(BASE_DIR / "backups")))

ADMIN_USERNAME = os.getenv("ADMIN_USERNAME", "admin")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "admin123")
ADMIN_DISPLAY_NAME = os.getenv("ADMIN_DISPLAY_NAME", "陈航")
FAMILY_NAME = os.getenv("FAMILY_NAME", "陈航家庭")

JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 72
MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100MB
ALLOWED_PHOTO_TYPES = {"image/jpeg", "image/png", "image/webp", "image/jpg"}
ALLOWED_VIDEO_TYPES = {"video/mp4", "video/quicktime"}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".mp4", ".mov"}

DEFAULT_TAGS = [
    "学校", "生日", "旅行", "家庭", "运动",
    "钓鱼", "体检", "证件照", "作品/奖状", "日常",
]

DEFAULT_CHILDREN = ["陈铭", "陈希", "全家"]
