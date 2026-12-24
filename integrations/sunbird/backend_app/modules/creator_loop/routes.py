import html
import socket
from flask import Blueprint, Response, abort, jsonify, request, url_for
from itsdangerous import BadData, URLSafeTimedSerializer

from . import context_service, feedback_service, handoff_service, repository

TELEPROMPTER_TICKET_MAX_AGE = 12 * 3600


def _lan_ipv4():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("8.8.8.8", 80))
            ip = sock.getsockname()[0]
            if ip and not ip.startswith("127."):
                return ip
    except OSError:
        pass
    return "127.0.0.1"


def _render_teleprompter_html(title, version_no, full_text):
    safe_title = html.escape(str(title or "口播提词"))
    paragraphs = [p.strip() for p in str(full_text or "").splitlines() if p.strip()]
    body_html = "\n".join(f"<p>{html.escape(p)}</p>" for p in paragraphs) or "<p>暂无正文</p>"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />
  <title>{safe_title} · 提词 v{int(version_no)}</title>
  <style>
    :root {{ color-scheme: dark; }}
    * {{ box-sizing: border-box; }}
    body {{
      margin: 0; background: #0b0d12; color: #f6f7fb;
      font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", sans-serif;
    }}
    header {{
      position: sticky; top: 0; z-index: 10;
      display: flex; flex-wrap: wrap; align-items: center; justify-content: space-between; gap: 10px;
      padding: 12px 16px; background: rgba(11, 13, 18, 0.92); backdrop-filter: blur(10px);
      border-bottom: 1px solid #232836;
    }}
    header h1 {{ margin: 0; font-size: 15px; font-weight: 600; color: #cbd5e1; }}
    .controls {{ display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }}
    button {{
      border: 1px solid #334155; background: #161b26; color: #f8fafc;
      border-radius: 8px; padding: 6px 12px; font-size: 14px; cursor: pointer;
    }}
    button.primary {{ background: #2563eb; border-color: #2563eb; }}
    main {{
      max-width: 780px; margin: 0 auto; padding: 28px 20px 60vh;
      font-size: var(--font-size, 32px); line-height: 1.65; letter-spacing: 0.02em;
    }}
    main.mirror {{ transform: scaleX(-1); }}
    p {{ margin: 0 0 1.05em; }}
  </style>
</head>
<body>
  <header>
    <h1>{safe_title} · v{int(version_no)}</h1>
    <div class="controls">
      <button id="toggleScroll" class="primary">开始滚动</button>
      <button id="slower">慢</button>
      <button id="faster">快</button>
      <button id="smaller">A-</button>
      <button id="larger">A+</button>
      <button id="mirror">镜像</button>
      <button id="copyText">复制</button>
    </div>
  </header>
  <main id="scriptBody">{body_html}</main>
  <script>
    let scrolling = false;
    let speed = 1.1;
    let fontSize = 32;
    let rafId = null;
    const body = document.getElementById('scriptBody');
    const toggleBtn = document.getElementById('toggleScroll');
    function tick() {{
      if (!scrolling) return;
      window.scrollBy(0, speed);
      rafId = requestAnimationFrame(tick);
    }}
    toggleBtn.addEventListener('click', () => {{
      scrolling = !scrolling;
      toggleBtn.textContent = scrolling ? '暂停滚动' : '开始滚动';
      if (scrolling) rafId = requestAnimationFrame(tick);
      else if (rafId) cancelAnimationFrame(rafId);
    }});
    document.getElementById('slower').addEventListener('click', () => {{ speed = Math.max(0.3, speed - 0.25); }});
    document.getElementById('faster').addEventListener('click', () => {{ speed = Math.min(4.0, speed + 0.25); }});
    document.getElementById('smaller').addEventListener('click', () => {{
      fontSize = Math.max(20, fontSize - 4);
      body.style.setProperty('--font-size', fontSize + 'px');
    }});
    document.getElementById('larger').addEventListener('click', () => {{
      fontSize = Math.min(64, fontSize + 4);
      body.style.setProperty('--font-size', fontSize + 'px');
    }});
    document.getElementById('mirror').addEventListener('click', () => {{ body.classList.toggle('mirror'); }});
    document.getElementById('copyText').addEventListener('click', async () => {{
      try {{
        await navigator.clipboard.writeText(body.innerText);
        document.getElementById('copyText').textContent = '已复制';
        setTimeout(() => {{ document.getElementById('copyText').textContent = '复制'; }}, 1500);
      }} catch (_e) {{}}
    }});
  </script>
</body>
</html>
"""


def create_creator_loop_blueprint(get_db_path, base_dir, signing_key):
    blueprint = Blueprint("creator_loop", __name__)
    signer = URLSafeTimedSerializer(signing_key, salt="sunbird-creator-teleprompter")

    def _ok(data, status=200):
        return jsonify({"code": status, "msg": "success", "data": data}), status

    def _err(exc, status=400):
        return jsonify({"code": status, "msg": str(exc), "data": None}), status

    @blueprint.get("/creator-loop/overview")
    def overview():
        db = get_db_path()
        ideas = repository.list_ideas(db, limit=50)
        projects = repository.list_creation_projects(db, limit=50)
        for item in projects:
            deliveries = feedback_service.get_project_deliveries(base_dir, item["project_id"])
            item["delivery_count"] = len(deliveries["versions"])
            item["open_issue_count"] = len(deliveries["open_issues"])
        profile = context_service.get_creator_profile(db, include_experimental=True)
        pending_proposals = repository.list_pending_rule_proposals(db)
        return _ok(
            {
                "ideas": ideas,
                "projects": projects,
                "profile": profile,
                "pending_proposals": pending_proposals,
            }
        )

    @blueprint.get("/creator-loop/ideas")
    def get_ideas():
        status = request.args.get("status") or None
        limit = request.args.get("limit", 50)
        try:
            return _ok({"items": repository.list_ideas(get_db_path(), status=status, limit=limit)})
        except ValueError as exc:
            return _err(exc)

    @blueprint.post("/creator-loop/ideas")
    def post_idea():
        payload = request.get_json(silent=True) or {}
        try:
            item = repository.capture_idea(
                get_db_path(),
                raw_input=payload.get("raw_input", ""),
                title=payload.get("title", ""),
                user_claim=payload.get("user_claim", ""),
                source_type=payload.get("source_type", "note"),
                source_ref=payload.get("source_ref", ""),
                attachments=payload.get("attachments"),
                created_by=payload.get("created_by", "web"),
            )
            return _ok(item)
        except ValueError as exc:
            return _err(exc)

    @blueprint.get("/creator-loop/profile")
    def get_profile():
        category = request.args.get("category") or None
        include_exp = request.args.get("include_experimental", "true").lower() != "false"
        try:
            return _ok(context_service.get_creator_profile(get_db_path(), category=category, include_experimental=include_exp))
        except ValueError as exc:
            return _err(exc)

    @blueprint.post("/creator-loop/profile/rules")
    def post_rule():
        payload = request.get_json(silent=True) or {}
        try:
            rule = repository.upsert_creator_rule(
                get_db_path(),
                category=payload.get("category"),
                title=payload.get("title"),
                rule_text=payload.get("rule_text"),
                rule_id=payload.get("id"),
                examples=payload.get("examples"),
                scope=payload.get("scope", "global"),
                confidence=payload.get("confidence", "confirmed"),
                source_feedback_id=payload.get("source_feedback_id", ""),
                active=bool(payload.get("active", True)),
            )
            return _ok(rule)
        except ValueError as exc:
            return _err(exc)

    @blueprint.delete("/creator-loop/profile/rules/<rule_id>")
    def delete_rule(rule_id):
        try:
            rule = repository.disable_creator_rule(get_db_path(), rule_id)
            return _ok(rule)
        except ValueError as exc:
            return _err(exc, 404)

    @blueprint.get("/creator-loop/projects")
    def get_projects():
        stage = request.args.get("stage") or None
        limit = request.args.get("limit", 50)
        try:
            items = repository.list_creation_projects(get_db_path(), stage=stage, limit=limit)
            return _ok({"items": items})
        except ValueError as exc:
            return _err(exc)

    @blueprint.post("/creator-loop/projects")
    def post_project():
        payload = request.get_json(silent=True) or {}
        try:
            item = repository.create_creation_project(
                get_db_path(),
                title=payload.get("title"),
                audience_problem=payload.get("audience_problem", ""),
                user_claim=payload.get("user_claim", ""),
                selected_angle=payload.get("selected_angle", ""),
                hypothesis=payload.get("hypothesis", ""),
                idea_id=payload.get("idea_id", ""),
                project_id=payload.get("project_id"),
                created_by=payload.get("created_by", "web"),
            )
            return _ok(item)
        except ValueError as exc:
            return _err(exc)

    @blueprint.get("/creator-loop/projects/<project_id>")
    def get_project(project_id):
        include_history = request.args.get("include_history", "true").lower() != "false"
        view = repository.get_full_project_view(get_db_path(), project_id, include_history=include_history)
        if not view:
            return _err(ValueError("项目不存在"), 404)
        view["deliveries"] = feedback_service.get_project_deliveries(base_dir, project_id)
        return _ok(view)

    @blueprint.post("/creator-loop/projects/<project_id>/evidences")
    def post_evidence(project_id):
        payload = request.get_json(silent=True) or {}
        try:
            ev = repository.add_project_evidence(
                get_db_path(),
                project_id=project_id,
                source_type=payload.get("source_type"),
                claim_supported=payload.get("claim_supported"),
                author_or_origin=payload.get("author_or_origin", ""),
                source_ref_id=payload.get("source_ref_id", ""),
                excerpt=payload.get("excerpt", ""),
                timecode=payload.get("timecode", ""),
                asset_path=payload.get("asset_path", ""),
                verification_status=payload.get("verification_status", "unverified"),
                fallback_action=payload.get("fallback_action", ""),
                used_in_segment_id=payload.get("used_in_segment_id", ""),
            )
            return _ok(ev)
        except ValueError as exc:
            return _err(exc)

    @blueprint.post("/creator-loop/projects/<project_id>/script")
    def post_script(project_id):
        payload = request.get_json(silent=True) or {}
        try:
            structured = {
                "segments": payload.get("segments") or [],
                "missing_facts": payload.get("missing_facts") or [],
                "estimated_total_sec": payload.get("estimated_total_sec"),
            }
            res = repository.save_artifact_version(
                get_db_path(),
                project_id=project_id,
                artifact_type="script",
                structured=structured,
                full_text=payload.get("full_text", ""),
                base_version=payload.get("base_version"),
                applied_rule_ids=payload.get("applied_rule_ids"),
                applied_evidence_ids=payload.get("applied_evidence_ids"),
                change_note=payload.get("change_note", ""),
                created_by=payload.get("created_by", "web"),
            )
            return _ok(res, 409 if res["conflict"] else 200)
        except ValueError as exc:
            return _err(exc)

    @blueprint.post("/creator-loop/projects/<project_id>/plan")
    def post_plan(project_id):
        payload = request.get_json(silent=True) or {}
        try:
            res = repository.save_artifact_version(
                get_db_path(),
                project_id=project_id,
                artifact_type="shoot_edit_plan",
                structured=payload.get("plan") or {},
                full_text="",
                base_version=payload.get("base_version"),
                applied_rule_ids=payload.get("applied_rule_ids"),
                applied_evidence_ids=payload.get("applied_evidence_ids"),
                change_note=payload.get("change_note", ""),
                created_by=payload.get("created_by", "web"),
            )
            return _ok(res, 409 if res["conflict"] else 200)
        except ValueError as exc:
            return _err(exc)

    @blueprint.post("/creator-loop/projects/<project_id>/activate-version")
    def activate_version(project_id):
        payload = request.get_json(silent=True) or {}
        try:
            artifact = repository.activate_artifact_version(
                get_db_path(),
                project_id=project_id,
                artifact_type=payload.get("artifact_type", "script"),
                version_no=int(payload.get("version_no")),
            )
            return _ok(artifact)
        except (ValueError, TypeError) as exc:
            return _err(exc)

    @blueprint.post("/creator-loop/projects/<project_id>/handoff")
    def post_handoff(project_id):
        payload = request.get_json(silent=True) or {}
        try:
            result = handoff_service.export_production_handoff(
                get_db_path(),
                base_dir=base_dir,
                project_id=project_id,
                output_dir=payload.get("output_dir"),
            )
            return _ok(result)
        except ValueError as exc:
            return _err(exc)

    @blueprint.get("/creator-loop/projects/<project_id>/teleprompter-link")
    def teleprompter_link(project_id):
        view = repository.get_full_project_view(get_db_path(), project_id)
        if not view or not view.get("current_script"):
            return _err(ValueError("项目不存在或尚未生成口播稿"), 404)
        version_no = view["current_script"]["version_no"]
        ticket = signer.dumps([project_id, version_no])
        rel_path = url_for(".teleprompter_page", ticket=ticket)
        port = request.host.split(":")[1] if ":" in request.host else "5409"
        lan_url = f"http://{_lan_ipv4()}:{port}{rel_path}"
        return _ok({"path": rel_path, "lan_url": lan_url, "version_no": version_no})

    # Public signed-ticket mobile teleprompter view under /assets/ (mirrors /assets/codex-video/<ticket>).
    @blueprint.get("/assets/creator-teleprompter/<ticket>")
    def teleprompter_page(ticket):
        try:
            project_id, version_no = signer.loads(ticket, max_age=TELEPROMPTER_TICKET_MAX_AGE)
        except (BadData, ValueError, TypeError):
            abort(404)
        project = repository.get_creation_project_row(get_db_path(), project_id)
        artifact = repository.get_artifact_version(get_db_path(), project_id, "script", version_no)
        if not project or not artifact:
            abort(404)
        page = _render_teleprompter_html(project["title"], version_no, artifact["full_text"])
        response = Response(page, mimetype="text/html; charset=utf-8")
        response.headers["Cache-Control"] = "private, no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @blueprint.post("/creator-loop/projects/<project_id>/publish-binding")
    def post_publish_binding(project_id):
        payload = request.get_json(silent=True) or {}
        try:
            res = feedback_service.bind_published_work(
                get_db_path(),
                project_id=project_id,
                publish_status=payload.get("publish_status"),
                own_video_id=payload.get("own_video_id"),
                unpublish_reason=payload.get("unpublish_reason", ""),
                manual_metrics=payload.get("manual_metrics"),
            )
            return _ok(res)
        except ValueError as exc:
            return _err(exc)

    @blueprint.post("/creator-loop/projects/<project_id>/feedback")
    def post_feedback(project_id):
        payload = request.get_json(silent=True) or {}
        try:
            fb = feedback_service.record_project_feedback(
                get_db_path(),
                base_dir=base_dir,
                project_id=project_id,
                keep_next=payload.get("keep_next", ""),
                change_next=payload.get("change_next", ""),
                experiment_next=payload.get("experiment_next", ""),
                audience_comments=payload.get("audience_comments"),
                auto_attach_editing_issues=bool(payload.get("auto_attach_editing_issues", True)),
            )
            return _ok(fb)
        except ValueError as exc:
            return _err(exc)

    @blueprint.post("/creator-loop/feedbacks/<feedback_id>/proposals")
    def post_proposals(feedback_id):
        payload = request.get_json(silent=True) or {}
        try:
            res = feedback_service.propose_rule_updates(
                get_db_path(),
                feedback_id=feedback_id,
                proposals=payload.get("proposals") or [],
            )
            return _ok(res)
        except ValueError as exc:
            return _err(exc)

    @blueprint.post("/creator-loop/feedbacks/<feedback_id>/decisions")
    def post_decisions(feedback_id):
        payload = request.get_json(silent=True) or {}
        try:
            res = feedback_service.apply_rule_updates(
                get_db_path(),
                feedback_id=feedback_id,
                decisions=payload.get("decisions") or [],
            )
            return _ok(res)
        except ValueError as exc:
            return _err(exc)

    return blueprint
