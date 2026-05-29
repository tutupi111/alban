from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user, now_iso
from app.db import get_connection
from app.schemas import TagCreate, TagUpdate
from app.storage import new_id

router = APIRouter(prefix="/api/tags", tags=["tags"])


@router.get("")
def list_tags(user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM tags WHERE family_id = ? ORDER BY name",
            (user["family_id"],),
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.post("")
def create_tag(body: TagCreate, user: dict = Depends(get_current_user)):
    tid = new_id()
    now = now_iso()
    with get_connection() as conn:
        try:
            conn.execute(
                "INSERT INTO tags (id, family_id, name, color, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (tid, user["family_id"], body.name, body.color, now, now),
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Tag already exists") from exc
    return {"id": tid, "name": body.name}


@router.patch("/{tag_id}")
def update_tag(tag_id: str, body: TagUpdate, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM tags WHERE id = ? AND family_id = ?",
            (tag_id, user["family_id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Tag not found")
        updates = []
        params = []
        for field in ("name", "color"):
            val = getattr(body, field)
            if val is not None:
                updates.append(f"{field} = ?")
                params.append(val)
        if updates:
            updates.append("updated_at = ?")
            params.append(now_iso())
            params.append(tag_id)
            conn.execute(f"UPDATE tags SET {', '.join(updates)} WHERE id = ?", params)
    return {"message": "Updated"}


@router.delete("/{tag_id}")
def delete_tag(tag_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        conn.execute("DELETE FROM asset_tags WHERE tag_id = ?", (tag_id,))
        conn.execute("DELETE FROM tags WHERE id = ? AND family_id = ?", (tag_id, user["family_id"]))
    return {"message": "Deleted"}
