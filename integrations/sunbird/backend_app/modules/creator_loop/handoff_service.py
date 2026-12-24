import json
from datetime import datetime, timezone
from pathlib import Path

from . import repository


def _render_shoot_list_markdown(project, plan_artifact, evidences):
    plan = (plan_artifact or {}).get("structured") or {}
    lines = [
        f"# 拍摄清单｜{project['title']}",
        "",
        f"- **项目 ID**: `{project['project_id']}`",
        f"- **观众问题**: {project.get('audience_problem') or '未填写'}",
        f"- **核心判断**: {project.get('user_claim') or project.get('selected_angle') or '未填写'}",
    ]
    if project.get("hypothesis"):
        lines.append(f"- **本条只验证一件事**: {project['hypothesis']}")
    lines.append("")

    groups = plan.get("shooting_groups") or []
    if groups:
        lines.append("## 1. 按场景合并的拍摄任务")
        for idx, grp in enumerate(groups, 1):
            name = grp.get("group") or f"场景 {idx}"
            status = grp.get("status") or "todo"
            lines.append(f"### {idx}. {name}（{status}）")
            if grp.get("segment_ids"):
                lines.append(f"- 覆盖口播段：{', '.join(grp['segment_ids'])}")
            for item in grp.get("items") or []:
                req = "必拍" if item.get("required", True) else "可选"
                asset = f" → `{item['asset_path']}`" if item.get("asset_path") else ""
                note = f"（{item['note']}）" if item.get("note") else ""
                lines.append(f"- [{req}] {item.get('label', '未命名镜头')}{asset}{note}")
            if grp.get("note"):
                lines.append(f"- 说明：{grp['note']}")
            lines.append("")

    segment_shots = plan.get("segment_shots") or []
    if segment_shots:
        lines.append("## 2. 逐段画面与兜底方案")
        for shot in segment_shots:
            seg_id = shot.get("segment_id", "-")
            mode = shot.get("visual_mode", "person")
            inst = shot.get("instruction", "")
            fallback = shot.get("fallback") or "回真人口播"
            assets = ", ".join(shot.get("asset_labels") or [])
            asset_part = f"｜素材：`{assets}`" if assets else ""
            lines.append(f"- **{seg_id}** [{mode}] {inst}{asset_part}｜缺失兜底：{fallback}")
        lines.append("")

    cover = plan.get("cover_spec") or {}
    if cover:
        lines.append("## 3. 封面要求")
        if cover.get("headline"):
            lines.append(f"- 标题：{cover['headline']}")
        if cover.get("layout"):
            lines.append(f"- 构图：{cover['layout']}")
        lines.append("")

    checks = plan.get("preflight_checks") or []
    if checks:
        lines.append("## 4. 历史避坑检查")
        for chk in checks:
            text = chk.get("check") if isinstance(chk, dict) else str(chk)
            lines.append(f"- [ ] {text}")
        lines.append("")

    forbidden = plan.get("forbidden_items") or []
    if forbidden:
        lines.append("## 5. 禁止内容")
        for item in forbidden:
            lines.append(f"- {item}")
        lines.append("")

    missing_ev = [e for e in evidences if e.get("verification_status") != "verified"]
    if missing_ev:
        lines.append("## 6. 未核验 / 缺失证据提醒")
        for ev in missing_ev:
            fb = ev.get("fallback_action") or "回真人口播，不编造数据"
            lines.append(f"- [{ev['verification_status']}] {ev['claim_supported']} → 替代方案：{fb}")
        lines.append("")

    return "\n".join(lines).strip() + "\n"


def export_production_handoff(db_path, base_dir, project_id, output_dir=None):
    """Export teleprompter.txt, shoot-list.md, and editing-brief.json for external shooting & editing."""
    view = repository.get_full_project_view(db_path, project_id, include_history=False)
    if not view:
        raise ValueError(f"项目不存在：{project_id}")
    project = view["project"]
    script_artifact = view["current_script"]
    plan_artifact = view["current_plan"]
    evidences = view["evidences"]
    if not script_artifact:
        raise ValueError("该项目尚未保存口播稿，无法导出拍剪交接包")

    script_ver = script_artifact["version_no"]
    plan_ver = plan_artifact["version_no"] if plan_artifact else 0
    if output_dir:
        target = Path(output_dir).expanduser().resolve()
    else:
        target = Path(base_dir).expanduser().resolve() / "handoffs" / project_id / f"s{script_ver}-p{plan_ver}"
    target.mkdir(parents=True, exist_ok=True)

    teleprompter_text = script_artifact["full_text"].strip() + "\n"
    shoot_list_md = _render_shoot_list_markdown(project, plan_artifact, evidences)

    plan_struct = (plan_artifact or {}).get("structured") or {}
    script_struct = script_artifact.get("structured") or {}
    editing_brief = {
        "schemaVersion": 1,
        "exportedAt": datetime.now(timezone.utc).isoformat(),
        "projectId": project["project_id"],
        "title": project["title"],
        "audienceProblem": project.get("audience_problem", ""),
        "userClaim": project.get("user_claim", ""),
        "selectedAngle": project.get("selected_angle", ""),
        "hypothesis": project.get("hypothesis", ""),
        "scriptVersion": script_ver,
        "planVersion": plan_ver,
        "fullText": script_artifact["full_text"],
        "segments": script_struct.get("segments", []),
        "missingFacts": script_struct.get("missing_facts", []),
        "appliedRuleIds": script_artifact.get("applied_rule_ids", []),
        "evidences": evidences,
        "shootingGroups": plan_struct.get("shooting_groups", []),
        "segmentShots": plan_struct.get("segment_shots", []),
        "coverSpec": plan_struct.get("cover_spec", {}),
        "preflightChecks": plan_struct.get("preflight_checks", []),
        "forbiddenItems": plan_struct.get("forbidden_items", []),
    }

    teleprompter_path = target / "teleprompter.txt"
    shoot_list_path = target / "shoot-list.md"
    brief_path = target / "editing-brief.json"

    teleprompter_path.write_text(teleprompter_text, encoding="utf-8")
    shoot_list_path.write_text(shoot_list_md, encoding="utf-8")
    brief_path.write_text(json.dumps(editing_brief, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    if project["stage"] in {"topic", "evidence", "script", "plan"}:
        repository.update_creation_project(db_path, project_id, stage="producing")

    return {
        "project_id": project_id,
        "output_dir": str(target),
        "files": {
            "teleprompter": str(teleprompter_path),
            "shoot_list": str(shoot_list_path),
            "editing_brief": str(brief_path),
        },
        "teleprompter_text": teleprompter_text,
        "shoot_list_md": shoot_list_md,
        "editing_brief": editing_brief,
    }
