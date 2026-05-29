import os
import sqlite3
from contextlib import contextmanager
from pathlib import Path

from app.config import DATABASE_PATH as DEFAULT_DB_PATH


def get_db_path() -> str:
    db_path = os.getenv("DATABASE_PATH", DEFAULT_DB_PATH)
    Path(db_path).parent.mkdir(parents=True, exist_ok=True)
    return db_path


@contextmanager
def get_connection():
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    with get_connection() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS families (
          id TEXT PRIMARY KEY,
          name TEXT NOT NULL,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS users (
          id TEXT PRIMARY KEY,
          family_id TEXT NOT NULL,
          username TEXT NOT NULL UNIQUE,
          display_name TEXT NOT NULL,
          password_hash TEXT NOT NULL,
          role TEXT NOT NULL CHECK(role IN ('admin','family_admin','member')),
          is_active INTEGER NOT NULL DEFAULT 1,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL,
          FOREIGN KEY(family_id) REFERENCES families(id)
        );

        CREATE TABLE IF NOT EXISTS child_profiles (
          id TEXT PRIMARY KEY,
          family_id TEXT NOT NULL,
          name TEXT NOT NULL,
          birthday TEXT,
          avatar_asset_id TEXT,
          sort_order INTEGER NOT NULL DEFAULT 0,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL,
          FOREIGN KEY(family_id) REFERENCES families(id)
        );

        CREATE TABLE IF NOT EXISTS media_assets (
          id TEXT PRIMARY KEY,
          family_id TEXT NOT NULL,
          uploader_user_id TEXT NOT NULL,
          child_id TEXT,
          media_type TEXT NOT NULL CHECK(media_type IN ('photo','video')),
          original_filename TEXT NOT NULL,
          stored_path TEXT NOT NULL,
          thumbnail_path TEXT,
          mime_type TEXT,
          file_size INTEGER NOT NULL,
          sha256 TEXT NOT NULL,
          width INTEGER,
          height INTEGER,
          duration_seconds REAL,
          captured_at TEXT,
          captured_at_source TEXT NOT NULL DEFAULT 'upload_time',
          gps_lat REAL,
          gps_lng REAL,
          device_make TEXT,
          device_model TEXT,
          note TEXT,
          is_favorite INTEGER NOT NULL DEFAULT 0,
          is_deleted INTEGER NOT NULL DEFAULT 0,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL,
          FOREIGN KEY(family_id) REFERENCES families(id),
          FOREIGN KEY(uploader_user_id) REFERENCES users(id),
          FOREIGN KEY(child_id) REFERENCES child_profiles(id)
        );

        CREATE INDEX IF NOT EXISTS idx_media_family_captured
          ON media_assets(family_id, captured_at);
        CREATE INDEX IF NOT EXISTS idx_media_family_child
          ON media_assets(family_id, child_id, captured_at);
        CREATE UNIQUE INDEX IF NOT EXISTS idx_media_family_sha
          ON media_assets(family_id, sha256);

        CREATE TABLE IF NOT EXISTS albums (
          id TEXT PRIMARY KEY,
          family_id TEXT NOT NULL,
          title TEXT NOT NULL,
          description TEXT,
          created_by_user_id TEXT NOT NULL,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS album_assets (
          album_id TEXT NOT NULL,
          asset_id TEXT NOT NULL,
          sort_order INTEGER NOT NULL DEFAULT 0,
          added_at TEXT NOT NULL,
          PRIMARY KEY(album_id, asset_id)
        );

        CREATE TABLE IF NOT EXISTS events (
          id TEXT PRIMARY KEY,
          family_id TEXT NOT NULL,
          title TEXT NOT NULL,
          description TEXT,
          location_name TEXT,
          starts_at TEXT,
          ends_at TEXT,
          created_by_user_id TEXT NOT NULL,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS event_assets (
          event_id TEXT NOT NULL,
          asset_id TEXT NOT NULL,
          sort_order INTEGER NOT NULL DEFAULT 0,
          added_at TEXT NOT NULL,
          PRIMARY KEY(event_id, asset_id)
        );

        CREATE TABLE IF NOT EXISTS tags (
          id TEXT PRIMARY KEY,
          family_id TEXT NOT NULL,
          name TEXT NOT NULL,
          color TEXT,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL,
          UNIQUE(family_id, name)
        );

        CREATE TABLE IF NOT EXISTS asset_tags (
          asset_id TEXT NOT NULL,
          tag_id TEXT NOT NULL,
          added_at TEXT NOT NULL,
          PRIMARY KEY(asset_id, tag_id)
        );

        CREATE TABLE IF NOT EXISTS share_links (
          id TEXT PRIMARY KEY,
          family_id TEXT NOT NULL,
          scope_type TEXT NOT NULL CHECK(scope_type IN ('album','event','asset')),
          scope_id TEXT NOT NULL,
          token_hash TEXT NOT NULL,
          expires_at TEXT,
          is_active INTEGER NOT NULL DEFAULT 1,
          created_by_user_id TEXT NOT NULL,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS export_jobs (
          id TEXT PRIMARY KEY,
          family_id TEXT NOT NULL,
          export_type TEXT NOT NULL,
          scope_id TEXT,
          status TEXT NOT NULL DEFAULT 'pending',
          file_path TEXT,
          error_message TEXT,
          created_by_user_id TEXT NOT NULL,
          created_at TEXT NOT NULL,
          updated_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS backup_jobs (
          id TEXT PRIMARY KEY,
          job_type TEXT NOT NULL,
          status TEXT NOT NULL,
          message TEXT,
          created_at TEXT NOT NULL
        );
        """)
