import hashlib
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional

from config import DB_PATH, DEFAULT_LOOKBACK_DAYS


def url_hash(canonical_url: str) -> str:
    return hashlib.sha256(canonical_url.encode("utf-8")).hexdigest()[:24]


def get_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS meta (
            key TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS items (
            url_hash TEXT PRIMARY KEY,
            origin TEXT NOT NULL CHECK (origin IN ('auto', 'manual')),
            source TEXT NOT NULL,
            title TEXT NOT NULL,
            url TEXT NOT NULL,
            excerpt TEXT NOT NULL DEFAULT '',
            published_at TEXT NOT NULL DEFAULT '',
            fetched_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS summaries (
            url_hash TEXT PRIMARY KEY REFERENCES items(url_hash) ON DELETE CASCADE,
            pillar TEXT NOT NULL,
            region TEXT NOT NULL,
            summary TEXT NOT NULL,
            why_it_matters TEXT NOT NULL,
            score INTEGER NOT NULL,
            model TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_summaries_filters
            ON summaries(pillar, region, score DESC);
        """
    )
    conn.commit()


def get_last_run(conn: sqlite3.Connection) -> datetime:
    row = conn.execute("SELECT value FROM meta WHERE key = 'last_run'").fetchone()
    if row:
        return datetime.fromisoformat(row["value"])
    return datetime.now(timezone.utc) - timedelta(days=DEFAULT_LOOKBACK_DAYS)


def set_last_run(conn: sqlite3.Connection, dt: datetime) -> None:
    conn.execute(
        "INSERT INTO meta (key, value) VALUES ('last_run', ?) "
        "ON CONFLICT(key) DO UPDATE SET value = excluded.value",
        (dt.isoformat(),),
    )
    conn.commit()


def item_exists(conn: sqlite3.Connection, u_hash: str) -> bool:
    row = conn.execute("SELECT 1 FROM items WHERE url_hash = ?", (u_hash,)).fetchone()
    return row is not None


def summary_exists(conn: sqlite3.Connection, u_hash: str) -> bool:
    row = conn.execute("SELECT 1 FROM summaries WHERE url_hash = ?", (u_hash,)).fetchone()
    return row is not None


def insert_item(
    conn: sqlite3.Connection,
    *,
    u_hash: str,
    origin: str,
    source: str,
    title: str,
    url: str,
    excerpt: str,
    published_at: str,
    fetched_at: str,
) -> bool:
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO items
            (url_hash, origin, source, title, url, excerpt, published_at, fetched_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (u_hash, origin, source, title, url, excerpt, published_at, fetched_at),
    )
    return cur.rowcount > 0


def insert_summary(
    conn: sqlite3.Connection,
    *,
    u_hash: str,
    pillar: str,
    region: str,
    summary: str,
    why_it_matters: str,
    score: int,
    model: str,
    created_at: str,
) -> None:
    conn.execute(
        """
        INSERT OR IGNORE INTO summaries
            (url_hash, pillar, region, summary, why_it_matters, score, model, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (u_hash, pillar, region, summary, why_it_matters, score, model, created_at),
    )


def get_unsummarized_items(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT i.*
        FROM items i
        LEFT JOIN summaries s ON i.url_hash = s.url_hash
        WHERE s.url_hash IS NULL
        ORDER BY CASE i.origin WHEN 'manual' THEN 0 ELSE 1 END, i.fetched_at DESC
        """
    ).fetchall()


def fetch_briefing_rows(
    conn: sqlite3.Connection,
    *,
    pillar: Optional[str] = None,
    region: Optional[str] = None,
    min_score: int = 0,
    limit: int = 200,
) -> list[sqlite3.Row]:
    clauses = ["s.score >= ?"]
    params: list[object] = [min_score]

    if pillar:
        clauses.append("s.pillar = ?")
        params.append(pillar)
    if region:
        clauses.append("s.region = ?")
        params.append(region)

    params.append(limit)
    sql = f"""
        SELECT
            i.url_hash,
            i.origin,
            i.source,
            i.title,
            i.url,
            i.published_at,
            i.fetched_at,
            s.pillar,
            s.region,
            s.summary,
            s.why_it_matters,
            s.score,
            s.model
        FROM items i
        JOIN summaries s ON i.url_hash = s.url_hash
        WHERE {' AND '.join(clauses)}
        ORDER BY s.score DESC, i.fetched_at DESC
        LIMIT ?
    """
    return conn.execute(sql, params).fetchall()