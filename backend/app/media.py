import io
import json
from datetime import datetime, timezone
from typing import Optional

import exifread
from PIL import Image

from app.config import ALLOWED_PHOTO_TYPES, ALLOWED_VIDEO_TYPES


def _parse_exif_datetime(value) -> Optional[str]:
    if value is None:
        return None
    try:
        dt_str = str(value)
        for fmt in ("%Y:%m:%d %H:%M:%S", "%Y-%m-%d %H:%M:%S"):
            try:
                dt = datetime.strptime(dt_str, fmt)
                return dt.replace(tzinfo=timezone.utc).isoformat()
            except ValueError:
                continue
    except Exception:
        pass
    return None


def _rational_to_float(val) -> Optional[float]:
    try:
        if hasattr(val, "num") and hasattr(val, "den"):
            return float(val.num) / float(val.den) if val.den else None
        return float(val)
    except Exception:
        return None


def extract_photo_metadata(data: bytes, mime_type: str) -> dict:
    result = {
        "width": None,
        "height": None,
        "captured_at": None,
        "captured_at_source": "upload_time",
        "gps_lat": None,
        "gps_lng": None,
        "device_make": None,
        "device_model": None,
    }
    try:
        img = Image.open(io.BytesIO(data))
        result["width"], result["height"] = img.size
    except Exception:
        pass

    if mime_type not in ALLOWED_PHOTO_TYPES:
        return result

    try:
        tags = exifread.process_file(io.BytesIO(data), details=False)
        dt = tags.get("EXIF DateTimeOriginal") or tags.get("Image DateTime")
        captured = _parse_exif_datetime(dt)
        if captured:
            result["captured_at"] = captured
            result["captured_at_source"] = "exif"

        make = tags.get("Image Make")
        model = tags.get("Image Model")
        if make:
            result["device_make"] = str(make)
        if model:
            result["device_model"] = str(model)

        lat_ref = tags.get("GPS GPSLatitudeRef")
        lat = tags.get("GPS GPSLatitude")
        lng_ref = tags.get("GPS GPSLongitudeRef")
        lng = tags.get("GPS GPSLongitude")
        if lat and lng:
            lat_val = _gps_to_decimal(lat, lat_ref)
            lng_val = _gps_to_decimal(lng, lng_ref)
            if lat_val is not None and lng_val is not None:
                result["gps_lat"] = lat_val
                result["gps_lng"] = lng_val
    except Exception:
        pass
    return result


def _gps_to_decimal(coord, ref) -> Optional[float]:
    try:
        d = _rational_to_float(coord.values[0])
        m = _rational_to_float(coord.values[1])
        s = _rational_to_float(coord.values[2])
        if d is None:
            return None
        decimal = d + (m or 0) / 60 + (s or 0) / 3600
        ref_str = str(ref) if ref else "N"
        if ref_str in ("S", "W"):
            decimal = -decimal
        return decimal
    except Exception:
        return None


def generate_thumbnail(data: bytes, output_path, max_size: int = 800):
    img = Image.open(io.BytesIO(data))
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")
    img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
    img.save(output_path, "WEBP", quality=85)


def detect_media_type(mime_type: str, filename: str) -> str:
    ext = filename.lower().rsplit(".", 1)[-1] if "." in filename else ""
    if mime_type in ALLOWED_PHOTO_TYPES or ext in ("jpg", "jpeg", "png", "webp"):
        return "photo"
    if mime_type in ALLOWED_VIDEO_TYPES or ext in ("mp4", "mov"):
        return "video"
    return "photo"


def asset_to_dict(row) -> dict:
    hidden = {"stored_path", "thumbnail_path", "password_hash"}
    d = {k: v for k, v in dict(row).items() if k not in hidden}
    d["is_favorite"] = int(d.get("is_favorite") or 0)
    d["is_deleted"] = int(d.get("is_deleted") or 0)
    return d


def paginate(items, page: int, page_size: int, total: int) -> dict:
    total_pages = max(1, (total + page_size - 1) // page_size)
    return {
        "items": items,
        "page": page,
        "page_size": page_size,
        "total": total,
        "total_pages": total_pages,
    }
