import uuid

from app.auth import hash_password, now_iso
from app.config import (
    ADMIN_DISPLAY_NAME,
    ADMIN_PASSWORD,
    ADMIN_USERNAME,
    DEFAULT_CHILDREN,
    DEFAULT_TAGS,
    FAMILY_NAME,
)
from app.db import get_connection, init_db
from app.storage import ensure_dirs, new_id


def seed_database():
    init_db()
    ensure_dirs()
    with get_connection() as conn:
        existing = conn.execute("SELECT COUNT(*) as c FROM families").fetchone()["c"]
        if existing > 0:
            return

        family_id = new_id()
        now = now_iso()
        conn.execute(
            "INSERT INTO families (id, name, created_at, updated_at) VALUES (?, ?, ?, ?)",
            (family_id, FAMILY_NAME, now, now),
        )

        admin_id = new_id()
        conn.execute(
            """INSERT INTO users
               (id, family_id, username, display_name, password_hash, role, is_active, created_at, updated_at)
               VALUES (?, ?, ?, ?, ?, 'admin', 1, ?, ?)""",
            (admin_id, family_id, ADMIN_USERNAME, ADMIN_DISPLAY_NAME,
             hash_password(ADMIN_PASSWORD), now, now),
        )

        for i, name in enumerate(DEFAULT_CHILDREN):
            conn.execute(
                """INSERT INTO child_profiles
                   (id, family_id, name, sort_order, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (new_id(), family_id, name, i, now, now),
            )

        for tag_name in DEFAULT_TAGS:
            conn.execute(
                """INSERT INTO tags (id, family_id, name, created_at, updated_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (new_id(), family_id, tag_name, now, now),
            )
