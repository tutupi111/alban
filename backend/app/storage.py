import hashlib
import uuid
from pathlib import Path

from app.config import MEDIA_DIR, THUMBNAIL_DIR, EXPORT_DIR, BACKUP_DIR


def ensure_dirs():
    for d in (MEDIA_DIR, THUMBNAIL_DIR, EXPORT_DIR, BACKUP_DIR):
        d.mkdir(parents=True, exist_ok=True)


def new_id() -> str:
    return str(uuid.uuid4())


def compute_sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def generate_stored_path(family_id: str, asset_id: str, ext: str) -> Path:
    sub = asset_id[:2]
    path = MEDIA_DIR / family_id / sub / f"{asset_id}{ext}"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def generate_thumbnail_path(family_id: str, asset_id: str) -> Path:
    sub = asset_id[:2]
    path = THUMBNAIL_DIR / family_id / sub / f"{asset_id}.webp"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def safe_extension(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    return ext if ext else ".bin"
