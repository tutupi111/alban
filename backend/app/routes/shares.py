import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse

from app.auth import get_current_user, now_iso
from app.db import get_connection
from app.media import asset_to_dict
from app.schemas import ShareLinkCreate, ShareLinkUpdate
from app.storage import new_id

router = APIRouter(tags=["shares"])


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


@router.post("/api/share-links")
def create_share_link(body: ShareLinkCreate, user: dict = Depends(get_current_user)):
    if body.scope_type not in ("album", "event", "asset"):
        raise HTTPException(status_code=400, detail="Invalid scope type")

    token = secrets.token_urlsafe(32)
    token_hash = _hash_token(token)
    expires_at = None
    if body.expires_in_days and body.expires_in_days > 0:
        expires_at = (datetime.now(timezone.utc) + timedelta(days=body.expires_in_days)).isoformat()

    sid = new_id()
    now = now_iso()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO share_links
               (id, family_id, scope_type, scope_id, token_hash, expires_at,
                is_active, created_by_user_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?, ?)""",
            (sid, user["family_id"], body.scope_type, body.scope_id,
             token_hash, expires_at, user["id"], now, now),
        )
    return {
        "share_link": {
            "id": sid,
            "scope_type": body.scope_type,
            "scope_id": body.scope_id,
            "expires_at": expires_at,
        },
        "token": token,
        "url_path": f"/s/{token}",
    }


@router.get("/api/share-links")
def list_share_links(user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, scope_type, scope_id, expires_at, is_active, created_at FROM share_links WHERE family_id = ? ORDER BY created_at DESC",
            (user["family_id"],),
        ).fetchall()
    return [dict(r) for r in rows]


@router.patch("/api/share-links/{share_id}")
def update_share_link(share_id: str, body: ShareLinkUpdate, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM share_links WHERE id = ? AND family_id = ?",
            (share_id, user["family_id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Share link not found")
        if body.is_active is not None:
            conn.execute(
                "UPDATE share_links SET is_active = ?, updated_at = ? WHERE id = ?",
                (1 if body.is_active else 0, now_iso(), share_id),
            )
    return {"message": "Updated"}


def _validate_share_token(token: str) -> dict:
    token_hash = _hash_token(token)
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM share_links WHERE token_hash = ? AND is_active = 1",
            (token_hash,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Share link not found or disabled")
    if row["expires_at"]:
        expires = datetime.fromisoformat(row["expires_at"])
        if expires.tzinfo is None:
            expires = expires.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > expires:
            raise HTTPException(status_code=410, detail="Share link expired")
    return dict(row)


def _build_public_share(link: dict) -> dict:
    scope_type = link["scope_type"]
    scope_id = link["scope_id"]

    with get_connection() as conn:
        if scope_type == "album":
            album = conn.execute("SELECT * FROM albums WHERE id = ?", (scope_id,)).fetchone()
            if not album:
                raise HTTPException(status_code=404, detail="Album not found")
            assets = conn.execute(
                """SELECT m.* FROM media_assets m
                   JOIN album_assets aa ON aa.asset_id = m.id
                   WHERE aa.album_id = ? AND m.is_deleted = 0
                   ORDER BY aa.sort_order, aa.added_at DESC""",
                (scope_id,),
            ).fetchall()
            return {
                "scope_type": "album",
                "title": album["title"],
                "description": album["description"],
                "assets": [asset_to_dict(a) for a in assets],
            }
        if scope_type == "event":
            event = conn.execute("SELECT * FROM events WHERE id = ?", (scope_id,)).fetchone()
            if not event:
                raise HTTPException(status_code=404, detail="Event not found")
            assets = conn.execute(
                """SELECT m.* FROM media_assets m
                   JOIN event_assets ea ON ea.asset_id = m.id
                   WHERE ea.event_id = ? AND m.is_deleted = 0
                   ORDER BY m.captured_at ASC""",
                (scope_id,),
            ).fetchall()
            return {
                "scope_type": "event",
                "title": event["title"],
                "description": event["description"],
                "assets": [asset_to_dict(a) for a in assets],
            }
        asset = conn.execute(
            "SELECT * FROM media_assets WHERE id = ? AND is_deleted = 0",
            (scope_id,),
        ).fetchone()
        if not asset:
            raise HTTPException(status_code=404, detail="Asset not found")
        return {
            "scope_type": "asset",
            "title": asset["original_filename"],
            "assets": [asset_to_dict(asset)],
        }


def _public_thumbnail(link: dict, asset_id: str):
    with get_connection() as conn:
        if link["scope_type"] == "album":
            ok = conn.execute(
                "SELECT 1 FROM album_assets WHERE album_id = ? AND asset_id = ?",
                (link["scope_id"], asset_id),
            ).fetchone()
        elif link["scope_type"] == "event":
            ok = conn.execute(
                "SELECT 1 FROM event_assets WHERE event_id = ? AND asset_id = ?",
                (link["scope_id"], asset_id),
            ).fetchone()
        else:
            ok = link["scope_id"] == asset_id
        if not ok:
            raise HTTPException(status_code=403, detail="Asset not in share scope")
        row = conn.execute(
            "SELECT thumbnail_path, stored_path, mime_type FROM media_assets WHERE id = ? AND is_deleted = 0",
            (asset_id,),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Asset not found")
    thumb = row["thumbnail_path"]
    if thumb and Path(thumb).exists():
        return FileResponse(thumb, media_type="image/webp")
    return FileResponse(row["stored_path"], media_type=row["mime_type"])


@router.get("/api/public/shares/{token}")
def public_share_api(token: str):
    return _build_public_share(_validate_share_token(token))


@router.get("/api/public/shares/{token}/assets/{asset_id}/thumbnail")
def public_thumbnail_api(token: str, asset_id: str):
    return _public_thumbnail(_validate_share_token(token), asset_id)


@router.get("/s/{token}")
def public_share(token: str):
    return _build_public_share(_validate_share_token(token))


@router.get("/s/{token}/assets/{asset_id}/thumbnail")
def public_thumbnail(token: str, asset_id: str):
    return _public_thumbnail(_validate_share_token(token), asset_id)
