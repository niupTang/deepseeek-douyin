import json
import os
import secrets
import socket
import threading
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

from .service import LicenseValidationError, _parse_time

CLOCK_ROLLBACK_TOLERANCE = timedelta(minutes=10)
DEFAULT_REFRESH_INTERVAL_SECONDS = 3600
DEFAULT_OFFLINE_REFRESH_LEAD = timedelta(days=5)


class WebLicenseService:
    def __init__(self, base_dir, registry, token_serializer):
        self._state_path = Path(base_dir) / ".sunbird-web-license.json"
        self._registry = registry
        self._token_serializer = token_serializer
        self._api_base = os.environ.get("SAU_LICENSE_API_BASE", "https://yichushiwu.club/watermark-api").rstrip("/")
        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._refresh_thread = None
        self._restore()

    def _now(self):
        return datetime.now(timezone.utc)

    def _load_state(self):
        try:
            value = json.loads(self._state_path.read_text(encoding="utf-8"))
            return value if isinstance(value, dict) else {}
        except (FileNotFoundError, ValueError, OSError):
            return {}

    def _save_state(self, state):
        self._state_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = self._state_path.with_suffix(".json.tmp")
        tmp_path.write_text(json.dumps(state, ensure_ascii=False), encoding="utf-8")
        try:
            tmp_path.chmod(0o600)
        except OSError:
            pass
        tmp_path.replace(self._state_path)

    def _device_id(self):
        with self._lock:
            state = self._load_state()
            device_id = state.get("deviceId")
            if not isinstance(device_id, str) or not device_id.startswith("dev_"):
                device_id = f"dev_{secrets.token_hex(16)}"
                self._save_state({**state, "deviceId": device_id})
            return device_id

    def _check_clock_rollback(self, state, now):
        raw_last_seen = state.get("lastSeenAt")
        if not raw_last_seen:
            return
        try:
            last_seen = _parse_time(raw_last_seen, "lastSeenAt")
        except LicenseValidationError:
            return
        if last_seen and now + CLOCK_ROLLBACK_TOLERANCE < last_seen:
            raise LicenseValidationError("CLOCK_ROLLBACK_DETECTED", "检测到本机系统时间回拨，请校准时间并联网验证")

    def _touch_last_seen(self, state, now):
        raw_last_seen = state.get("lastSeenAt")
        try:
            last_seen = _parse_time(raw_last_seen, "lastSeenAt") if raw_last_seen else None
        except LicenseValidationError:
            last_seen = None
        if last_seen is None or now - last_seen >= timedelta(minutes=10):
            next_state = {**state, "lastSeenAt": now.isoformat()}
            self._save_state(next_state)
            return next_state
        return state

    def _needs_refresh(self, context, now):
        if context is None:
            return True
        status = context.status(now)
        if not status["valid"]:
            return True
        payload = context.payload or {}
        refresh_after = _parse_time(payload.get("refreshAfter"), "refreshAfter")
        if refresh_after is not None:
            return now >= refresh_after
        offline_until = _parse_time(payload.get("offlineGraceUntil"), "offlineGraceUntil")
        if offline_until is not None:
            return now >= (offline_until - DEFAULT_OFFLINE_REFRESH_LEAD)
        return False

    def _restore(self):
        with self._lock:
            state = self._load_state()
            if not (state.get("license") and state.get("deviceId")):
                return
            now = self._now()
            try:
                self._check_clock_rollback(state, now)
                self._registry.install(state["license"], state["deviceId"])
                self._touch_last_seen(state, now)
            except LicenseValidationError:
                self._registry.clear()

    def _session(self):
        context = self._registry.context()
        now = self._now()
        if context is None or not context.status(now)["valid"]:
            raise LicenseValidationError("LICENSE_REQUIRED", "请先使用卡密激活软件")
        user = {
            "id": f"license:{context.payload.get('credentialId')}",
            "username": "licensed-device",
            "display_name": "已授权设备",
        }
        return {
            "token": self._token_serializer.dumps(user),
            "user": {"id": user["id"], "username": user["username"], "displayName": user["display_name"]},
            "license": self._registry.public_status(),
        }

    def refresh(self, force=False):
        """Renew license envelope via cloud /refresh; gracefully fall back to valid 7-day offline cache on network errors."""
        with self._lock:
            state = self._load_state()
            device_id = state.get("deviceId")
            refresh_token = state.get("refreshToken")
            now = self._now()

            # Check whether a refresh is actually needed when not forced.
            context = self._registry.context()
            if not force and context is not None:
                try:
                    self._check_clock_rollback(state, now)
                    if not self._needs_refresh(context, now):
                        self._touch_last_seen(state, now)
                        return self._session()
                except LicenseValidationError:
                    pass

            if not refresh_token or not device_id:
                self._check_clock_rollback(state, now)
                if context is None and state.get("license") and device_id:
                    self._registry.install(state["license"], device_id)
                return self._session()

            try:
                response = requests.post(
                    f"{self._api_base}/api/desktop/license/refresh",
                    json={
                        "deviceId": device_id,
                        "refreshToken": refresh_token,
                        "appVersion": "web-local",
                    },
                    timeout=10,
                )
            except requests.RequestException:
                return self._fallback_offline(state, now)

            if response.status_code >= 500:
                return self._fallback_offline(state, now)

            try:
                result = response.json()
            except ValueError:
                return self._fallback_offline(state, now)

            if not response.ok or not isinstance(result, dict) or result.get("code") != 0:
                data = result.get("data") if isinstance(result, dict) else None
                reason = data.get("reasonCode") if isinstance(data, dict) else None
                message = (
                    (result.get("message") or result.get("msg")) if isinstance(result, dict) else None
                ) or "许可证续期失败，请重新激活"
                # Explicit cloud rejection (e.g. revoked / expired / invalid refresh token) must not fall back.
                self._registry.clear()
                raise LicenseValidationError(reason or "LICENSE_REFRESH_REJECTED", message)

            data = result.get("data") or {}
            envelope = data.get("license")
            next_refresh_token = data.get("refreshToken") or refresh_token
            self._registry.install(envelope, device_id)
            self._save_state(
                {
                    **state,
                    "deviceId": device_id,
                    "refreshToken": next_refresh_token,
                    "license": envelope,
                    "lastSeenAt": now.isoformat(),
                }
            )
            return self._session()

    def _fallback_offline(self, state, now):
        """Use the locally cached signed license when offline, strictly honoring 7-day grace and rollback guard."""
        self._check_clock_rollback(state, now)
        device_id = state.get("deviceId")
        envelope = state.get("license")
        if not (envelope and device_id):
            self._registry.clear()
            raise LicenseValidationError("LICENSE_REQUIRED", "请先使用卡密激活软件")
        try:
            self._registry.install(envelope, device_id)
        except LicenseValidationError:
            self._registry.clear()
            raise
        self._touch_last_seen(state, now)
        return self._session()

    def session(self):
        with self._lock:
            state = self._load_state()
            now = self._now()
            context = self._registry.context()
            if state.get("refreshToken") and self._needs_refresh(context, now):
                return self.refresh(force=False)
            self._check_clock_rollback(state, now)
            if context is not None:
                self._touch_last_seen(state, now)
            return self._session()

    def start_auto_refresh(self, interval_seconds=None):
        """Start a lightweight daemon loop that silently renews the license once refreshAfter is reached."""
        interval = max(
            60,
            int(interval_seconds or os.environ.get("SAU_LICENSE_REFRESH_INTERVAL", str(DEFAULT_REFRESH_INTERVAL_SECONDS))),
        )
        with self._lock:
            if self._refresh_thread and self._refresh_thread.is_alive():
                return
            self._stop_event.clear()

            def loop():
                # Run an immediate non-forced check right after startup, then periodically.
                try:
                    state = self._load_state()
                    if state.get("refreshToken"):
                        self.refresh(force=False)
                except LicenseValidationError:
                    pass
                except Exception:
                    pass
                while not self._stop_event.wait(interval):
                    try:
                        state = self._load_state()
                        if state.get("refreshToken"):
                            self.refresh(force=False)
                    except LicenseValidationError:
                        pass
                    except Exception:
                        pass

            self._refresh_thread = threading.Thread(
                target=loop,
                name="sunbird-license-auto-refresh",
                daemon=True,
            )
            self._refresh_thread.start()

    def stop_auto_refresh(self):
        self._stop_event.set()
        if self._refresh_thread and self._refresh_thread.is_alive():
            self._refresh_thread.join(timeout=2)

    def activate(self, code):
        with self._lock:
            device_id = self._device_id()
            try:
                response = requests.post(
                    f"{self._api_base}/api/desktop/license/activate",
                    json={
                        "code": code,
                        "deviceId": device_id,
                        "deviceName": socket.gethostname(),
                        "platform": "web-local",
                        "appId": "sunbird-os",
                        "appVersion": "web-local",
                    },
                    timeout=10,
                )
                result = response.json()
            except (requests.RequestException, ValueError) as exc:
                raise LicenseValidationError("LICENSE_SERVICE_UNAVAILABLE", "授权服务暂时不可用，请检查网络后重试") from exc
            if not response.ok or result.get("code") != 0:
                data = result.get("data") if isinstance(result, dict) else None
                reason = data.get("reasonCode") if isinstance(data, dict) else None
                raise LicenseValidationError(
                    reason or "LICENSE_ACTIVATION_FAILED",
                    result.get("message") or result.get("msg") or "卡密激活失败",
                )
            data = result.get("data") or {}
            envelope = data.get("license")
            refresh_token = data.get("refreshToken") or ""
            now = self._now()
            self._registry.install(envelope, device_id)
            self._save_state(
                {
                    "deviceId": device_id,
                    "refreshToken": refresh_token,
                    "license": envelope,
                    "lastSeenAt": now.isoformat(),
                }
            )
            return self._session()
