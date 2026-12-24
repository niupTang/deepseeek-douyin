from urllib.parse import urlparse

from flask import Blueprint, jsonify, request

from .service import LicenseValidationError


def _trusted_web_origin(origin):
    try:
        parsed = urlparse(origin or "")
    except ValueError:
        return False
    return parsed.scheme == "http" and parsed.hostname in {"127.0.0.1", "localhost"} and parsed.port == 5173


def create_license_blueprint(
    valid_instance_token, license_registry, token_serializer,
    web_activate=None, web_session=None, web_refresh=None,
):
    blueprint = Blueprint("licensing", __name__)

    @blueprint.route("/runtime/license/install", methods=["POST"])
    def runtime_license_install():
        if not valid_instance_token():
            return jsonify({"code": 403, "message": "无效的桌面运行时令牌", "data": None}), 403
        payload = request.get_json(silent=True) or {}
        try:
            context = license_registry.install(payload.get("license"), str(payload.get("deviceId") or ""))
        except LicenseValidationError as exc:
            license_registry.clear()
            return jsonify({"code": 403, "message": str(exc), "data": {"reasonCode": exc.code}}), 403
        local_user = {
            "id": f"license:{context.payload.get('credentialId')}",
            "username": "licensed-device",
            "display_name": "已授权设备",
        }
        token = token_serializer.dumps(local_user)
        return jsonify({
            "code": 200,
            "message": "许可证已安装",
            "data": {
                "token": token,
                "user": {"id": local_user["id"], "username": local_user["username"], "displayName": local_user["display_name"]},
                "license": license_registry.public_status(),
            },
        })


    @blueprint.route("/runtime/license/status", methods=["GET"])
    def runtime_license_status():
        return jsonify({"code": 200, "message": None, "data": license_registry.public_status()})


    @blueprint.route("/runtime/license/web-activate", methods=["POST"])
    def runtime_license_web_activate():
        if web_activate is None or not _trusted_web_origin(request.headers.get("Origin")):
            return jsonify({"code": 403, "message": "网页激活只允许从本机 Sunbird 工作台发起", "data": None}), 403
        payload = request.get_json(silent=True) or {}
        code = payload.get("code")
        if not isinstance(code, str) or not code.strip() or len(code) > 256:
            return jsonify({"code": 400, "message": "请输入有效卡密", "data": None}), 400
        try:
            return jsonify({"code": 200, "message": "设备激活成功", "data": web_activate(code.strip())})
        except LicenseValidationError as exc:
            return jsonify({"code": 403, "message": str(exc), "data": {"reasonCode": exc.code}}), 403


    @blueprint.route("/runtime/license/web-session", methods=["POST"])
    def runtime_license_web_session():
        if web_session is None or not _trusted_web_origin(request.headers.get("Origin")):
            return jsonify({"code": 403, "message": "网页会话只允许从本机 Sunbird 工作台发起", "data": None}), 403
        try:
            return jsonify({"code": 200, "message": None, "data": web_session()})
        except LicenseValidationError as exc:
            if exc.code == "LICENSE_REQUIRED":
                return jsonify({"code": 200, "message": None, "data": {"license": license_registry.public_status()}})
            return jsonify({"code": 403, "message": str(exc), "data": {"reasonCode": exc.code}}), 403


    @blueprint.route("/runtime/license/web-refresh", methods=["POST"])
    def runtime_license_web_refresh():
        if web_refresh is None or not _trusted_web_origin(request.headers.get("Origin")):
            return jsonify({"code": 403, "message": "网页续期只允许从本机 Sunbird 工作台发起", "data": None}), 403
        payload = request.get_json(silent=True) or {}
        try:
            return jsonify({"code": 200, "message": "许可证已刷新", "data": web_refresh(force=bool(payload.get("force", True)))})
        except LicenseValidationError as exc:
            return jsonify({"code": 403, "message": str(exc), "data": {"reasonCode": exc.code}}), 403


    @blueprint.route("/runtime/license/clear", methods=["POST"])
    def runtime_license_clear():
        if not valid_instance_token():
            return jsonify({"code": 403, "message": "无效的桌面运行时令牌", "data": None}), 403
        license_registry.clear()
        return jsonify({"code": 200, "message": "本地许可证已清除", "data": None})

    return blueprint
