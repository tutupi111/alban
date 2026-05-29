from fastapi import APIRouter, Depends, HTTPException

from app.auth import get_current_user, now_iso
from app.db import get_connection
from app.media import asset_to_dict
from app.schemas import EventCreate, EventUpdate, AssetIdsRequest
from app.storage import new_id

router = APIRouter(prefix="/api/events", tags=["events"])


@router.get("")
def list_events(user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        rows = conn.execute(
            """SELECT e.*, COUNT(ea.asset_id) as asset_count
               FROM events e
               LEFT JOIN event_assets ea ON ea.event_id = e.id
               WHERE e.family_id = ?
               GROUP BY e.id
               ORDER BY e.starts_at DESC, e.created_at DESC""",
            (user["family_id"],),
        ).fetchall()
    return {"items": [dict(r) for r in rows]}


@router.post("")
def create_event(body: EventCreate, user: dict = Depends(get_current_user)):
    eid = new_id()
    now = now_iso()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO events
               (id, family_id, title, description, location_name, starts_at, ends_at,
                created_by_user_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (eid, user["family_id"], body.title, body.description, body.location_name,
             body.starts_at, body.ends_at, user["id"], now, now),
        )
    return {"id": eid, "title": body.title}


@router.get("/{event_id}")
def get_event(event_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        event = conn.execute(
            "SELECT * FROM events WHERE id = ? AND family_id = ?",
            (event_id, user["family_id"]),
        ).fetchone()
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        assets = conn.execute(
            """SELECT m.* FROM media_assets m
               JOIN event_assets ea ON ea.asset_id = m.id
               WHERE ea.event_id = ? AND m.is_deleted = 0
               ORDER BY m.captured_at ASC, ea.added_at ASC""",
            (event_id,),
        ).fetchall()
    result = dict(event)
    result["assets"] = [asset_to_dict(a) for a in assets]
    return result


@router.patch("/{event_id}")
def update_event(event_id: str, body: EventUpdate, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM events WHERE id = ? AND family_id = ?",
            (event_id, user["family_id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Event not found")
        updates = []
        params = []
        for field in ("title", "description", "location_name", "starts_at", "ends_at"):
            val = getattr(body, field)
            if val is not None:
                updates.append(f"{field} = ?")
                params.append(val)
        if updates:
            updates.append("updated_at = ?")
            params.append(now_iso())
            params.append(event_id)
            conn.execute(f"UPDATE events SET {', '.join(updates)} WHERE id = ?", params)
    return {"message": "Updated"}


@router.post("/{event_id}/assets")
def add_assets(event_id: str, body: AssetIdsRequest, user: dict = Depends(get_current_user)):
    now = now_iso()
    with get_connection() as conn:
        event = conn.execute(
            "SELECT id FROM events WHERE id = ? AND family_id = ?",
            (event_id, user["family_id"]),
        ).fetchone()
        if not event:
            raise HTTPException(status_code=404, detail="Event not found")
        for i, aid in enumerate(body.asset_ids):
            conn.execute(
                "INSERT OR IGNORE INTO event_assets (event_id, asset_id, sort_order, added_at) VALUES (?, ?, ?, ?)",
                (event_id, aid, i, now),
            )
        conn.execute("UPDATE events SET updated_at = ? WHERE id = ?", (now, event_id))
    return {"message": "Assets added"}


@router.delete("/{event_id}/assets/{asset_id}")
def remove_asset(event_id: str, asset_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        conn.execute(
            "DELETE FROM event_assets WHERE event_id = ? AND asset_id = ?",
            (event_id, asset_id),
        )
    return {"message": "Asset removed"}
