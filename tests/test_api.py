"""Automated tests for the Sharvesh portfolio Python API and frontend serving."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

from app.github_sync import GitHubSync
from app.server import create_handler
from app.storage import PortfolioStorage


class FakeGitHubSync(GitHubSync):
    """Deterministic stub for offline unit testing."""

    def fetch_repos(self, force_refresh: bool = False) -> dict:
        return {
            "username": self.username,
            "synced": True,
            "count": 1,
            "repos": [
                {
                    "id": "gh-demo",
                    "title": "demo-ai-project",
                    "category": "Python",
                    "status": "GitHub Live",
                    "featured": True,
                    "summary": "Demo repo for test.",
                    "stack": ["Python"],
                    "url": "https://github.com/shrapple-siva/demo-ai-project",
                    "source": "github",
                }
            ],
        }


class PortfolioApiTests(unittest.TestCase):
    """End-to-end HTTP tests against a temporary copy of data/."""

    def setUp(self) -> None:
        self.temp_dir = Path(tempfile.mkdtemp())
        src_data = Path(__file__).resolve().parent.parent / "data"
        self.data_dir = self.temp_dir / "data"
        shutil.copytree(src_data, self.data_dir)
        db_file = self.data_dir / "portfolio.db"
        if db_file.exists():
            db_file.unlink()

        storage = PortfolioStorage(self.data_dir)
        github = FakeGitHubSync("shrapple-siva")
        handler = create_handler(storage, github)
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def _request(self, path: str, method: str = "GET", body: dict | None = None) -> tuple[int, str]:
        data = json.dumps(body).encode("utf-8") if body is not None else None
        headers = {"Content-Type": "application/json"} if body is not None else {}
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                return resp.status, resp.read().decode("utf-8")
        except urllib.error.HTTPError as err:
            try:
                return err.code, err.read().decode("utf-8")
            finally:
                err.close()

    def test_health_and_profile_endpoints(self) -> None:
        status, raw = self._request("/api/health")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["status"], "ok")

        status, raw = self._request("/api/profile")
        self.assertEqual(status, 200)
        profile = json.loads(raw)
        self.assertEqual(profile["name"], "Sharvesh Sivakumar")
        self.assertAlmostEqual(profile["cgpa"], 8.714)

    def test_academics_endpoint_matches_transcripts(self) -> None:
        status, raw = self._request("/api/academics")
        self.assertEqual(status, 200)
        data = json.loads(raw)
        self.assertEqual(data["credits_completed"], 49)
        self.assertEqual(len(data["semesters"]), 2)
        self.assertAlmostEqual(data["semesters"][0]["sgpa"], 8.88)
        self.assertAlmostEqual(data["semesters"][1]["sgpa"], 8.542)

    def test_projects_and_contact_persistence(self) -> None:
        status, raw = self._request("/api/projects")
        self.assertEqual(status, 200)
        projects_payload = json.loads(raw)
        self.assertTrue(projects_payload["github_synced"])
        self.assertGreaterEqual(projects_payload["count"], 5)

        bad_status, _ = self._request(
            "/api/contact",
            method="POST",
            body={"name": "A", "email": "bad", "subject": "Hi", "message": "hey"},
        )
        self.assertEqual(bad_status, 400)

        ok_status, ok_raw = self._request(
            "/api/contact",
            method="POST",
            body={
                "name": "Recruiter",
                "email": "recruiter@example.com",
                "subject": "Internship",
                "message": "Loved your AI & ML portfolio!",
            },
        )
        self.assertEqual(ok_status, 201)
        self.assertEqual(json.loads(ok_raw)["status"], "received")

        msg_status, msg_raw = self._request("/api/messages")
        self.assertEqual(msg_status, 200)
        self.assertEqual(len(json.loads(msg_raw)["messages"]), 1)

    def test_analytics_resume_metrics_and_ask_endpoints(self) -> None:
        status, raw = self._request("/api/analytics")
        self.assertEqual(status, 200)
        analytics = json.loads(raw)
        self.assertEqual(analytics["total_credits"], 49)
        self.assertEqual(analytics["total_weighted_points"], 427)
        self.assertEqual(analytics["o_grades"], 2)
        self.assertAlmostEqual(analytics["cgpa"], 8.714)

        status, raw = self._request("/api/experience")
        self.assertEqual(status, 200)
        exp = json.loads(raw)
        self.assertEqual(len(exp["internships"]), 3)
        self.assertEqual(exp["internships"][0]["organization"], "The Entrepreneurship Network (TEN)")
        self.assertEqual(exp["internships"][0]["details"]["Employee ID"], "TEN/AI/17272002")

        status, raw = self._request("/api/resume.json")
        self.assertEqual(status, 200)
        resume = json.loads(raw)
        self.assertEqual(resume["basics"]["name"], "Sharvesh Sivakumar")
        self.assertEqual(resume["basics"]["email"], "25am1104@stjosephstechnology.ac.in")
        self.assertEqual(len(resume["work"]), 3)

        status, raw = self._request("/api/metrics")
        self.assertEqual(status, 200)
        metrics = json.loads(raw)
        self.assertGreaterEqual(metrics["api_requests"], 4)

        status, raw = self._request(
            "/api/ask",
            method="POST",
            body={"question": "What internships has Sharvesh done?"},
        )
        self.assertEqual(status, 200)
        ask_data = json.loads(raw)
        self.assertEqual(ask_data["topic"], "Internships & Experience")
        self.assertIn("The Entrepreneurship Network", ask_data["answer"])

        status, raw = self._request(
            "/api/chat",
            method="POST",
            body={"message": "I want to download his resume"},
        )
        self.assertEqual(status, 200)
        chat_data = json.loads(raw)
        self.assertEqual(chat_data["bot"], "Shrapple2.0")
        self.assertTrue(len(chat_data["actions"]) >= 2)
        self.assertEqual(chat_data["actions"][0]["type"], "url")

    def test_otp_phone_exchange_flow(self) -> None:
        os.environ["SHARVESH_PHONE"] = "+91 9000012345"
        os.environ["OTP_TEST_MODE"] = "true"
        try:
            status, raw = self._request("/api/phone/status")
            self.assertEqual(status, 200)
            self.assertTrue(json.loads(raw)["enabled"])

            bad_num_status, _ = self._request(
                "/api/phone/request-otp",
                method="POST",
                body={"name": "Recruiter", "phone": "12345"},
            )
            self.assertEqual(bad_num_status, 400)

            req_status, req_raw = self._request(
                "/api/phone/request-otp",
                method="POST",
                body={"name": "Recruiter", "phone": "9876543210"},
            )
            self.assertEqual(req_status, 200)
            req_data = json.loads(req_raw)
            self.assertEqual(req_data["status"], "otp_sent")
            otp_code = req_data["test_otp"]

            wrong_status, _ = self._request(
                "/api/phone/verify-otp",
                method="POST",
                body={"phone": "9876543210", "otp": "000000" if otp_code != "000000" else "111111"},
            )
            self.assertEqual(wrong_status, 400)

            ok_status, ok_raw = self._request(
                "/api/phone/verify-otp",
                method="POST",
                body={"phone": "+919876543210", "otp": otp_code},
            )
            self.assertEqual(ok_status, 200)
            ok_data = json.loads(ok_raw)
            self.assertEqual(ok_data["status"], "verified")
            self.assertEqual(ok_data["sharvesh_phone"], "+91 9000012345")

            msg_status, msg_raw = self._request("/api/messages")
            self.assertEqual(msg_status, 200)
            self.assertEqual(len(json.loads(msg_raw)["verified_contacts"]), 1)

            chat_status, chat_raw = self._request(
                "/api/chat",
                method="POST",
                body={"message": "Give me his phone number"},
            )
            self.assertEqual(chat_status, 200)
            self.assertEqual(json.loads(chat_raw)["topic"], "OTP Phone Exchange")
        finally:
            os.environ.pop("SHARVESH_PHONE", None)
            os.environ.pop("OTP_TEST_MODE", None)

    def test_static_homepage_serves_html(self) -> None:
        status, html = self._request("/")
        self.assertEqual(status, 200)
        self.assertIn("sharvesh", html)
        self.assertIn("/app.js", html)


if __name__ == "__main__":
    unittest.main()
