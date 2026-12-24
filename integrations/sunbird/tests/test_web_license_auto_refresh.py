import base64
import json
import os
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

import requests
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from flask import Flask

from backend_app.licensing.routes import create_license_blueprint
from backend_app.licensing.service import LicenseRegistry, LicenseValidationError
from backend_app.licensing.web import WebLicenseService


class _FakeResponse:
    def __init__(self, status_code=200, body=None):
        self.status_code = status_code
        self.ok = 200 <= status_code < 300
        self._body = body

    def json(self):
        if isinstance(self._body, Exception):
            raise self._body
        return self._body


class WebLicenseAutoRefreshTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.base_dir = Path(self.tmp.name)
        self.private_key = Ed25519PrivateKey.generate()
        public_raw = self.private_key.public_key().public_bytes(
            serialization.Encoding.Raw,
            serialization.PublicFormat.Raw,
        )
        self.key_env = {
            "SAU_LICENSE_PUBLIC_KEYS_JSON": json.dumps(
                {"test-key": base64.b64encode(public_raw).decode("ascii")}
            )
        }
        self.env_patch = patch.dict(os.environ, self.key_env)
        self.env_patch.start()
        self.registry = LicenseRegistry()
        self.serializer = SimpleNamespace(dumps=lambda user: f"tok:{user['id']}")

    def tearDown(self):
        self.env_patch.stop()
        self.tmp.cleanup()

    def _sign_license(
        self,
        device_id,
        *,
        expires_delta_days=30,
        offline_delta_days=7,
        refresh_after_hours=24,
        credential_id=9,
    ):
        now = datetime.now(timezone.utc)
        payload = {
            "licenseId": f"lic_{credential_id}",
            "credentialId": credential_id,
            "deviceId": device_id,
            "plan": "pro",
            "issuedAt": now.isoformat(),
            "expiresAt": (now + timedelta(days=expires_delta_days)).isoformat(),
            "refreshAfter": (now + timedelta(hours=refresh_after_hours)).isoformat(),
            "offlineGraceUntil": (now + timedelta(days=offline_delta_days)).isoformat(),
            "entitlements": {"aiAnalysis": True, "scriptStudio": True},
        }
        canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
        sig = base64.urlsafe_b64encode(self.private_key.sign(canonical)).rstrip(b"=").decode("ascii")
        return {"version": 1, "kid": "test-key", "algorithm": "Ed25519", "payload": payload, "signature": sig}

    def test_activate_persists_refresh_token_and_auto_renews_after_refresh_after(self):
        service = WebLicenseService(self.base_dir, self.registry, self.serializer)
        device_id = service._device_id()

        # Activate returns a license whose refreshAfter is already in the past (-1h)
        initial_lic = self._sign_license(device_id, offline_delta_days=3, refresh_after_hours=-1)
        renewed_lic = self._sign_license(device_id, offline_delta_days=7, refresh_after_hours=24)

        def fake_post(url, json=None, timeout=None):
            if url.endswith("/activate"):
                return _FakeResponse(200, {"code": 0, "data": {"license": initial_lic, "refreshToken": "rt_v1"}})
            if url.endswith("/refresh"):
                self.assertEqual(json["deviceId"], device_id)
                self.assertEqual(json["refreshToken"], "rt_v1")
                return _FakeResponse(200, {"code": 0, "data": {"license": renewed_lic, "refreshToken": "rt_v2"}})
            raise AssertionError(f"Unexpected URL: {url}")

        with patch("backend_app.licensing.web.requests.post", side_effect=fake_post) as mock_post:
            act = service.activate("SB-PRO-123")
            self.assertEqual(act["token"], "tok:license:9")
            saved = json.loads((self.base_dir / ".sunbird-web-license.json").read_text(encoding="utf-8"))
            self.assertEqual(saved["refreshToken"], "rt_v1")
            self.assertTrue(saved.get("lastSeenAt"))

            # Next session() sees refreshAfter passed and auto-renews via /refresh
            sess = service.session()
            self.assertEqual(sess["license"]["offlineGraceUntil"], renewed_lic["payload"]["offlineGraceUntil"])
            saved2 = json.loads((self.base_dir / ".sunbird-web-license.json").read_text(encoding="utf-8"))
            self.assertEqual(saved2["refreshToken"], "rt_v2")
            self.assertEqual(mock_post.call_count, 2)

            # Subsequent session() does NOT hit cloud again because refreshAfter is 24h ahead
            service.session()
            self.assertEqual(mock_post.call_count, 2)

    def test_offline_grace_fallback_and_expiry(self):
        service = WebLicenseService(self.base_dir, self.registry, self.serializer)
        device_id = service._device_id()
        due_but_valid = self._sign_license(device_id, offline_delta_days=4, refresh_after_hours=-2)
        service._save_state({"deviceId": device_id, "refreshToken": "rt_1", "license": due_but_valid})
        service._restore()

        # Network unreachable -> falls back cleanly to local signed license inside 7-day window
        with patch("backend_app.licensing.web.requests.post", side_effect=requests.ConnectionError("offline")):
            sess = service.session()
            self.assertTrue(sess["license"]["valid"])

        # Expired offline grace + network unreachable -> must reject with OFFLINE_GRACE_EXPIRED
        expired_offline = self._sign_license(device_id, offline_delta_days=-1, refresh_after_hours=-48)
        service._save_state({"deviceId": device_id, "refreshToken": "rt_1", "license": expired_offline})
        service._restore()
        with patch("backend_app.licensing.web.requests.post", side_effect=requests.ConnectionError("offline")):
            with self.assertRaises(LicenseValidationError) as ctx:
                service.session()
            self.assertEqual(ctx.exception.code, "OFFLINE_GRACE_EXPIRED")

    def test_cloud_rejection_clears_license_without_offline_fallback(self):
        service = WebLicenseService(self.base_dir, self.registry, self.serializer)
        device_id = service._device_id()
        valid_lic = self._sign_license(device_id, offline_delta_days=6, refresh_after_hours=-1)
        service._save_state({"deviceId": device_id, "refreshToken": "rt_revoked", "license": valid_lic})
        service._restore()

        revoked_resp = _FakeResponse(
            403,
            {"code": 403, "message": "卡密已被吊销", "data": {"reasonCode": "LICENSE_REVOKED"}},
        )
        with patch("backend_app.licensing.web.requests.post", return_value=revoked_resp):
            with self.assertRaises(LicenseValidationError) as ctx:
                service.session()
            self.assertEqual(ctx.exception.code, "LICENSE_REVOKED")
            self.assertIsNone(self.registry.context())

    def test_detects_clock_rollback_when_offline(self):
        service = WebLicenseService(self.base_dir, self.registry, self.serializer)
        device_id = service._device_id()
        valid_lic = self._sign_license(device_id, offline_delta_days=5, refresh_after_hours=12)
        future_seen = (datetime.now(timezone.utc) + timedelta(hours=2)).isoformat()
        service._save_state(
            {"deviceId": device_id, "refreshToken": "rt_1", "license": valid_lic, "lastSeenAt": future_seen}
        )
        service._restore()
        self.assertIsNone(self.registry.context())
        with patch("backend_app.licensing.web.requests.post", side_effect=requests.ConnectionError("offline")):
            with self.assertRaises(LicenseValidationError) as ctx:
                service.session()
            self.assertEqual(ctx.exception.code, "CLOCK_ROLLBACK_DETECTED")

    def test_web_refresh_route_origin_and_success(self):
        app = Flask(__name__)
        app.register_blueprint(
            create_license_blueprint(
                lambda: False,
                self.registry,
                self.serializer,
                web_refresh=lambda force=True: {"token": "tok:refreshed", "force": force},
            )
        )
        client = app.test_client()
        denied = client.post("/runtime/license/web-refresh", headers={"Origin": "https://evil.example"})
        self.assertEqual(denied.status_code, 403)
        ok = client.post(
            "/runtime/license/web-refresh",
            json={"force": True},
            headers={"Origin": "http://127.0.0.1:5173"},
        )
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.get_json()["data"]["token"], "tok:refreshed")


if __name__ == "__main__":
    unittest.main()
