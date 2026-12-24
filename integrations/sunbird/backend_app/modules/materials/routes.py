from flask import Blueprint, Response, jsonify, request, send_from_directory
from . import motion_library
from . import repository as material_repository
from . import service as material_service
from backend_app.modules.creator_loop import openfilm_service


def create_materials_blueprint(get_db_path, base_dir):
    blueprint = Blueprint("materials", __name__)

    @blueprint.route('/upload', methods=['POST'])
    def upload_file():
        if 'file' not in request.files:
            return jsonify({
                "code": 200,
                "data": None,
                "msg": "No file part in the request"
            }), 400
        file = request.files['file']
        if file.filename == '':
            return jsonify({
                "code": 200,
                "data": None,
                "msg": "No selected file"
            }), 400
        try:
            generated = material_service.save_temp_upload(file, base_dir)
            return jsonify({"code":200,"msg": "File uploaded successfully", "data": generated}), 200
        except Exception as e:
            return jsonify({"code":200,"msg": str(e),"data":None}), 500


    @blueprint.route('/getFile', methods=['GET'])
    def get_file():
        filename = request.args.get('filename')

        try:
            filename = material_service.sanitize_download_filename(filename)
        except ValueError as exc:
            return {"error": str(exc)}, 400
        return send_from_directory(str(material_service.material_dir(base_dir)), filename)


    @blueprint.route('/uploadSave', methods=['POST'])
    def upload_save():
        if 'file' not in request.files:
            return jsonify({
                "code": 400,
                "data": None,
                "msg": "No file part in the request"
            }), 400

        file = request.files['file']
        if file.filename == '':
            return jsonify({
                "code": 400,
                "data": None,
                "msg": "No selected file"
            }), 400

        # 获取表单中的自定义文件名（可选）
        custom_filename = request.form.get('filename', None)
        if custom_filename:
            filename = custom_filename + "." + file.filename.split('.')[-1]
        else:
            filename = file.filename

        try:
            saved = material_service.save_material_upload(
                get_db_path(),
                file,
                base_dir,
                custom_filename=custom_filename,
            )
            print("[OK] 上传文件已记录")

            return jsonify({
                "code": 200,
                "msg": "File uploaded and saved successfully",
                "data": saved
            }), 200

        except Exception as e:
            return jsonify({
                "code": 500,
                "msg": str("upload failed!"),
                "data": None
            }), 500


    @blueprint.route('/getFiles', methods=['GET'])
    def get_all_files():
        try:
            data = material_repository.list_file_records(get_db_path())
            return jsonify({
                "code": 200,
                "msg": "success",
                "data": data
            }), 200
        except Exception as e:
            return jsonify({
                "code": 500,
                "msg": str("get file failed!"),
                "data": None
            }), 500


    @blueprint.route('/deleteFile', methods=['GET'])
    def delete_file():
        file_id = request.args.get('id')

        if not file_id or not file_id.isdigit():
            return jsonify({
                "code": 400,
                "msg": "Invalid or missing file ID",
                "data": None
            }), 400

        try:
            record = material_repository.delete_file_record(get_db_path(), file_id)
            if not record:
                return jsonify({
                    "code": 404,
                    "msg": "File not found",
                    "data": None
                }), 404

            return jsonify({
                "code": 200,
                "msg": "File deleted successfully",
                "data": {
                    "id": record['id'],
                    "filename": record['filename']
                }
            }), 200

        except Exception as e:
            return jsonify({
                "code": 500,
                "msg": str("delete failed!"),
                "data": None
            }), 500

    # ---------- Vibe-Motion Animated Asset Library Routes ----------

    @blueprint.route('/materials/motion/templates', methods=['GET'])
    def list_motion_templates():
        try:
            return jsonify({
                "code": 200,
                "msg": "success",
                "data": motion_library.list_templates(),
            }), 200
        except Exception as exc:
            return jsonify({"code": 500, "msg": str(exc), "data": None}), 500

    @blueprint.route('/materials/motion/assets', methods=['GET'])
    def list_motion_assets():
        try:
            category = request.args.get('category') or None
            query = request.args.get('q') or ''
            limit = int(request.args.get('limit', 100) or 100)
            with_preview = request.args.get('with_preview') in ('1', 'true', 'yes')
            items = motion_library.list_assets(
                get_db_path(), category=category, query=query, limit=limit
            )
            if with_preview:
                for item in items:
                    try:
                        item["preview_html"] = motion_library.render_motion_html(
                            item, preview_autoplay=True
                        )
                    except Exception:
                        item["preview_html"] = ""
            return jsonify({
                "code": 200,
                "msg": "success",
                "data": items,
            }), 200
        except ValueError as exc:
            return jsonify({"code": 400, "msg": str(exc), "data": None}), 400
        except Exception as exc:
            return jsonify({"code": 500, "msg": str(exc), "data": None}), 500

    @blueprint.route('/materials/motion/assets', methods=['POST'])
    def create_motion_asset():
        payload = request.get_json(silent=True) or {}
        try:
            asset = motion_library.create_asset(
                get_db_path(),
                name=payload.get('name', ''),
                template_id=payload.get('template_id', ''),
                category=payload.get('category'),
                description=payload.get('description', ''),
                tags=payload.get('tags'),
                width=payload.get('width'),
                height=payload.get('height'),
                duration=payload.get('duration'),
                transparent_bg=payload.get('transparent_bg', True),
                params=payload.get('params'),
                custom_html=payload.get('custom_html', ''),
            )
            return jsonify({"code": 200, "msg": "created", "data": asset}), 200
        except ValueError as exc:
            return jsonify({"code": 400, "msg": str(exc), "data": None}), 400
        except Exception as exc:
            return jsonify({"code": 500, "msg": str(exc), "data": None}), 500

    @blueprint.route('/materials/motion/assets/<asset_id>', methods=['PUT'])
    def update_motion_asset(asset_id):
        payload = request.get_json(silent=True) or {}
        try:
            asset = motion_library.update_asset(get_db_path(), asset_id, **payload)
            return jsonify({"code": 200, "msg": "updated", "data": asset}), 200
        except ValueError as exc:
            return jsonify({"code": 400, "msg": str(exc), "data": None}), 400
        except Exception as exc:
            return jsonify({"code": 500, "msg": str(exc), "data": None}), 500

    @blueprint.route('/materials/motion/assets/<asset_id>', methods=['DELETE'])
    def delete_motion_asset(asset_id):
        try:
            removed = motion_library.delete_asset(get_db_path(), asset_id)
            if not removed:
                return jsonify({"code": 404, "msg": "动画素材不存在", "data": None}), 404
            return jsonify({"code": 200, "msg": "deleted", "data": removed}), 200
        except Exception as exc:
            return jsonify({"code": 500, "msg": str(exc), "data": None}), 500

    @blueprint.route('/materials/motion/preview', methods=['POST'])
    def preview_motion_asset():
        payload = request.get_json(silent=True) or {}
        try:
            autoplay = bool(payload.get('preview_autoplay', True))
            html_str = motion_library.render_motion_html(payload, preview_autoplay=autoplay)
            return jsonify({
                "code": 200,
                "msg": "success",
                "data": {
                    "html": html_str,
                    "width": int(payload.get("width") or 1080),
                    "height": int(payload.get("height") or 1920),
                    "duration": float(payload.get("duration") or 4.5),
                },
            }), 200
        except ValueError as exc:
            return jsonify({"code": 400, "msg": str(exc), "data": None}), 400
        except Exception as exc:
            return jsonify({"code": 500, "msg": str(exc), "data": None}), 500

    @blueprint.route('/materials/motion/assets/<asset_id>/html', methods=['GET'])
    def get_motion_asset_html(asset_id):
        try:
            asset = motion_library.get_asset(get_db_path(), asset_id)
            if not asset:
                return jsonify({"code": 404, "msg": "动画素材不存在", "data": None}), 404
            preview = request.args.get('preview') in ('1', 'true', 'yes')
            download = request.args.get('download') in ('1', 'true', 'yes')
            html_str = motion_library.render_motion_html(asset, preview_autoplay=preview)
            if request.args.get('format') == 'json':
                return jsonify({
                    "code": 200,
                    "msg": "success",
                    "data": {
                        "id": asset["id"],
                        "name": asset["name"],
                        "html": html_str,
                        "width": asset["width"],
                        "height": asset["height"],
                        "duration": asset["duration"],
                    },
                }), 200
            headers = {"Content-Type": "text/html; charset=utf-8"}
            if download:
                headers["Content-Disposition"] = f'attachment; filename="{asset["id"]}.html"'
            return Response(html_str, status=200, headers=headers)
        except ValueError as exc:
            return jsonify({"code": 400, "msg": str(exc), "data": None}), 400
        except Exception as exc:
            return jsonify({"code": 500, "msg": str(exc), "data": None}), 500

    @blueprint.route('/materials/motion/assets/<asset_id>/export-openfilm', methods=['POST'])
    def export_motion_asset_openfilm(asset_id):
        payload = request.get_json(silent=True) or {}
        try:
            result = motion_library.export_to_openfilm_project(
                get_db_path(),
                asset_id,
                film_dir=payload.get('film_dir'),
                project_id=payload.get('project_id'),
                filename=payload.get('filename'),
            )
            return jsonify({"code": 200, "msg": "exported", "data": result}), 200
        except ValueError as exc:
            return jsonify({"code": 400, "msg": str(exc), "data": None}), 400
        except Exception as exc:
            return jsonify({"code": 500, "msg": str(exc), "data": None}), 500

    @blueprint.route('/materials/motion/openfilm-projects', methods=['GET'])
    def list_motion_openfilm_projects():
        try:
            limit = int(request.args.get('limit', 20) or 20)
            data = openfilm_service.list_recent_openfilm_projects(limit=limit)
            return jsonify({"code": 200, "msg": "success", "data": data}), 200
        except Exception as exc:
            return jsonify({"code": 500, "msg": str(exc), "data": None}), 500

    return blueprint
