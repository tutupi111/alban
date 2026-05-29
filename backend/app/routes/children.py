from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user, now_iso, require_admin
from app.db import get_connection
from app.schemas import ChildCreate, ChildUpdate
from app.storage import new_id

router = APIRouter(prefix="/api/children", tags=["children"])


@router.get("")
def list_children(user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM child_profiles WHERE family_id = ? ORDER BY sort_order, name",
            (user["family_id"],),
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.post("")
def create_child(body: ChildCreate, user: dict = Depends(require_admin)):
    cid = new_id()
    now = now_iso()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO child_profiles
               (id, family_id, name, birthday, sort_order, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (cid, user["family_id"], body.name, body.birthday, body.sort_order, now, now),
        )
    return {"id": cid, "name": body.name}


@router.patch("/{child_id}")
def update_child(child_id: str, body: ChildUpdate, user: dict = Depends(require_admin)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM child_profiles WHERE id = ? AND family_id = ?",
            (child_id, user["family_id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Child not found")
        updates = []
        params = []
        for field in ("name", "birthday", "sort_order"):
            val = getattr(body, field)
            if val is not None:
                updates.append(f"{field} = ?")
                params.append(val)
        if updates:
            updates.append("updated_at = ?")
            params.append(now_iso())
            params.append(child_id)
            conn.execute(f"UPDATE child_profiles SET {', '.join(updates)} WHERE id = ?", params)
    return {"message": "Updated"}


@router.delete("/{child_id}")
def delete_child(child_id: str, user: dict = Depends(require_admin)):
    raise HTTPException(status_code=501, detail="Delete disabled in MVP")
