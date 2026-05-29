from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException

from app.auth import create_access_token, get_current_user, hash_password, now_iso, require_admin, verify_password
from app.config import JWT_EXPIRE_HOURS
from app.db import get_connection
from app.schemas import LoginRequest, UserCreate, UserUpdate
from app.storage import new_id

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
def login(body: LoginRequest):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE username = ? AND is_active = 1",
            (body.username,),
        ).fetchone()
    if not row or not verify_password(body.password, row["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    token = create_access_token(row["id"], row["family_id"], row["role"])
    expires_at = (datetime.now(timezone.utc) + timedelta(hours=JWT_EXPIRE_HOURS)).isoformat()
    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_at": expires_at,
        "user": {
            "id": row["id"],
            "username": row["username"],
            "display_name": row["display_name"],
            "role": row["role"],
        },
    }


@router.post("/logout")
def logout(user: dict = Depends(get_current_user)):
    return {"message": "Logged out"}


@router.get("/me")
def me(user: dict = Depends(get_current_user)):
    return {
        "id": user["id"],
        "username": user["username"],
        "display_name": user["display_name"],
        "role": user["role"],
        "family_id": user["family_id"],
    }


@router.get("/members")
def list_members(user: dict = Depends(require_admin)):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT id, username, display_name, role, is_active, created_at FROM users WHERE family_id = ?",
            (user["family_id"],),
        ).fetchall()
    return [dict(r) for r in rows]


@router.post("/members")
def create_member(body: UserCreate, user: dict = Depends(require_admin)):
    if body.role not in ("admin", "family_admin", "member"):
        raise HTTPException(status_code=400, detail="Invalid role")
    uid = new_id()
    now = now_iso()
    with get_connection() as conn:
        try:
            conn.execute(
                """INSERT INTO users
                   (id, family_id, username, display_name, password_hash, role, is_active, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?, 1, ?, ?)""",
                (uid, user["family_id"], body.username, body.display_name,
                 hash_password(body.password), body.role, now, now),
            )
        except Exception as exc:
            raise HTTPException(status_code=400, detail="Username already exists") from exc
    return {"id": uid, "username": body.username, "display_name": body.display_name, "role": body.role}


@router.patch("/members/{member_id}")
def update_member(member_id: str, body: UserUpdate, user: dict = Depends(require_admin)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM users WHERE id = ? AND family_id = ?",
            (member_id, user["family_id"]),
        ).fetchone()
        if not row:
            raise HTTPException(status_code=404, detail="Member not found")
        updates = []
        params = []
        if body.display_name is not None:
            updates.append("display_name = ?")
            params.append(body.display_name)
        if body.role is not None:
            updates.append("role = ?")
            params.append(body.role)
        if body.is_active is not None:
            updates.append("is_active = ?")
            params.append(1 if body.is_active else 0)
        if not updates:
            return dict(row)
        updates.append("updated_at = ?")
        params.append(now_iso())
        params.append(member_id)
        conn.execute(f"UPDATE users SET {', '.join(updates)} WHERE id = ?", params)
    return {"message": "Updated"}
