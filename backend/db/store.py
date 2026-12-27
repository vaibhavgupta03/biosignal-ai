"""Lightweight SQLite store for analysis history and report retrieval."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from ..config import DB_PATH


class AnalysisStore:
    """Stores full analysis JSON payloads plus indexed summary columns in SQLite."""

    def __init__(self, db_path: Path | None = None) -> None:
        self.db_path = Path(db_path or DB_PATH)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS analyses (
                    id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    filename TEXT NOT NULL,
                    lead_name TEXT NOT NULL,
                    fs REAL NOT NULL,
                    duration_s REAL NOT NULL,
                    mean_hr_bpm REAL,
                    sqi_score REAL NOT NULL,
                    sqi_grade TEXT NOT NULL,
                    primary_code TEXT NOT NULL,
                    primary_label TEXT NOT NULL,
                    payload_json TEXT NOT NULL
                )
                """
            )
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_analyses_created_at ON analyses (created_at DESC)"
            )
            conn.commit()

    def save(self, analysis: dict[str, Any]) -> None:
        meta = analysis["metadata"]
        hrv = analysis["hrv"]
        sqi = analysis["sqi"]
        scr = analysis["screening"]
        with self._connect() as conn:
            conn.execute(
                """
                INSERT OR REPLACE INTO analyses (
                    id, created_at, filename, lead_name, fs, duration_s,
                    mean_hr_bpm, sqi_score, sqi_grade, primary_code, primary_label, payload_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    analysis["id"],
                    analysis["created_at"],
                    meta["filename"],
                    meta["lead_name"],
                    meta["fs"],
                    meta["duration_s"],
                    hrv["mean_hr_bpm"],
                    sqi["overall_score"],
                    sqi["grade"],
                    scr["primary_code"],
                    scr["primary_label"],
                    json.dumps(analysis),
                ),
            )
            conn.commit()

    def list_summaries(self, limit: int = 50) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, created_at, filename, lead_name, fs, duration_s,
                       mean_hr_bpm, sqi_score, sqi_grade, primary_code, primary_label
                FROM analyses
                ORDER BY created_at DESC
                LIMIT ?
                """,
                (int(limit),),
            ).fetchall()
        return [dict(r) for r in rows]

    def get(self, analysis_id: str) -> dict[str, Any] | None:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT payload_json FROM analyses WHERE id = ?",
                (analysis_id,),
            ).fetchone()
        if row is None:
            return None
        return json.loads(row["payload_json"])

    def delete(self, analysis_id: str) -> bool:
        with self._connect() as conn:
            cur = conn.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,))
            conn.commit()
        return cur.rowcount > 0


store = AnalysisStore()
