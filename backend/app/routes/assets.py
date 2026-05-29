import io
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app.auth import get_current_user, now_iso
from app.config import ALLOWED_EXTENSIONS, MAX_UPLOAD_SIZE
from app.db import get_connection
from app.media import asset_to_dict, detect_media_type, extract_photo_metadata, generate_thumbnail, paginate
from app.schemas import AssetUpdate, TagNamesRequest
from app.storage import compute_sha256, generate_stored_path, generate_thumbnail_path, new_id, safe_extension

router = APIRouter(prefix="/api/assets", tags=["assets"])


def _build_asset_query(family_id: str, filters: dict) -> tuple[str, list]:
    conditions = ["family_id = ?", "is_deleted = 0"]
    params: list = [family_id]

    if filters.get("child_id"):
        conditions.append("child_id = ?")
        params.append(filters["child_id"])
    if filters.get("year"):
        conditions.append("captured_at LIKE ?")
        params.append(f"{filters['year']}-%")
    if filters.get("month") and filters.get("year"):
        conditions.append("captured_at LIKE ?")
        params.append(f"{filters['year']}-{int(filters['month']):02d}-%")
    if filters.get("favorite"):
        conditions.append("is_favorite = 1")
    if filters.get("event_id"):
        conditions.append(
            "id IN (SELECT asset_id FROM event_assets WHERE event_id = ?)"
        )
        params.append(filters["event_id"])
    if filters.get("album_id"):
        conditions.append(
            "id IN (SELECT asset_id FROM album_assets WHERE album_id = ?)"
        )
        params.append(filters["album_id"])
    if filters.get("tag"):
        conditions.append(
            """id IN (
                SELECT at.asset_id FROM asset_tags at
                JOIN tags t ON t.id = at.tag_id
                WHERE t.family_id = ? AND t.name = ?
            )"""
        )
        params.extend([family_id, filters["tag"]])

    where = " AND ".join(conditions)
    return where, params


def _resolve_tag_names(conn, family_id: str, tags_str: Optional[str]) -> list[str]:
    if not tags_str:
        return []
    names = [n.strip() for n in tags_str.replace("，", ",").split(",") if n.strip()]
    tag_ids = []
    now = now_iso()
    for name in names:
        row = conn.execute(
            "SELECT id FROM tags WHERE family_id = ? AND name = ?",
            (family_id, name),
        ).fetchone()
        if row:
            tag_ids.append(row["id"])
        else:
            tid = new_id()
            conn.execute(
                "INSERT INTO tags (id, family_id, name, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (tid, family_id, name, now, now),
            )
            tag_ids.append(tid)
    return tag_ids


@router.post("/upload", status_code=201)
async def upload_asset(
    file: UploadFile = File(...),
    child_id: Optional[str] = Form(None),
    note: Optional[str] = Form(None),
    tags: Optional[str] = Form(None),
    user: dict = Depends(get_current_user),
):
    data = await file.read()
    if len(data) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=400, detail="File too large")

    ext = safe_extension(file.filename or "file.jpg")
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(status_code=400, detail="Unsupported file type")

    mime = file.content_type or "application/octet-stream"
    sha256 = compute_sha256(data)

    with get_connection() as conn:
        existing = conn.execute(
            "SELECT id FROM media_assets WHERE family_id = ? AND sha256 = ? AND is_deleted = 0",
            (user["family_id"], sha256),
        ).fetchone()
        if existing:
            raise HTTPException(status_code=409, detail="Duplicate file")

    asset_id = new_id()
    stored_path = generate_stored_path(user["family_id"], asset_id, ext)
    stored_path.write_bytes(data)

    media_type = detect_media_type(mime, file.filename or "")
    now = now_iso()
    meta = extract_photo_metadata(data, mime) if media_type == "photo" else {
        "width": None, "height": None, "captured_at": None,
        "captured_at_source": "upload_time",
        "gps_lat": None, "gps_lng": None,
        "device_make": None, "device_model": None,
    }
    captured_at = meta.get("captured_at") or now
    captured_at_source = meta.get("captured_at_source", "upload_time")

    thumb_path = None
    if media_type == "photo":
        try:
            tp = generate_thumbnail_path(user["family_id"], asset_id)
            generate_thumbnail(data, tp)
            thumb_path = str(tp)
        except Exception:
            pass

    with get_connection() as conn:
        conn.execute(
            """INSERT INTO media_assets
               (id, family_id, uploader_user_id, child_id, media_type,
                original_filename, stored_path, thumbnail_path, mime_type,
                file_size, sha256, width, height, duration_seconds,
                captured_at, captured_at_source, gps_lat, gps_lng,
                device_make, device_model, note, is_favorite, is_deleted,
                created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, 0, ?, ?)""",
            (
                asset_id, user["family_id"], user["id"], child_id, media_type,
                file.filename, str(stored_path), thumb_path, mime,
                len(data), sha256, meta.get("width"), meta.get("height"), None,
                captured_at, captured_at_source, meta.get("gps_lat"), meta.get("gps_lng"),
                meta.get("device_make"), meta.get("device_model"), note,
                now, now,
            ),
        )
        for tid in _resolve_tag_names(conn, user["family_id"], tags):
            conn.execute(
                "INSERT OR IGNORE INTO asset_tags (asset_id, tag_id, added_at) VALUES (?, ?, ?)",
                (asset_id, tid, now),
            )
        row = conn.execute("SELECT * FROM media_assets WHERE id = ?", (asset_id,)).fetchone()

    return {"asset": asset_to_dict(row)}


@router.get("")
def list_assets(
    child_id: Optional[str] = None,
    year: Optional[int] = None,
    month: Optional[int] = None,
    tag: Optional[str] = None,
    event_id: Optional[str] = None,
    album_id: Optional[str] = None,
    favorite: Optional[bool] = None,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=200),
    user: dict = Depends(get_current_user),
):
    filters = {
        "child_id": child_id, "year": year, "month": month,
        "tag": tag, "event_id": event_id, "album_id": album_id,
        "favorite": favorite,
    }
    where, params = _build_asset_query(user["family_id"], filters)
    offset = (page - 1) * page_size

    with get_connection() as conn:
        total = conn.execute(
            f"SELECT COUNT(*) as c FROM media_assets WHERE {where}", params
        ).fetchone()["c"]
        rows = conn.execute(
            f"""SELECT * FROM media_assets WHERE {where}
                ORDER BY captured_at DESC, created_at DESC
                LIMIT ? OFFSET ?""",
            params + [page_size, offset],
        ).fetchall()

    items = [asset_to_dict(r) for r in rows]
    return paginate(items, page, page_size, total)


@router.get("/{asset_id}")
def get_asset(asset_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM media_assets WHERE id = ? AND family_id = ? AND is_deleted = 0",
            (asset_id, user["family_id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Asset not found")
        tags = conn.execute(
            """SELECT t.* FROM tags t
               JOIN asset_tags at ON at.tag_id = t.id
               WHERE at.asset_id = ?""",
            (asset_id,),
        ).fetchall()
    result = asset_to_dict(row)
    result["tags"] = [dict(t) for t in tags]
    return result


@router.get("/{asset_id}/file")
def get_asset_file(asset_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT stored_path, mime_type, original_filename FROM media_assets WHERE id = ? AND family_id = ? AND is_deleted = 0",
            (asset_id, user["family_id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Asset not found")
    path = Path(row["stored_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="File not found on disk")
    return FileResponse(path, media_type=row["mime_type"], filename=row["original_filename"])


@router.get("/{asset_id}/thumbnail")
def get_asset_thumbnail(asset_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT thumbnail_path, stored_path, mime_type FROM media_assets WHERE id = ? AND family_id = ? AND is_deleted = 0",
            (asset_id, user["family_id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Asset not found")
    thumb = row["thumbnail_path"]
    if thumb and Path(thumb).exists():
        return FileResponse(thumb, media_type="image/webp")
    orig = Path(row["stored_path"])
    if orig.exists():
        return FileResponse(orig, media_type=row["mime_type"])
    raise HTTPException(status_code=404, detail="Thumbnail not found")


@router.patch("/{asset_id}")
def update_asset(asset_id: str, body: AssetUpdate, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM media_assets WHERE id = ? AND family_id = ? AND is_deleted = 0",
            (asset_id, user["family_id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Asset not found")
        updates = []
        params = []
        for field in ("child_id", "note"):
            val = getattr(body, field)
            if val is not None:
                updates.append(f"{field} = ?")
                params.append(val)
        if body.is_favorite is not None:
            updates.append("is_favorite = ?")
            params.append(1 if body.is_favorite else 0)
        if updates:
            updates.append("updated_at = ?")
            params.append(now_iso())
            params.append(asset_id)
            conn.execute(f"UPDATE media_assets SET {', '.join(updates)} WHERE id = ?", params)
    return {"message": "Updated"}


@router.delete("/{asset_id}")
def delete_asset(asset_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM media_assets WHERE id = ? AND family_id = ? AND is_deleted = 0",
            (asset_id, user["family_id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Asset not found")
        conn.execute(
            "UPDATE media_assets SET is_deleted = 1, updated_at = ? WHERE id = ?",
            (now_iso(), asset_id),
        )
    return {"message": "Moved to recycle bin"}


@router.post("/{asset_id}/tags")
def add_tags(asset_id: str, body: TagNamesRequest, user: dict = Depends(get_current_user)):
    now = now_iso()
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id FROM media_assets WHERE id = ? AND family_id = ? AND is_deleted = 0",
            (asset_id, user["family_id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Asset not found")
        tag_ids = _resolve_tag_names(conn, user["family_id"], ",".join(body.tags))
        for tid in tag_ids:
            conn.execute(
                "INSERT OR IGNORE INTO asset_tags (asset_id, tag_id, added_at) VALUES (?, ?, ?)",
                (asset_id, tid, now),
            )
    return {"message": "Tags added"}


@router.delete("/{asset_id}/tags/{tag_id}")
def remove_tag(asset_id: str, tag_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM asset_tags WHERE asset_id = ? AND tag_id = ?",
            (asset_id, tag_id),
        )
    return {"message": "Tag removed"}
