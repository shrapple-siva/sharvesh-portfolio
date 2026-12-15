"""Data loaders and SQLite storage for the portfolio API."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class PortfolioStorage:
    """Manages profile/project JSON data and SQLite contact message persistence."""

    def __init__(self, data_dir: Path, db_path: Path | None = None) -> None:
        self.data_dir = data_dir
        self.profile_path = data_dir / "profile.json"
        self.projects_path = data_dir / "projects.json"
        self.db_path = db_path or (data_dir / "portfolio.db")
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    email TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS verified_contacts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    phone TEXT NOT NULL,
                    verified_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def get_profile(self) -> dict[str, Any]:
        """Return the full portfolio profile JSON."""
        return json.loads(self.profile_path.read_text(encoding="utf-8"))

    def get_projects(self, category: str | None = None) -> list[dict[str, Any]]:
        """Return curated and imported projects, optionally filtered by category."""
        projects: list[dict[str, Any]] = json.loads(
            self.projects_path.read_text(encoding="utf-8")
        )
        if category and category.lower() != "all":
            target = category.strip().lower()
            projects = [
                p for p in projects if str(p.get("category", "")).lower() == target
            ]
        return projects

    def add_project(self, payload: dict[str, Any]) -> dict[str, Any]:
        """Validate and append a new project to projects.json."""
        title = str(payload.get("title", "")).strip()
        summary = str(payload.get("summary", "")).strip()
        if not title or not summary:
            raise ValueError("Both 'title' and 'summary' are required.")

        raw_stack = payload.get("stack", [])
        if isinstance(raw_stack, str):
            stack = [s.strip() for s in raw_stack.split(",") if s.strip()]
        elif isinstance(raw_stack, list):
            stack = [str(s).strip() for s in raw_stack if str(s).strip()]
        else:
            stack = []

        slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in title).strip("-")
        project = {
            "id": str(payload.get("id") or slug or f"project-{int(datetime.now().timestamp())}"),
            "title": title,
            "category": str(payload.get("category") or "AI & Engineering").strip(),
            "status": str(payload.get("status") or "Shipped").strip(),
            "featured": bool(payload.get("featured", True)),
            "summary": summary,
            "stack": stack,
            "url": str(payload.get("url", "")).strip(),
            "source": str(payload.get("source") or "custom").strip(),
        }

        projects = self.get_projects()
        projects.insert(0, project)
        self.projects_path.write_text(
            json.dumps(projects, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        return project

    def save_message(
        self, name: str, email: str, subject: str, message: str
    ) -> dict[str, Any]:
        """Validate and persist an incoming contact form message in SQLite."""
        clean_name = name.strip()
        clean_email = email.strip()
        clean_subject = subject.strip() or "Portfolio Inquiry"
        clean_message = message.strip()

        if len(clean_name) < 2:
            raise ValueError("Please enter your name (at least 2 characters).")
        if "@" not in clean_email or "." not in clean_email.split("@")[-1]:
            raise ValueError("Please enter a valid email address.")
        if len(clean_message) < 5:
            raise ValueError("Please enter a message (at least 5 characters).")

        created_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO messages (name, email, subject, message, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (clean_name, clean_email, clean_subject, clean_message, created_at),
            )
            conn.commit()
            row_id = cursor.lastrowid

        return {
            "id": row_id,
            "name": clean_name,
            "email": clean_email,
            "subject": clean_subject,
            "message": clean_message,
            "created_at": created_at,
        }

    def list_messages(self, limit: int = 50) -> list[dict[str, Any]]:
        """Return recent contact form submissions."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, email, subject, message, created_at
                FROM messages
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]

    def save_verified_contact(self, name: str, phone: str) -> dict[str, Any]:
        """Persist an OTP-verified visitor phone contact in SQLite."""
        verified_at = datetime.now(timezone.utc).isoformat()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO verified_contacts (name, phone, verified_at)
                VALUES (?, ?, ?)
                """,
                (name, phone, verified_at),
            )
            conn.commit()
            row_id = cursor.lastrowid
        return {"id": row_id, "name": name, "phone": phone, "verified_at": verified_at}

    def list_verified_contacts(self, limit: int = 50) -> list[dict[str, Any]]:
        """Return recent OTP-verified visitor phone requests."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT id, name, phone, verified_at
                FROM verified_contacts
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [dict(row) for row in rows]
