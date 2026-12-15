"""SMS OTP challenge-verification service supporting Fast2SMS and MSG91."""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

INDIAN_MOBILE_RE = re.compile(r"^(?:\+?91)?([6-9]\d{9})$")


def normalize_indian_mobile(raw_phone: str) -> str:
    """Validate and normalize an Indian 10-digit mobile number."""
    cleaned = re.sub(r"[\s\-()]", "", raw_phone.strip())
    match = INDIAN_MOBILE_RE.match(cleaned)
    if not match:
        raise ValueError("Please enter a valid 10-digit Indian mobile number (e.g. 9876543210 or +919876543210).")
    return match.group(1)


class OtpVerificationService:
    """Generates, dispatches, and verifies 6-digit SMS OTPs before revealing owner's phone."""

    def __init__(self, ttl_seconds: int = 300, cooldown_seconds: int = 60, max_attempts: int = 5) -> None:
        self.ttl_seconds = ttl_seconds
        self.cooldown_seconds = cooldown_seconds
        self.max_attempts = max_attempts
        self._challenges: dict[str, dict[str, Any]] = {}

    def is_configured(self) -> tuple[bool, str]:
        """Return whether owner phone and SMS provider credentials are present."""
        if not os.environ.get("SHARVESH_PHONE", "").strip():
            return False, "Owner phone (SHARVESH_PHONE) is not configured yet."
        if os.environ.get("OTP_TEST_MODE", "").lower() == "true":
            return True, "test"
        provider = os.environ.get("SMS_PROVIDER", "fast2sms").strip().lower()
        if provider == "fast2sms":
            if os.environ.get("FAST2SMS_API_KEY", "").strip():
                return True, "fast2sms"
            return False, "FAST2SMS_API_KEY is not configured yet."
        if provider == "msg91":
            if os.environ.get("MSG91_AUTHKEY", "").strip() and os.environ.get("MSG91_TEMPLATE_ID", "").strip():
                return True, "msg91"
            return False, "MSG91_AUTHKEY and MSG91_TEMPLATE_ID are not configured yet."
        return False, f"Unsupported SMS_PROVIDER: {provider}"

    def _hash_otp(self, otp: str, salt: str) -> str:
        return hashlib.sha256(f"{salt}:{otp}".encode("utf-8")).hexdigest()

    def _send_sms(self, provider: str, mobile_10: str, otp: str, visitor_name: str) -> None:
        if provider == "test":
            return
        if provider == "fast2sms":
            self._send_fast2sms(mobile_10, otp, visitor_name)
            return
        if provider == "msg91":
            self._send_msg91(mobile_10, otp)
            return
        raise RuntimeError(f"Unsupported SMS provider: {provider}")

    def _send_fast2sms(self, mobile_10: str, otp: str, visitor_name: str) -> None:
        api_key = os.environ["FAST2SMS_API_KEY"].strip()
        otp_id = os.environ.get("FAST2SMS_OTP_ID", "").strip()
        route = os.environ.get("FAST2SMS_ROUTE", "q").strip().lower()

        if otp_id:
            url = "https://www.fast2sms.com/dev/otp/send"
            payload: dict[str, Any] = {
                "mobile": mobile_10,
                "otp_id": otp_id,
                "otp": otp,
                "otp_length": 6,
                "otp_expiry": max(1, self.ttl_seconds // 60),
            }
            var_template = os.environ.get("FAST2SMS_VARS", "").strip()
            if var_template:
                payload["variables_values"] = var_template.replace("{name}", visitor_name).replace("{otp}", otp)
        elif route == "otp":
            url = "https://www.fast2sms.com/dev/bulkV2"
            payload = {
                "route": "otp",
                "variables_values": otp,
                "numbers": mobile_10,
            }
        else:
            url = "https://www.fast2sms.com/dev/bulkV2"
            payload = {
                "route": "q",
                "message": f"Your Sharvesh Portfolio verification OTP is {otp}. Valid for 5 minutes.",
                "numbers": mobile_10,
            }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "authorization": api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                if not body.get("return", True):
                    raise RuntimeError(str(body.get("message") or "Fast2SMS rejected the OTP request."))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"Fast2SMS error ({exc.code}): {err_body}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"Failed to reach Fast2SMS API: {exc}") from exc

    def _send_msg91(self, mobile_10: str, otp: str) -> None:
        authkey = os.environ["MSG91_AUTHKEY"].strip()
        template_id = os.environ["MSG91_TEMPLATE_ID"].strip()
        params = urllib.parse.urlencode(
            {
                "template_id": template_id,
                "mobile": f"91{mobile_10}",
                "otp": otp,
                "otp_length": 6,
                "otp_expiry": max(1, self.ttl_seconds // 60),
            }
        )
        url = f"https://control.msg91.com/api/v5/otp?{params}"
        req = urllib.request.Request(
            url,
            data=b"{}",
            headers={"authkey": authkey, "content-type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                if body.get("type") == "error":
                    raise RuntimeError(str(body.get("message") or "MSG91 rejected the OTP request."))
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"MSG91 error ({exc.code}): {err_body}") from exc
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise RuntimeError(f"Failed to reach MSG91 API: {exc}") from exc

    def request_otp(self, visitor_name: str, raw_phone: str) -> dict[str, Any]:
        """Validate visitor phone, enforce cooldown, dispatch SMS OTP, and return challenge metadata."""
        clean_name = visitor_name.strip()
        if len(clean_name) < 2:
            raise ValueError("Please enter your name (at least 2 characters).")

        mobile_10 = normalize_indian_mobile(raw_phone)
        configured, detail = self.is_configured()
        if not configured:
            raise LookupError(detail)

        now = time.monotonic()
        existing = self._challenges.get(mobile_10)
        if existing and (now - existing["sent_at"]) < self.cooldown_seconds:
            wait_sec = int(self.cooldown_seconds - (now - existing["sent_at"])) + 1
            raise ValueError(f"OTP already sent. Please wait {wait_sec}s before requesting another code.")

        otp = f"{secrets.randbelow(1_000_000):06d}"
        salt = secrets.token_hex(8)
        self._send_sms(detail, mobile_10, otp, clean_name)

        self._challenges[mobile_10] = {
            "name": clean_name,
            "salt": salt,
            "otp_hash": self._hash_otp(otp, salt),
            "sent_at": now,
            "expires_at": now + self.ttl_seconds,
            "attempts": 0,
        }

        result: dict[str, Any] = {
            "status": "otp_sent",
            "masked_phone": f"+91 ******{mobile_10[-4:]}",
            "expires_in_seconds": self.ttl_seconds,
        }
        if detail == "test":
            result["test_otp"] = otp
        return result

    def verify_otp(self, raw_phone: str, otp_code: str) -> dict[str, str]:
        """Verify the 6-digit OTP and return verified visitor info plus Sharvesh's phone."""
        mobile_10 = normalize_indian_mobile(raw_phone)
        clean_otp = otp_code.strip()
        if not re.fullmatch(r"\d{6}", clean_otp):
            raise ValueError("Please enter the 6-digit numeric OTP.")

        challenge = self._challenges.get(mobile_10)
        if not challenge:
            raise ValueError("No active OTP request found for this number. Request a new OTP first.")

        now = time.monotonic()
        if now > challenge["expires_at"]:
            self._challenges.pop(mobile_10, None)
            raise ValueError("OTP expired. Please request a new OTP.")

        if challenge["attempts"] >= self.max_attempts:
            self._challenges.pop(mobile_10, None)
            raise ValueError("Too many incorrect attempts. Please request a new OTP.")

        challenge["attempts"] += 1
        expected = challenge["otp_hash"]
        actual = self._hash_otp(clean_otp, challenge["salt"])
        if not secrets.compare_digest(expected, actual):
            remaining = self.max_attempts - challenge["attempts"]
            raise ValueError(f"Incorrect OTP. {remaining} attempt(s) remaining.")

        visitor_name = challenge["name"]
        self._challenges.pop(mobile_10, None)
        owner_phone = os.environ.get("SHARVESH_PHONE", "").strip()
        if not owner_phone:
            raise LookupError("Owner phone (SHARVESH_PHONE) is not configured yet.")

        return {
            "visitor_name": visitor_name,
            "visitor_phone": f"+91{mobile_10}",
            "sharvesh_phone": owner_phone,
        }
