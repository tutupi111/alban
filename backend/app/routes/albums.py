from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user, now_iso
from app.db import get_connection
from app.media import asset_to_dict
from app.schemas import AlbumCreate, AlbumUpdate, AssetIdsRequest
from app.storage import new_id

router = APIRouter(prefix="/api/albums", tags=["albums"])


@router.get("")
def list_albums(user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT a.*, COUNT(aa.asset_id) as asset_count
               FROM albums a
               LEFT JOIN album_assets aa ON aa.album_id = a.id
               WHERE a.family_id = ?
               GROUP BY a.id
               ORDER BY a.updated_at DESC""",
            (user["family_id"],),
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.post("")
def create_album(body: AlbumCreate, user: dict = Depends(get_current_user)):
    aid = new_id()
    now = now_iso()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO albums (id, family_id, title, description, created_by_user_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (aid, user["family_id"], body.title, body.description, user["id"], now, now),
        )
    return {"id": aid, "title": body.title}


@router.get("/{album_id}")
def get_album(album_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        album = conn.execute(
            "SELECT * FROM albums WHERE id = ? AND family_id = ?",
            (album_id, user["family_id"]),
        ).fetchone()
        if not album:
            raise HTTPException(status_code=404, detail="Album not found")
        assets = conn.execute(
            """SELECT m.* FROM media_assets m
               JOIN album_assets aa ON aa.asset_id = m.id
               WHERE aa.album_id = ? AND m.is_deleted = 0
               ORDER BY aa.sort_order, aa.added_at DESC""",
            (album_id,),
        ).fetchall()
    result = dict(album)
    result["assets"] = [asset_to_dict(a) for a in assets]
    return result


@router.patch("/{album_id}")
def update_album(album_id: str, body: AlbumUpdate, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM albums WHERE id = ? AND family_id = ?",
            (album_id, user["family_id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Album not found")
        updates = []
        params = []
        for field in ("title", "description"):
            val = getattr(body, field)
            if val is not None:
                updates.append(f"{field} = ?")
                params.append(val)
        if updates:
            updates.append("updated_at = ?")
            params.append(now_iso())
            params.append(album_id)
            conn.execute(f"UPDATE albums SET {', '.join(updates)} WHERE id = ?", params)
    return {"message": "Updated"}


@router.post("/{album_id}/assets")
def add_assets(album_id: str, body: AssetIdsRequest, user: dict = Depends(get_current_user)):
    now = now_iso()
    with get_connection() as conn:
        album = conn.execute(
            "SELECT id FROM albums WHERE id = ? AND family_id = ?",
            (album_id, user["family_id"]),
        ).fetchone()
        if not album:
            raise HTTPException(status_code=404, detail="Album not found")
        for i, aid in enumerate(body.asset_ids):
            conn.execute(
                "INSERT OR IGNORE INTO album_assets (album_id, asset_id, sort_order, added_at) VALUES (?, ?, ?, ?)",
                (album_id, aid, i, now),
            )
        conn.execute("UPDATE albums SET updated_at = ? WHERE id = ?", (now, album_id))
    return {"message": "Assets added"}


@router.delete("/{album_id}/assets/{asset_id}")
def remove_asset(album_id: str, asset_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM album_assets WHERE album_id = ? AND asset_id = ?",
            (album_id, asset_id),
        )
    return {"message": "Asset removed"}
