from pathlib import Path

from .tools import create_tool_handlers
from backend_app.modules.account_diagnosis import (
    repository as account_diagnosis_repository,
    service as account_diagnosis_service,
)
from backend_app.modules.benchmark import repository as benchmark_repository
from backend_app.modules.benchmark.analysis import (
    is_douyin_analysis_stale,
    parse_douyin_video_analysis,
)
from backend_app.modules.creator_loop import (
    context_service as creator_context_service,
    editing_service as creator_editing_service,
    feedback_service as creator_feedback_service,
    handoff_service as creator_handoff_service,
    openfilm_service as creator_openfilm_service,
    repository as creator_repository,
)
from backend_app.modules.materials import motion_library
from backend_app.modules.own_content_review.service import review_published_content as review_published_content_core


def _build_creator_loop_services(get_db_path, base_dir):
    def _db():
        if get_db_path is None:
            raise ValueError("未配置数据库路径")
        return get_db_path()

    def _base():
        if base_dir is not None:
            return Path(base_dir)
        return Path(_db()).resolve().parent.parent

    def capture_idea(raw_input, title="", user_claim="", source_type="note", source_ref="", attachments=None):
        return creator_repository.capture_idea(
            _db(),
            raw_input=raw_input,
            title=title,
            user_claim=user_claim,
            source_type=source_type,
            source_ref=source_ref,
            attachments=attachments,
            created_by="mcp",
        )

    def list_ideas(status=None, limit=50):
        return {"items": creator_repository.list_ideas(_db(), status=status, limit=limit)}

    def get_creator_profile(category=None, include_experimental=True):
        return creator_context_service.get_creator_profile(
            _db(), category=category, include_experimental=include_experimental
        )

    def upsert_creator_rule(
        category, title, rule_text, rule_id=None, examples=None, scope="global", confidence="confirmed", active=True
    ):
        return creator_repository.upsert_creator_rule(
            _db(),
            category=category,
            title=title,
            rule_text=rule_text,
            rule_id=rule_id,
            examples=examples,
            scope=scope,
            confidence=confidence,
            active=active,
        )

    def search_creation_context(query="", idea_id=None, benchmark_video_ids=None, limit_per_source=5):
        return creator_context_service.search_creation_context(
            _db(),
            base_dir=_base(),
            query=query,
            idea_id=idea_id,
            benchmark_video_ids=benchmark_video_ids,
            limit_per_source=limit_per_source,
        )

    def create_creation_project(
        title, audience_problem="", user_claim="", selected_angle="", hypothesis="", idea_id="", project_id=None
    ):
        return creator_repository.create_creation_project(
            _db(),
            title=title,
            audience_problem=audience_problem,
            user_claim=user_claim,
            selected_angle=selected_angle,
            hypothesis=hypothesis,
            idea_id=idea_id,
            project_id=project_id,
            created_by="mcp",
        )

    def list_creation_projects(stage=None, limit=50):
        return {"items": creator_repository.list_creation_projects(_db(), stage=stage, limit=limit)}

    def get_creation_project(project_id, include_history=False):
        view = creator_repository.get_full_project_view(_db(), project_id, include_history=include_history)
        if not view:
            raise ValueError(f"项目不存在：{project_id}")
        view["deliveries"] = creator_feedback_service.get_project_deliveries(_base(), project_id)
        return view

    def add_project_evidence(
        project_id,
        source_type,
        claim_supported,
        author_or_origin="",
        source_ref_id="",
        excerpt="",
        timecode="",
        asset_path="",
        verification_status="unverified",
        fallback_action="",
        used_in_segment_id="",
    ):
        return creator_repository.add_project_evidence(
            _db(),
            project_id=project_id,
            source_type=source_type,
            claim_supported=claim_supported,
            author_or_origin=author_or_origin,
            source_ref_id=source_ref_id,
            excerpt=excerpt,
            timecode=timecode,
            asset_path=asset_path,
            verification_status=verification_status,
            fallback_action=fallback_action,
            used_in_segment_id=used_in_segment_id,
        )

    def save_script_version(
        project_id,
        full_text,
        segments=None,
        base_version=None,
        applied_rule_ids=None,
        applied_evidence_ids=None,
        missing_facts=None,
        estimated_total_sec=None,
        change_note="",
    ):
        structured = {
            "segments": segments or [],
            "missing_facts": missing_facts or [],
            "estimated_total_sec": estimated_total_sec,
        }
        return creator_repository.save_artifact_version(
            _db(),
            project_id=project_id,
            artifact_type="script",
            structured=structured,
            full_text=full_text,
            base_version=base_version,
            applied_rule_ids=applied_rule_ids,
            applied_evidence_ids=applied_evidence_ids,
            change_note=change_note,
            created_by="mcp",
        )

    def save_shoot_edit_plan(
        project_id, plan, base_version=None, applied_rule_ids=None, applied_evidence_ids=None, change_note=""
    ):
        return creator_repository.save_artifact_version(
            _db(),
            project_id=project_id,
            artifact_type="shoot_edit_plan",
            structured=plan,
            full_text="",
            base_version=base_version,
            applied_rule_ids=applied_rule_ids,
            applied_evidence_ids=applied_evidence_ids,
            change_note=change_note,
            created_by="mcp",
        )

    def export_production_handoff(project_id, output_dir=None):
        return creator_handoff_service.export_production_handoff(
            _db(), base_dir=_base(), project_id=project_id, output_dir=output_dir
        )

    def get_project_deliveries(project_id):
        return creator_feedback_service.get_project_deliveries(_base(), project_id)

    def bind_published_work(project_id, publish_status, own_video_id=None, unpublish_reason="", manual_metrics=None):
        return creator_feedback_service.bind_published_work(
            _db(),
            project_id=project_id,
            publish_status=publish_status,
            own_video_id=own_video_id,
            unpublish_reason=unpublish_reason,
            manual_metrics=manual_metrics,
        )

    def record_project_feedback(
        project_id,
        keep_next="",
        change_next="",
        experiment_next="",
        audience_comments=None,
        auto_attach_editing_issues=True,
    ):
        return creator_feedback_service.record_project_feedback(
            _db(),
            base_dir=_base(),
            project_id=project_id,
            keep_next=keep_next,
            change_next=change_next,
            experiment_next=experiment_next,
            audience_comments=audience_comments,
            auto_attach_editing_issues=auto_attach_editing_issues,
        )

    def propose_rule_updates(feedback_id, proposals):
        return creator_feedback_service.propose_rule_updates(_db(), feedback_id=feedback_id, proposals=proposals)

    def apply_rule_updates(feedback_id, decisions):
        return creator_feedback_service.apply_rule_updates(_db(), feedback_id=feedback_id, decisions=decisions)

    def openfilm_list_recent(limit=20):
        return creator_openfilm_service.list_recent_openfilm_projects(limit=limit)

    def openfilm_init_project(project_id, film_dir=None, open_studio=False):
        return creator_openfilm_service.init_openfilm_project(
            _db(), base_dir=_base(), project_id=project_id, film_dir=film_dir, open_studio=open_studio
        )

    def openfilm_open_project(project_id=None, film_dir=None, open_browser=True):
        resolved_dir = film_dir
        if not resolved_dir and project_id:
            row = creator_repository.get_creation_project_row(_db(), project_id)
            if row and row.get("openfilm_dir"):
                resolved_dir = row["openfilm_dir"]
        return creator_openfilm_service.open_in_openfilm_studio(
            film_dir=resolved_dir, open_browser=open_browser
        )

    def openfilm_render_and_sync(
        project_id,
        film_dir=None,
        video_path=None,
        version_id=None,
        version_label=None,
        cover_path=None,
        subtitle_path=None,
        render_args=None,
        issues=None,
        skip_render=False,
    ):
        return creator_openfilm_service.render_and_sync_openfilm(
            _db(),
            base_dir=_base(),
            project_id=project_id,
            film_dir=film_dir,
            video_path=video_path,
            version_id=version_id,
            version_label=version_label,
            cover_path=cover_path,
            subtitle_path=subtitle_path,
            render_args=render_args,
            issues=issues,
            skip_render=skip_render,
        )

    def openfilm_rough_cut_project(
        source_video,
        project_id=None,
        film_dir=None,
        title="",
        denoise=True,
        target_lufs=-14.0,
        remove_silence=True,
        silence_db=-32.0,
        min_silence_sec=0.45,
        pad_sec=0.10,
        transcribe=True,
        whisper_model=None,
        jump_cut_zoom=True,
        burn_captions_track=True,
        motion_overlays=None,
        render=False,
        open_studio=False,
    ):
        return creator_editing_service.rough_cut_to_openfilm(
            _db(),
            base_dir=_base(),
            source_video=source_video,
            project_id=project_id,
            film_dir=film_dir,
            title=title,
            denoise=denoise,
            target_lufs=target_lufs,
            remove_silence=remove_silence,
            silence_db=silence_db,
            min_silence_sec=min_silence_sec,
            pad_sec=pad_sec,
            transcribe=transcribe,
            whisper_model=whisper_model,
            jump_cut_zoom=jump_cut_zoom,
            burn_captions_track=burn_captions_track,
            motion_overlays=motion_overlays,
            render=render,
            open_studio=open_studio,
        )

    def openfilm_inspect_project(project_id=None, film_dir=None, target=None, full=False, loudness=None):
        return creator_editing_service.inspect_openfilm_project(
            _db(),
            project_id=project_id,
            film_dir=film_dir,
            target=target,
            full=full,
            loudness=loudness,
        )

    def openfilm_transcribe_video(source_video, output_srt=None, output_vtt=None, whisper_model=None):
        return creator_editing_service.transcribe_video_file(
            source_video=source_video,
            base_dir=_base(),
            output_srt=output_srt,
            output_vtt=output_vtt,
            whisper_model=whisper_model,
        )

    def motion_list_assets(category=None, query="", include_templates=True, limit=50):
        items = motion_library.list_assets(_db(), category=category, query=query, limit=limit)
        payload = {"items": items, "count": len(items)}
        if include_templates:
            payload["templates"] = motion_library.list_templates()
        return payload

    def motion_create_asset(
        name,
        template_id,
        category=None,
        description="",
        tags=None,
        width=None,
        height=None,
        duration=None,
        transparent_bg=True,
        params=None,
        custom_html="",
    ):
        return motion_library.create_asset(
            _db(),
            name=name,
            template_id=template_id,
            category=category,
            description=description,
            tags=tags,
            width=width,
            height=height,
            duration=duration,
            transparent_bg=transparent_bg,
            params=params,
            custom_html=custom_html,
        )

    def motion_export_openfilm_page(asset_id, film_dir=None, project_id=None, filename=None):
        return motion_library.export_to_openfilm_project(
            _db(),
            asset_id=asset_id,
            film_dir=film_dir,
            project_id=project_id,
            filename=filename,
        )

    def _summarize_diagnosis_report(item):
        report_obj = item.get("report") if isinstance(item.get("report"), dict) else {}
        return {
            "id": item.get("id"),
            "target_type": item.get("target_type"),
            "target_id": item.get("target_id"),
            "status": item.get("status"),
            "progress_percent": item.get("progress_percent"),
            "progress_message": item.get("progress_message"),
            "error_message": item.get("error_message"),
            "created_at": item.get("created_at"),
            "overall_score": report_obj.get("overall_score") or report_obj.get("score"),
            "summary": report_obj.get("executive_summary") or report_obj.get("summary") or report_obj.get("one_line_conclusion"),
        }

    def list_diagnosis_accounts(target_type="all", include_reports=True, report_limit=10):
        scope = str(target_type or "all").strip().lower()
        if scope not in ("all", "own", "benchmark"):
            raise ValueError("target_type 只能是 all、own 或 benchmark")
        db_path = _db()
        result = {"target_type": scope}
        if scope in ("all", "own"):
            result["own_user_accounts"] = account_diagnosis_repository.list_douyin_user_info_accounts(db_path)
            result["own_bound_accounts"] = account_diagnosis_repository.list_own_accounts(db_path)
        if scope in ("all", "benchmark"):
            result["benchmark_accounts"] = benchmark_repository.list_accounts(db_path)
        if include_reports:
            report_scope = None if scope == "all" else scope
            limit = max(1, min(int(report_limit or 10), 50))
            reports = account_diagnosis_repository.list_reports(db_path, target_type=report_scope, limit=limit)
            result["recent_reports"] = [_summarize_diagnosis_report(item) for item in reports]
        return result

    def get_account_diagnosis_facts(target_type, target_id):
        scope = str(target_type or "").strip().lower()
        if scope not in ("own", "benchmark"):
            raise ValueError("target_type 只能是 own 或 benchmark")
        tid = int(target_id)
        if scope == "own":
            return account_diagnosis_service.build_own_facts_payload(_db(), tid)
        return account_diagnosis_service.build_benchmark_facts_payload(_db(), tid)

    def run_account_diagnosis(target_type=None, target_id=None, report_id=None, report=None):
        db_path = _db()
        if report_id is not None:
            existing = account_diagnosis_repository.get_report(db_path, int(report_id))
            if not existing:
                raise ValueError(f"诊断报告不存在：{report_id}")
            return existing

        scope = str(target_type or "").strip().lower()
        if scope not in ("own", "benchmark"):
            raise ValueError("target_type 只能是 own 或 benchmark")
        if target_id is None:
            raise ValueError("缺少 target_id")
        tid = int(target_id)

        if report is not None:
            if not isinstance(report, dict):
                raise ValueError("report 必须是 JSON 对象")
            facts = (
                account_diagnosis_service.build_own_facts_payload(db_path, tid)
                if scope == "own"
                else account_diagnosis_service.build_benchmark_facts_payload(db_path, tid)
            )
            created_id = account_diagnosis_repository.create_report(
                db_path,
                scope,
                tid,
                "success",
                facts=facts,
                report=report,
                progress=100,
                message="诊断完成（由 Agent 写入）",
            )
            return account_diagnosis_repository.get_report(db_path, created_id)

        created_id = account_diagnosis_repository.create_report(
            db_path, scope, tid, "running", progress=5, message="任务已创建（MCP）"
        )

        def progress_cb(percent, message):
            account_diagnosis_repository.update_report_progress(
                db_path, created_id, progress=percent, message=message
            )

        account_diagnosis_service.run_diagnosis_task(
            db_path, {}, scope, tid, created_id, progress_cb
        )
        saved = account_diagnosis_repository.get_report(db_path, created_id)
        if saved and saved.get("status") == "failed":
            raise RuntimeError(saved.get("error_message") or "账号诊断失败")
        return saved

    return {
        "capture_idea": capture_idea,
        "list_ideas": list_ideas,
        "get_creator_profile": get_creator_profile,
        "upsert_creator_rule": upsert_creator_rule,
        "search_creation_context": search_creation_context,
        "create_creation_project": create_creation_project,
        "list_creation_projects": list_creation_projects,
        "get_creation_project": get_creation_project,
        "add_project_evidence": add_project_evidence,
        "save_script_version": save_script_version,
        "save_shoot_edit_plan": save_shoot_edit_plan,
        "export_production_handoff": export_production_handoff,
        "get_project_deliveries": get_project_deliveries,
        "bind_published_work": bind_published_work,
        "record_project_feedback": record_project_feedback,
        "propose_rule_updates": propose_rule_updates,
        "apply_rule_updates": apply_rule_updates,
        "openfilm_list_recent": openfilm_list_recent,
        "openfilm_init_project": openfilm_init_project,
        "openfilm_open_project": openfilm_open_project,
        "openfilm_render_and_sync": openfilm_render_and_sync,
        "openfilm_rough_cut_project": openfilm_rough_cut_project,
        "openfilm_inspect_project": openfilm_inspect_project,
        "openfilm_transcribe_video": openfilm_transcribe_video,
        "motion_list_assets": motion_list_assets,
        "motion_create_asset": motion_create_asset,
        "motion_export_openfilm_page": motion_export_openfilm_page,
        "list_diagnosis_accounts": list_diagnosis_accounts,
        "get_account_diagnosis_facts": get_account_diagnosis_facts,
        "run_account_diagnosis": run_account_diagnosis,
    }


def create_direct_mcp_handlers(db_path, base_dir=None):
    """Standalone MCP handler factory for direct-DB stdio mode (no Flask server required)."""
    db = Path(db_path)
    base = Path(base_dir) if base_dir is not None else db.resolve().parent.parent

    def list_benchmark_videos(account_id, page=1, page_size=20):
        videos = benchmark_repository.list_videos(db, account_id)
        page = max(1, int(page or 1))
        page_size = max(1, min(int(page_size or 20), 100))
        start = (page - 1) * page_size
        end = start + page_size
        return {
            "items": videos[start:end],
            "page": page,
            "page_size": page_size,
            "total": len(videos),
        }

    services = {
        "list_benchmark_videos": list_benchmark_videos,
        **_build_creator_loop_services(lambda: db, base),
    }
    return lambda: create_tool_handlers(services)


def create_mcp_handlers(
    get_db_path, latest_douyin_cookie_file, sync_one_douyin_benchmark,
    generate_douyin_video_analysis, save_douyin_video_analysis,
    load_idea_radar_video, start_idea_radar_pipeline, generate_identity_script,
    list_all_own_douyin_videos, publish_video_payload, base_dir=None,
):
    def collect_douyin_account(homepage_url, max_videos=20):
        cookie_file = latest_douyin_cookie_file()
        return sync_one_douyin_benchmark(homepage_url, cookie_file, max_videos=max_videos)

    def list_benchmark_videos(account_id, page=1, page_size=20):
        videos = benchmark_repository.list_videos(get_db_path(), account_id)
        page = max(1, int(page or 1))
        page_size = max(1, min(int(page_size or 20), 100))
        start = (page - 1) * page_size
        end = start + page_size
        return {
            "items": videos[start:end],
            "page": page,
            "page_size": page_size,
            "total": len(videos),
        }

    def analyze_benchmark_video(video_id, force=False):
        video = benchmark_repository.get_video(get_db_path(), video_id)
        if not video:
            raise ValueError("作品不存在")
        existing = benchmark_repository.get_analysis(get_db_path(), video_id)
        if existing and not force and not is_douyin_analysis_stale(existing, video):
            return parse_douyin_video_analysis(existing)
        analysis = generate_douyin_video_analysis(video)
        save_douyin_video_analysis(video_id, analysis)
        return parse_douyin_video_analysis(benchmark_repository.get_analysis(get_db_path(), video_id))

    def run_idea_radar(video_id, target_direction="AI 生产系统研究员", force=False, force_transcription=False):
        if not load_idea_radar_video(video_id):
            raise ValueError("作品不存在")
        return start_idea_radar_pipeline(
            video_id,
            target_direction,
            force=force,
            force_transcription=force_transcription,
        )

    def generate_my_script(identity_profile, radar_result, benchmark_analysis=None):
        return generate_identity_script(identity_profile, radar_result, benchmark_analysis or {})

    def review_published_content(work_id=None, limit=50):
        videos = list_all_own_douyin_videos(limit)
        if work_id is not None:
            videos = [video for video in videos if str(video.get("id")) == str(work_id)]
        return review_published_content_core(videos)

    def publish_video(**kwargs):
        return publish_video_payload(kwargs)

    services = {
        "collect_douyin_account": collect_douyin_account,
        "list_benchmark_videos": list_benchmark_videos,
        "analyze_benchmark_video": analyze_benchmark_video,
        "run_idea_radar": run_idea_radar,
        "generate_my_script": generate_my_script,
        "review_published_content": review_published_content,
        "publish_video": publish_video,
        **_build_creator_loop_services(get_db_path, base_dir),
    }

    return lambda: create_tool_handlers(services)
