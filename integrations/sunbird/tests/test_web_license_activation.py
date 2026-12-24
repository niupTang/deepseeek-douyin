from types import SimpleNamespace

from flask import Flask

from backend_app.licensing.routes import create_license_blueprint
from backend_app.licensing.service import LicenseValidationError


class FakeRegistry:
    def public_status(self):
        return {"activated": True, "valid": True}

    def clear(self):
        pass

    def install(self, license_envelope, device_id):
        return SimpleNamespace(payload={"credentialId": 7})


def app_with(activate, session=None):
    app = Flask(__name__)
    app.register_blueprint(create_license_blueprint(
        lambda: False,
        FakeRegistry(),
        SimpleNamespace(dumps=lambda value: "session-token"),
        web_activate=activate,
        web_session=session,
    ))
    return app


def test_web_activation_accepts_only_the_local_workbench_origin():
    app = app_with(lambda code: {"license": {"valid": True}, "token": "web-token", "user": {"id": "license:7"}})
    client = app.test_client()

    denied = client.post(
        "/runtime/license/web-activate",
        json={"code": "SB-TEST"},
        headers={"Origin": "https://attacker.example"},
    )
    assert denied.status_code == 403

    allowed = client.post(
        "/runtime/license/web-activate",
        json={"code": "SB-TEST"},
        headers={"Origin": "http://127.0.0.1:5173"},
    )
    assert allowed.status_code == 200
    assert allowed.get_json()["data"]["token"] == "web-token"


def test_web_activation_rejects_missing_and_oversized_codes():
    app = app_with(lambda code: {"token": code})
    client = app.test_client()
    headers = {"Origin": "http://localhost:5173"}

    assert client.post("/runtime/license/web-activate", json={}, headers=headers).status_code == 400
    assert client.post(
        "/runtime/license/web-activate",
        json={"code": "x" * 257},
        headers=headers,
    ).status_code == 400


def test_web_session_reports_an_unactivated_device_without_an_error_response():
    def missing_session():
        raise LicenseValidationError("LICENSE_REQUIRED", "请先使用卡密激活软件")

    app = app_with(lambda code: {"token": code}, session=missing_session)
    response = app.test_client().post(
        "/runtime/license/web-session",
        headers={"Origin": "http://127.0.0.1:5173"},
    )

    assert response.status_code == 200
    assert response.get_json()["data"]["license"]["activated"] is True
