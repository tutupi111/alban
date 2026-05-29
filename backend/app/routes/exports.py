import json
import shutil
import zipfile
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi.responses import FileResponse

from app.auth import get_current_user, now_iso
from app.config import BACKUP_DIR, EXPORT_DIR
from app.db import get_connection, get_db_path
from app.schemas import ExportCreate
from app.storage import new_id

router = APIRouter(prefix="/api/exports", tags=["exports"])


def _run_export(export_id: str, family_id: str, scope_type: str, scope_id: str | None):
    try:
        export_dir = EXPORT_DIR / export_id
        export_dir.mkdir(parents=True, exist_ok=True)
        metadata = {"scope_type": scope_type, "scope_id": scope_id, "assets": []}

        with get_connection() as conn:
            if scope_type == "event" and scope_id:
                assets = conn.execute(
                    """SELECT m.* FROM media_assets m
                       JOIN event_assets ea ON ea.asset_id = m.id
                       WHERE ea.event_id = ? AND m.is_deleted = 0""",
                    (scope_id,),
                ).fetchall()
            elif scope_type == "album" and scope_id:
                assets = conn.execute(
                    """SELECT m.* FROM media_assets m
                       JOIN album_assets aa ON aa.asset_id = m.id
                       WHERE aa.album_id = ? AND m.is_deleted = 0""",
                    (scope_id,),
                ).fetchall()
            elif scope_type == "asset" and scope_id:
                assets = conn.execute(
                    "SELECT * FROM media_assets WHERE id = ? AND family_id = ? AND is_deleted = 0",
                    (scope_id, family_id),
                ).fetchall()
            elif scope_type == "child" and scope_id:
                assets = conn.execute(
                    "SELECT * FROM media_assets WHERE child_id = ? AND family_id = ? AND is_deleted = 0",
                    (scope_id, family_id),
                ).fetchall()
            else:
                assets = conn.execute(
                    "SELECT * FROM media_assets WHERE family_id = ? AND is_deleted = 0",
                    (family_id,),
                ).fetchall()

        for asset in assets:
            src = Path(asset["stored_path"])
            if src.exists():
                dest = export_dir / asset["original_filename"]
                counter = 1
                while dest.exists():
                    stem = Path(asset["original_filename"]).stem
                    ext = Path(asset["original_filename"]).suffix
                    dest = export_dir / f"{stem}_{counter}{ext}"
                    counter += 1
                shutil.copy2(src, dest)
            metadata["assets"].append({
                "id": asset["id"],
                "filename": asset["original_filename"],
                "captured_at": asset["captured_at"],
                "note": asset["note"],
            })

        (export_dir / "metadata.json").write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8"
        )

        zip_path = EXPORT_DIR / f"{export_id}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for f in export_dir.iterdir():
                zf.write(f, f.name)
        shutil.rmtree(export_dir)

        with get_connection() as conn:
            conn.execute(
                "UPDATE export_jobs SET status = 'completed', file_path = ?, updated_at = ? WHERE id = ?",
                (str(zip_path), now_iso(), export_id),
            )
    except Exception as exc:
        with get_connection() as conn:
            conn.execute(
                "UPDATE export_jobs SET status = 'failed', error_message = ?, updated_at = ? WHERE id = ?",
                (str(exc), now_iso(), export_id),
            )


@router.post("")
def create_export(body: ExportCreate, background: BackgroundTasks, user: dict = Depends(get_current_user)):
    eid = new_id()
    now = now_iso()
    with get_connection() as conn:
        conn.execute(
            """INSERT INTO export_jobs
               (id, family_id, export_type, scope_id, status, created_by_user_id, created_at, updated_at)
               VALUES (?, ?, ?, ?, 'pending', ?, ?, ?)""",
            (eid, user["family_id"], body.scope_type, body.scope_id, user["id"], now, now),
        )
    background.add_task(_run_export, eid, user["family_id"], body.scope_type, body.scope_id)
    return {
        "export": {
            "id": eid,
            "scope_type": body.scope_type,
            "scope_id": body.scope_id,
            "created_at": now,
        }
    }


@router.get("/{export_id}")
def get_export(export_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM export_jobs WHERE id = ? AND family_id = ?",
            (export_id, user["family_id"]),
        ).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Export not found")
    return dict(row)


@router.get("/{export_id}/download")
def download_export(export_id: str, user: dict = Depends(get_current_user)):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM export_jobs WHERE id = ? AND family_id = ? AND status = 'completed'",
            (export_id, user["family_id"]),
        ).fetchone()
    if not row or not row["file_path"]:
        raise HTTPException(status_code=404, detail="Export not ready")
    path = Path(row["file_path"])
    if not path.exists():
        raise HTTPException(status_code=404, detail="Export file missing")
    return FileResponse(path, media_type="application/zip", filename=f"export_{export_id}.zip")


@router.post("/backup/database")
def backup_database(user: dict = Depends(get_current_user)):
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    dest = BACKUP_DIR / f"family_album_{ts}.db"
    shutil.copy2(get_db_path(), dest)
    bid = new_id()
    with get_connection() as conn:
        conn.execute(
            "INSERT INTO backup_jobs (id, job_type, status, message, created_at) VALUES (?, 'database', 'success', ?, ?)",
            (bid, str(dest), now_iso()),
        )
    return {"message": "Database backed up", "path": str(dest)}
