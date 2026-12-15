"""Zero-dependency Python HTTP server powering Sharvesh's portfolio and JSON API."""

from __future__ import annotations

import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from app.analytics import build_json_resume, compute_academic_analytics
from app.assistant import answer_portfolio_question
from app.github_sync import GitHubSync
from app.storage import PortfolioStorage

ROOT_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = ROOT_DIR / "static"
DATA_DIR = ROOT_DIR / "data"


def _forward_to_google_form(submission: dict[str, Any]) -> bool:
    """Optionally forward recipient info to a configured Google Form formResponse endpoint."""
    action_url = os.environ.get("GOOGLE_FORM_ACTION_URL", "").strip()
    if not action_url:
        return False

    field_map = {
        os.environ.get("GFORM_ENTRY_NAME", "").strip(): submission.get("name", ""),
        os.environ.get("GFORM_ENTRY_EMAIL", "").strip(): submission.get("email", ""),
        os.environ.get("GFORM_ENTRY_PHONE", "").strip(): submission.get("phone", ""),
        os.environ.get("GFORM_ENTRY_SUBJECT", "").strip(): submission.get("subject", ""),
        os.environ.get("GFORM_ENTRY_MESSAGE", "").strip(): submission.get("message", ""),
    }
    encoded_fields = {k: str(v) for k, v in field_map.items() if k}
    if not encoded_fields:
        return False

    req = urllib.request.Request(
        action_url,
        data=urllib.parse.urlencode(encoded_fields).encode("utf-8"),
        headers={"Content-Type": "application/x-www-form-urlencoded"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=6):
            return True
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError):
        return False


def create_handler(
    storage: PortfolioStorage,
    github_sync: GitHubSync,
) -> type[BaseHTTPRequestHandler]:
    """Build a request handler class bound to storage and GitHub sync instances."""
    started_at = time.monotonic()
    metrics = {"api_requests": 0}

    class PortfolioHandler(BaseHTTPRequestHandler):
        server_version = "SharveshPortfolioAPI/2.0"

        def log_message(self, format: str, *args: Any) -> None:
            sys.stdout.write(f"[api] {self.address_string()} - {format % args}\n")
            sys.stdout.flush()

        def _send_json(self, status: int, payload: Any) -> None:
            body = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Admin-Key")
            self.end_headers()
            self.wfile.write(body)

        def _read_json_body(self) -> dict[str, Any]:
            length = int(self.headers.get("Content-Length", "0"))
            if length <= 0 or length > 1_000_000:
                raise ValueError("Invalid request body size.")
            raw = self.rfile.read(length)
            data = json.loads(raw.decode("utf-8"))
            if not isinstance(data, dict):
                raise ValueError("Expected a JSON object.")
            return data

        def _is_admin_authorized(self) -> bool:
            configured_key = os.environ.get("PORTFOLIO_ADMIN_KEY", "").strip()
            provided_key = self.headers.get("X-Admin-Key", "").strip()
            if configured_key:
                return provided_key == configured_key
            return self.client_address[0] in {"127.0.0.1", "::1"}

        def do_OPTIONS(self) -> None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Admin-Key")
            self.end_headers()

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            query = parse_qs(parsed.query)
            if path.startswith("/api/"):
                metrics["api_requests"] += 1

            if path == "/api/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "ok",
                        "service": "sharvesh-portfolio-api",
                        "python": sys.version.split()[0],
                        "uptime_seconds": round(time.monotonic() - started_at, 1),
                        "endpoints": [
                            "/api/health",
                            "/api/profile",
                            "/api/experience",
                            "/api/academics",
                            "/api/analytics",
                            "/api/skills",
                            "/api/projects",
                            "/api/github",
                            "/api/resume.json",
                            "/api/metrics",
                            "/api/chat",
                            "/api/ask",
                            "/api/contact",
                        ],
                    },
                )
                return

            if path == "/api/experience":
                profile = storage.get_profile()
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "internships": profile.get("internships", []),
                        "certifications": profile.get("certifications", []),
                    },
                )
                return

            if path == "/api/analytics":
                profile = storage.get_profile()
                self._send_json(HTTPStatus.OK, compute_academic_analytics(profile))
                return

            if path == "/api/metrics":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "uptime_seconds": round(time.monotonic() - started_at, 1),
                        "api_requests": metrics["api_requests"],
                        "messages_stored": len(storage.list_messages(limit=500)),
                        "projects_curated": len(storage.get_projects()),
                    },
                )
                return

            if path == "/api/resume.json":
                profile = storage.get_profile()
                projects = storage.get_projects()
                resume = build_json_resume(profile, projects)
                body = json.dumps(resume, indent=2, ensure_ascii=False).encode("utf-8")
                self.send_response(HTTPStatus.OK)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                if query.get("download", ["false"])[0].lower() == "true":
                    self.send_header(
                        "Content-Disposition",
                        'attachment; filename="sharvesh-sivakumar-resume.json"',
                    )
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                self.wfile.write(body)
                return

            if path == "/api/profile":
                profile = storage.get_profile()
                google_form_url = os.environ.get("GOOGLE_FORM_VIEW_URL", "").strip()
                if google_form_url:
                    profile.setdefault("links", {})["google_form"] = google_form_url
                self._send_json(HTTPStatus.OK, profile)
                return

            if path == "/api/academics":
                profile = storage.get_profile()
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "institution": profile["institution"],
                        "degree": profile["degree"],
                        "cgpa": profile["cgpa"],
                        "credits_completed": profile["credits_completed"],
                        "semesters": profile["academics"],
                    },
                )
                return

            if path == "/api/skills":
                profile = storage.get_profile()
                self._send_json(HTTPStatus.OK, {"skills": profile["skills"]})
                return

            if path == "/api/github":
                force = query.get("refresh", ["false"])[0].lower() == "true"
                self._send_json(HTTPStatus.OK, github_sync.fetch_repos(force_refresh=force))
                return

            if path == "/api/projects":
                category = query.get("category", ["all"])[0]
                include_github = query.get("include_github", ["true"])[0].lower() == "true"
                projects = storage.get_projects(category=category)
                github_data = github_sync.fetch_repos() if include_github else {"repos": [], "synced": False}
                gh_repos = github_data.get("repos", [])
                if category.lower() != "all":
                    gh_repos = [
                        r for r in gh_repos if str(r.get("category", "")).lower() == category.lower()
                    ]
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "count": len(projects) + len(gh_repos),
                        "github_synced": github_data.get("synced", False),
                        "projects": projects + gh_repos,
                    },
                )
                return

            if path == "/api/messages":
                if not self._is_admin_authorized():
                    self._send_json(
                        HTTPStatus.UNAUTHORIZED,
                        {"error": "Admin key required to read messages."},
                    )
                    return
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "messages": storage.list_messages(),
                    },
                )
                return

            if path.startswith("/api/"):
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint: {path}"})
                return

            self._serve_static(path)

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path
            if path.startswith("/api/"):
                metrics["api_requests"] += 1

            if path in {"/api/ask", "/api/chat"}:
                try:
                    data = self._read_json_body()
                    profile = storage.get_profile()
                    projects = storage.get_projects()
                    analytics = compute_academic_analytics(profile)
                    prompt = str(data.get("message") or data.get("question") or "")
                    result = answer_portfolio_question(
                        prompt,
                        profile,
                        projects,
                        analytics,
                    )
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/contact":
                try:
                    data = self._read_json_body()
                    saved = storage.save_message(
                        name=str(data.get("name", "")),
                        email=str(data.get("email", "")),
                        phone=str(data.get("phone", "")),
                        subject=str(data.get("subject", "")),
                        message=str(data.get("message", "")),
                    )
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                forwarded = _forward_to_google_form(saved)
                self._send_json(
                    HTTPStatus.CREATED,
                    {
                        "status": "received",
                        "google_form_synced": forwarded,
                        "message": "Thanks for reaching out! Your contact info has been saved.",
                        "submission": saved,
                    },
                )
                return

            if path == "/api/projects":
                if not self._is_admin_authorized():
                    self._send_json(
                        HTTPStatus.UNAUTHORIZED,
                        {"error": "Admin key required to add projects."},
                    )
                    return
                try:
                    data = self._read_json_body()
                    created = storage.add_project(data)
                except ValueError as exc:
                    self._send_json(HTTPStatus.BAD_REQUEST, {"error": str(exc)})
                    return
                self._send_json(HTTPStatus.CREATED, {"project": created})
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": f"Unknown endpoint: {path}"})

        def _serve_static(self, url_path: str) -> None:
            rel_path = "index.html" if url_path in {"/", ""} else url_path.lstrip("/")
            candidate = (STATIC_DIR / rel_path).resolve()
            static_root = STATIC_DIR.resolve()
            if not candidate.is_relative_to(static_root) or not candidate.is_file():
                if "." in Path(rel_path).name:
                    self.send_error(HTTPStatus.NOT_FOUND, "File not found")
                    return
                candidate = static_root / "index.html"

            mime_type, _ = mimetypes.guess_type(str(candidate))
            content = candidate.read_bytes()
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", f"{mime_type or 'application/octet-stream'}; charset=utf-8")
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)

    return PortfolioHandler


def run_server(host: str = "0.0.0.0", port: int | None = None) -> None:
    """Start the HTTP server."""
    resolved_port = port or int(os.environ.get("PORT", "8000"))
    storage = PortfolioStorage(DATA_DIR)
    profile = storage.get_profile()
    github_sync = GitHubSync(username=profile.get("handle", "shrapple-siva"))
    handler = create_handler(storage, github_sync)
    server = ThreadingHTTPServer((host, resolved_port), handler)
    print(f"Serving Sharvesh Portfolio & Python API at http://localhost:{resolved_port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server.")
    finally:
        server.server_close()


if __name__ == "__main__":
    run_server()
