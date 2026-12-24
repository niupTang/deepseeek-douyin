import uuid
from pathlib import Path

from backend_app.common.database import connect
from backend_app.modules.codex_video_projects.store import read_record, registry, valid_id

from . import repository


def get_project_deliveries(base_dir, project_id):
    """Read synced external-editing deliveries and issues for a given project_id."""
    if not base_dir or not valid_id(project_id):
        return {"project_id": project_id, "versions": [], "open_issues": [], "resolved_issues": []}
    project_dir = registry(base_dir) / project_id
    if not project_dir.is_dir() or project_dir.is_symlink():
        return {"project_id": project_id, "versions": [], "open_issues": [], "resolved_issues": []}
    records = []
    for version_dir in project_dir.iterdir():
        if valid_id(version_dir.name) and version_dir.is_dir():
            record = read_record(version_dir)
            if record:
                records.append(record)
    records.sort(key=lambda r: (r["version"]["createdAt"], r["version"]["id"]), reverse=True)
    versions = []
    open_issues = []
    resolved_issues = []
    for record in records:
        ver = dict(record["version"])
        versions.append(ver)
    if records:
        for issue in records[0]["version"].get("issues", []):
            entry = {
                "version_id": records[0]["version"]["id"],
                "version_label": records[0]["version"]["label"],
                **issue,
            }
            if issue.get("status") == "open":
                open_issues.append(entry)
            else:
                resolved_issues.append(entry)
    return {
        "project_id": project_id,
        "versions": versions,
        "open_issues": open_issues,
        "resolved_issues": resolved_issues,
    }


def _load_own_video_metrics(db_path, own_video_id):
    with connect(Path(db_path)) as conn:
        exists = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='douyin_own_videos'"
        ).fetchone()
        if not exists:
            return None
        has_metrics = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='douyin_own_video_metrics'"
        ).fetchone()
        if has_metrics:
            row = conn.execute(
                """
                SELECT v.id, v.title, v.video_url, v.published_at,
                       m.play_count, m.completion_rate, m.five_sec_completion_rate,
                       m.cover_click_rate, m.two_sec_bounce_rate, m.avg_play_duration,
                       m.like_count, m.share_count, m.comment_count, m.collect_count,
                       m.follower_delta, m.updated_at AS metrics_updated_at
                FROM douyin_own_videos v
                LEFT JOIN douyin_own_video_metrics m ON m.video_id = v.id
                WHERE v.id = ?
                """,
                (int(own_video_id),),
            ).fetchone()
        else:
            row = conn.execute(
                "SELECT id, title, video_url, published_at FROM douyin_own_videos WHERE id = ?",
                (int(own_video_id),),
            ).fetchone()
    return dict(row) if row else None


def bind_published_work(
    db_path,
    project_id,
    publish_status,
    own_video_id=None,
    unpublish_reason="",
    manual_metrics=None,
):
    """Bind a project to a published own video or record explicit unpublished reason."""
    project = repository.get_creation_project_row(db_path, project_id)
    if not project:
        raise ValueError(f"项目不存在：{project_id}")
    publish_status = str(publish_status or "").strip()
    if publish_status not in repository.VALID_PUBLISH_STATUSES:
        raise ValueError(f"publish_status 必须是 {sorted(repository.VALID_PUBLISH_STATUSES)} 之一")

    snapshot = {}
    resolved_video_id = ""
    if publish_status == "unpublished":
        reason = str(unpublish_reason or "").strip()
        if not reason:
            raise ValueError("未发布时请填写 unpublish_reason（例如：观点不成立、缺素材、表达不满意、时机已过、其他）")
        repository.update_creation_project(db_path, project_id, stage="dropped", drop_reason=reason)
    else:
        if own_video_id is not None and str(own_video_id).strip():
            resolved_video_id = str(own_video_id).strip()
            if resolved_video_id.isdigit():
                row = _load_own_video_metrics(db_path, int(resolved_video_id))
                if row:
                    snapshot = {k: v for k, v in row.items() if v is not None}
        if isinstance(manual_metrics, dict) and manual_metrics:
            snapshot.update(manual_metrics)
        has_any_metric = any(
            snapshot.get(k) is not None
            for k in ("play_count", "like_count", "completion_rate", "comment_count", "share_count")
        )
        if publish_status == "published" and not has_any_metric:
            publish_status = "published_no_metrics"
        repository.update_creation_project(
            db_path,
            project_id,
            stage="published",
            own_video_id=resolved_video_id,
            drop_reason="",
        )

    feedback = repository.upsert_project_feedback(
        db_path,
        project_id,
        publish_status=publish_status,
        unpublish_reason=unpublish_reason if publish_status == "unpublished" else "",
        own_video_id=resolved_video_id,
        metrics_snapshot=snapshot,
    )
    return {
        "project": repository.get_creation_project_row(db_path, project_id),
        "feedback": feedback,
    }


def record_project_feedback(
    db_path,
    base_dir,
    project_id,
    keep_next="",
    change_next="",
    experiment_next="",
    audience_comments=None,
    auto_attach_editing_issues=True,
):
    """Record 3-line review + audience comments + synced editing issues (K)."""
    project = repository.get_creation_project_row(db_path, project_id)
    if not project:
        raise ValueError(f"项目不存在：{project_id}")
    comments = audience_comments if isinstance(audience_comments, list) else None
    editing_issues = None
    if auto_attach_editing_issues:
        deliveries = get_project_deliveries(base_dir, project_id)
        editing_issues = deliveries["open_issues"] + deliveries["resolved_issues"]
    feedback = repository.upsert_project_feedback(
        db_path,
        project_id,
        audience_comments=comments,
        editing_issues=editing_issues,
        keep_next=keep_next,
        change_next=change_next,
        experiment_next=experiment_next,
    )
    if project["stage"] != "dropped":
        repository.update_creation_project(db_path, project_id, stage="reviewed")
    return feedback


def propose_rule_updates(db_path, feedback_id, proposals):
    """Stage proposed updates to creator_profile_rules (L); never mutates D until approved."""
    feedback = repository.get_feedback(db_path, feedback_id)
    if not feedback:
        raise ValueError(f"复盘记录不存在：{feedback_id}")
    if not isinstance(proposals, list) or not proposals:
        raise ValueError("proposals 必须是非空数组")

    existing = list(feedback.get("proposed_rule_updates") or [])
    added = []
    for raw in proposals:
        if not isinstance(raw, dict):
            raise ValueError("每条提案必须是对象")
        action = str(raw.get("action") or "create").strip()
        if action not in repository.VALID_PROPOSAL_ACTIONS:
            raise ValueError(f"action 必须是 {sorted(repository.VALID_PROPOSAL_ACTIONS)} 之一")
        rule = raw.get("rule") or {}
        if not isinstance(rule, dict):
            raise ValueError("提案中的 rule 必须是对象")
        if action in {"create", "update"}:
            cat = str(rule.get("category") or "").strip()
            if cat not in repository.VALID_RULE_CATEGORIES:
                raise ValueError(f"rule.category 必须是 {sorted(repository.VALID_RULE_CATEGORIES)} 之一")
            if not str(rule.get("title") or "").strip() or not str(rule.get("rule_text") or "").strip():
                raise ValueError("create/update 提案必须包含 rule.title 和 rule.rule_text")
        elif action == "disable":
            if not str(rule.get("id") or "").strip():
                raise ValueError("disable 提案必须包含 rule.id")
        proposal = {
            "proposal_id": str(raw.get("proposal_id") or f"prop_{uuid.uuid4().hex[:8]}"),
            "action": action,
            "rule": rule,
            "reason": str(raw.get("reason") or "").strip(),
            "status": "pending",
        }
        existing.append(proposal)
        added.append(proposal)

    updated = repository.upsert_project_feedback(
        db_path,
        feedback["project_id"],
        feedback_id=feedback_id,
        proposed_rule_updates=existing,
    )
    return {
        "feedback_id": feedback_id,
        "added": added,
        "all_proposals": updated["proposed_rule_updates"],
    }


def apply_rule_updates(db_path, feedback_id, decisions):
    """Apply user-approved rule proposals into creator_profile_rules (L -> D)."""
    feedback = repository.get_feedback(db_path, feedback_id)
    if not feedback:
        raise ValueError(f"复盘记录不存在：{feedback_id}")
    if not isinstance(decisions, list) or not decisions:
        raise ValueError("decisions 必须是非空数组")

    decision_map = {}
    for item in decisions:
        if not isinstance(item, dict):
            raise ValueError("每条决策必须是对象")
        pid = str(item.get("proposal_id") or "").strip()
        dec = str(item.get("decision") or "").strip()
        if not pid or dec not in {"approved", "rejected"}:
            raise ValueError("每条决策必须包含 proposal_id 和 decision ('approved'|'rejected')")
        decision_map[pid] = dec

    proposals = list(feedback.get("proposed_rule_updates") or [])
    applied_rules = []
    rejected_ids = []
    matched = set()

    for proposal in proposals:
        pid = proposal.get("proposal_id")
        if pid not in decision_map:
            continue
        matched.add(pid)
        decision = decision_map[pid]
        if proposal.get("status") != "pending":
            continue
        proposal["status"] = decision
        if decision == "rejected":
            rejected_ids.append(pid)
            continue
        action = proposal["action"]
        rule = proposal["rule"]
        if action == "disable":
            updated_rule = repository.disable_creator_rule(
                db_path,
                rule["id"],
                source_feedback_id=feedback_id,
            )
            applied_rules.append(updated_rule)
        else:
            updated_rule = repository.upsert_creator_rule(
                db_path,
                category=rule["category"],
                title=rule["title"],
                rule_text=rule["rule_text"],
                rule_id=rule.get("id"),
                examples=rule.get("examples") or [],
                scope=rule.get("scope") or "global",
                confidence=rule.get("confidence") or "confirmed",
                source_feedback_id=feedback_id,
                active=True,
            )
            proposal["applied_rule_id"] = updated_rule["id"]
            applied_rules.append(updated_rule)

    missing = sorted(set(decision_map.keys()) - matched)
    if missing:
        raise ValueError(f"未找到以下 proposal_id：{', '.join(missing)}")

    updated_feedback = repository.upsert_project_feedback(
        db_path,
        feedback["project_id"],
        feedback_id=feedback_id,
        proposed_rule_updates=proposals,
    )
    return {
        "feedback_id": feedback_id,
        "applied_rules": applied_rules,
        "rejected_ids": rejected_ids,
        "proposals": updated_feedback["proposed_rule_updates"],
    }
