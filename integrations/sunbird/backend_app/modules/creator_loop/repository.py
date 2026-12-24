import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from backend_app.common.database import connect

PROJECT_ID_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,79}\Z")
TIMECODE_LINE_RE = re.compile(r"(?:^|\n)\s*\d{1,2}:\d{2}(?::\d{2})?(?:\s*[-–—~]\s*\d{1,2}:\d{2}(?::\d{2})?)?")

VALID_IDEA_SOURCES = {"note", "link", "video", "benchmark_video", "idea_radar"}
VALID_IDEA_STATUSES = {"inbox", "selected", "archived"}
VALID_RULE_CATEGORIES = {
    "positioning",
    "voice_style",
    "opening_rule",
    "structure_rule",
    "shooting_rule",
    "editing_pitfall",
    "taboo",
}
VALID_RULE_CONFIDENCES = {"confirmed", "experimental"}
VALID_PROJECT_STAGES = {
    "topic",
    "evidence",
    "script",
    "plan",
    "producing",
    "published",
    "reviewed",
    "dropped",
}
VALID_EVIDENCE_SOURCES = {
    "own_experience",
    "own_material",
    "own_video",
    "benchmark_video",
    "benchmark_transcript",
    "external_fact",
}
VALID_VERIFICATION_STATUSES = {"verified", "unverified", "missing"}
VALID_ARTIFACT_TYPES = {"script", "shoot_edit_plan"}
VALID_PUBLISH_STATUSES = {"unpublished", "published_no_metrics", "published"}
VALID_PROPOSAL_ACTIONS = {"create", "update", "disable"}
VALID_PROPOSAL_STATUSES = {"pending", "approved", "rejected"}


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _new_id(prefix):
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"{prefix}_{stamp}_{uuid.uuid4().hex[:8]}"


def _slug_project_id(title="", explicit=None):
    if explicit is not None and str(explicit).strip():
        candidate = str(explicit).strip().lower()
        if not PROJECT_ID_RE.fullmatch(candidate):
            raise ValueError("project_id 只接受小写字母、数字、下划线或连字符，长度 1–80")
        return candidate
    ascii_part = re.sub(r"[^a-z0-9]+", "-", str(title or "").lower()).strip("-")[:32]
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    suffix = uuid.uuid4().hex[:6]
    candidate = f"{ascii_part}-{stamp}-{suffix}" if ascii_part else f"proj-{stamp}-{suffix}"
    return candidate[:80]


def _json_dumps(value):
    return json.dumps(value, ensure_ascii=False)


def _json_loads(raw, fallback):
    if raw is None or raw == "":
        return fallback
    if not isinstance(raw, str):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return fallback


def ensure_tables(db_path):
    with connect(Path(db_path)) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        cursor = conn.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS creator_ideas (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL DEFAULT '',
                raw_input TEXT NOT NULL,
                user_claim TEXT NOT NULL DEFAULT '',
                source_type TEXT NOT NULL DEFAULT 'note',
                source_ref TEXT NOT NULL DEFAULT '',
                attachments_json TEXT NOT NULL DEFAULT '[]',
                status TEXT NOT NULL DEFAULT 'inbox',
                created_by TEXT NOT NULL DEFAULT 'mcp',
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS creator_profile_rules (
                id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                title TEXT NOT NULL,
                rule_text TEXT NOT NULL,
                examples_json TEXT NOT NULL DEFAULT '[]',
                scope TEXT NOT NULL DEFAULT 'global',
                confidence TEXT NOT NULL DEFAULT 'confirmed',
                source_feedback_id TEXT NOT NULL DEFAULT '',
                version INTEGER NOT NULL DEFAULT 1,
                active INTEGER NOT NULL DEFAULT 1,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS creation_projects (
                project_id TEXT PRIMARY KEY,
                idea_id TEXT NOT NULL DEFAULT '',
                title TEXT NOT NULL,
                audience_problem TEXT NOT NULL DEFAULT '',
                user_claim TEXT NOT NULL DEFAULT '',
                selected_angle TEXT NOT NULL DEFAULT '',
                hypothesis TEXT NOT NULL DEFAULT '',
                stage TEXT NOT NULL DEFAULT 'topic',
                drop_reason TEXT NOT NULL DEFAULT '',
                current_script_version INTEGER NOT NULL DEFAULT 0,
                current_plan_version INTEGER NOT NULL DEFAULT 0,
                own_video_id TEXT NOT NULL DEFAULT '',
                openfilm_dir TEXT NOT NULL DEFAULT '',
                created_by TEXT NOT NULL DEFAULT 'mcp',
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        proj_columns = {row[1] for row in cursor.execute("PRAGMA table_info(creation_projects)").fetchall()}
        if "openfilm_dir" not in proj_columns:
            cursor.execute("ALTER TABLE creation_projects ADD COLUMN openfilm_dir TEXT NOT NULL DEFAULT ''")
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS creation_evidences (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                source_type TEXT NOT NULL,
                source_ref_id TEXT NOT NULL DEFAULT '',
                author_or_origin TEXT NOT NULL DEFAULT '',
                claim_supported TEXT NOT NULL,
                excerpt TEXT NOT NULL DEFAULT '',
                timecode TEXT NOT NULL DEFAULT '',
                asset_path TEXT NOT NULL DEFAULT '',
                verification_status TEXT NOT NULL DEFAULT 'unverified',
                fallback_action TEXT NOT NULL DEFAULT '',
                used_in_segment_id TEXT NOT NULL DEFAULT '',
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES creation_projects(project_id) ON DELETE CASCADE
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS creation_artifacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                project_id TEXT NOT NULL,
                artifact_type TEXT NOT NULL,
                version_no INTEGER NOT NULL,
                base_version INTEGER NOT NULL DEFAULT 0,
                is_conflict_branch INTEGER NOT NULL DEFAULT 0,
                full_text TEXT NOT NULL DEFAULT '',
                structured_json TEXT NOT NULL,
                applied_rule_ids_json TEXT NOT NULL DEFAULT '[]',
                applied_evidence_ids_json TEXT NOT NULL DEFAULT '[]',
                change_note TEXT NOT NULL DEFAULT '',
                created_by TEXT NOT NULL DEFAULT 'mcp',
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(project_id, artifact_type, version_no),
                FOREIGN KEY (project_id) REFERENCES creation_projects(project_id) ON DELETE CASCADE
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS creation_feedbacks (
                id TEXT PRIMARY KEY,
                project_id TEXT NOT NULL,
                publish_status TEXT NOT NULL DEFAULT 'unpublished',
                unpublish_reason TEXT NOT NULL DEFAULT '',
                own_video_id TEXT NOT NULL DEFAULT '',
                metrics_snapshot_json TEXT NOT NULL DEFAULT '{}',
                audience_comments_json TEXT NOT NULL DEFAULT '[]',
                editing_issues_json TEXT NOT NULL DEFAULT '[]',
                keep_next TEXT NOT NULL DEFAULT '',
                change_next TEXT NOT NULL DEFAULT '',
                experiment_next TEXT NOT NULL DEFAULT '',
                proposed_rule_updates_json TEXT NOT NULL DEFAULT '[]',
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (project_id) REFERENCES creation_projects(project_id) ON DELETE CASCADE
            )
            """
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_creator_ideas_status ON creator_ideas(status, updated_at)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_creator_rules_active ON creator_profile_rules(active, category)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_creation_projects_stage ON creation_projects(stage, updated_at)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_creation_evidences_proj ON creation_evidences(project_id)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_creation_artifacts_proj ON creation_artifacts(project_id, artifact_type, version_no)"
        )
        cursor.execute(
            "CREATE INDEX IF NOT EXISTS idx_creation_feedbacks_proj ON creation_feedbacks(project_id, updated_at)"
        )
        conn.commit()


# ---------- Row parsers ----------

def _parse_idea(row):
    if not row:
        return None
    item = dict(row)
    item["attachments"] = _json_loads(item.pop("attachments_json", "[]"), [])
    return item


def _parse_rule(row):
    if not row:
        return None
    item = dict(row)
    item["examples"] = _json_loads(item.pop("examples_json", "[]"), [])
    item["active"] = bool(item.get("active", 1))
    return item


def _parse_project(row):
    if not row:
        return None
    return dict(row)


def _parse_evidence(row):
    if not row:
        return None
    return dict(row)


def _parse_artifact(row):
    if not row:
        return None
    item = dict(row)
    item["is_conflict_branch"] = bool(item.get("is_conflict_branch", 0))
    item["structured"] = _json_loads(item.pop("structured_json", "{}"), {})
    item["applied_rule_ids"] = _json_loads(item.pop("applied_rule_ids_json", "[]"), [])
    item["applied_evidence_ids"] = _json_loads(item.pop("applied_evidence_ids_json", "[]"), [])
    return item


def _parse_feedback(row):
    if not row:
        return None
    item = dict(row)
    item["metrics_snapshot"] = _json_loads(item.pop("metrics_snapshot_json", "{}"), {})
    item["audience_comments"] = _json_loads(item.pop("audience_comments_json", "[]"), [])
    item["editing_issues"] = _json_loads(item.pop("editing_issues_json", "[]"), [])
    item["proposed_rule_updates"] = _json_loads(item.pop("proposed_rule_updates_json", "[]"), [])
    return item


# ---------- A: creator_ideas ----------

def capture_idea(
    db_path,
    raw_input,
    title="",
    user_claim="",
    source_type="note",
    source_ref="",
    attachments=None,
    created_by="mcp",
):
    ensure_tables(db_path)
    text = str(raw_input or "").strip()
    if not text:
        raise ValueError("raw_input 不能为空")
    source_type = str(source_type or "note").strip()
    if source_type not in VALID_IDEA_SOURCES:
        raise ValueError(f"source_type 必须是 {sorted(VALID_IDEA_SOURCES)} 之一")
    attachments = attachments if isinstance(attachments, list) else []
    idea_id = _new_id("idea")
    now = _now_iso()
    title_text = str(title or "").strip() or text.splitlines()[0][:60]
    with connect(Path(db_path)) as conn:
        conn.execute(
            """
            INSERT INTO creator_ideas
                (id, title, raw_input, user_claim, source_type, source_ref, attachments_json, status, created_by, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'inbox', ?, ?, ?)
            """,
            (
                idea_id,
                title_text,
                text,
                str(user_claim or "").strip(),
                source_type,
                str(source_ref or "").strip(),
                _json_dumps(attachments),
                str(created_by or "mcp").strip(),
                now,
                now,
            ),
        )
        conn.commit()
    return get_idea(db_path, idea_id)


def get_idea(db_path, idea_id):
    ensure_tables(db_path)
    with connect(Path(db_path)) as conn:
        row = conn.execute("SELECT * FROM creator_ideas WHERE id = ?", (idea_id,)).fetchone()
    return _parse_idea(row)


def list_ideas(db_path, status=None, limit=50):
    ensure_tables(db_path)
    limit = max(1, min(int(limit or 50), 200))
    params = []
    where = ""
    if status:
        status = str(status).strip()
        if status not in VALID_IDEA_STATUSES:
            raise ValueError(f"status 必须是 {sorted(VALID_IDEA_STATUSES)} 之一")
        where = "WHERE status = ?"
        params.append(status)
    params.append(limit)
    with connect(Path(db_path)) as conn:
        rows = conn.execute(
            f"SELECT * FROM creator_ideas {where} ORDER BY updated_at DESC, rowid DESC LIMIT ?",
            params,
        ).fetchall()
    return [_parse_idea(row) for row in rows]


def update_idea_status(db_path, idea_id, status):
    ensure_tables(db_path)
    if status not in VALID_IDEA_STATUSES:
        raise ValueError(f"status 必须是 {sorted(VALID_IDEA_STATUSES)} 之一")
    with connect(Path(db_path)) as conn:
        conn.execute(
            "UPDATE creator_ideas SET status = ?, updated_at = ? WHERE id = ?",
            (status, _now_iso(), idea_id),
        )
        conn.commit()
    return get_idea(db_path, idea_id)


# ---------- D: creator_profile_rules ----------

def get_creator_rule(db_path, rule_id):
    ensure_tables(db_path)
    with connect(Path(db_path)) as conn:
        row = conn.execute(
            "SELECT * FROM creator_profile_rules WHERE id = ?",
            (rule_id,),
        ).fetchone()
    return _parse_rule(row)


def list_creator_rules(db_path, category=None, include_experimental=True, include_inactive=False):
    ensure_tables(db_path)
    clauses = []
    params = []
    if not include_inactive:
        clauses.append("active = 1")
    if category:
        category = str(category).strip()
        if category not in VALID_RULE_CATEGORIES:
            raise ValueError(f"category 必须是 {sorted(VALID_RULE_CATEGORIES)} 之一")
        clauses.append("category = ?")
        params.append(category)
    if not include_experimental:
        clauses.append("confidence = 'confirmed'")
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with connect(Path(db_path)) as conn:
        rows = conn.execute(
            f"SELECT * FROM creator_profile_rules {where} ORDER BY category ASC, confidence ASC, updated_at DESC",
            params,
        ).fetchall()
    return [_parse_rule(row) for row in rows]


def upsert_creator_rule(
    db_path,
    category,
    title,
    rule_text,
    rule_id=None,
    examples=None,
    scope="global",
    confidence="confirmed",
    source_feedback_id="",
    active=True,
):
    ensure_tables(db_path)
    category = str(category or "").strip()
    if category not in VALID_RULE_CATEGORIES:
        raise ValueError(f"category 必须是 {sorted(VALID_RULE_CATEGORIES)} 之一")
    title = str(title or "").strip()
    rule_text = str(rule_text or "").strip()
    if not title or not rule_text:
        raise ValueError("title 和 rule_text 均不能为空")
    confidence = str(confidence or "confirmed").strip()
    if confidence not in VALID_RULE_CONFIDENCES:
        raise ValueError(f"confidence 必须是 {sorted(VALID_RULE_CONFIDENCES)} 之一")
    examples = examples if isinstance(examples, list) else []
    now = _now_iso()
    rid = str(rule_id or "").strip() or _new_id("rule")
    existing = get_creator_rule(db_path, rid)
    with connect(Path(db_path)) as conn:
        if existing:
            conn.execute(
                """
                UPDATE creator_profile_rules
                SET category = ?, title = ?, rule_text = ?, examples_json = ?,
                    scope = ?, confidence = ?, source_feedback_id = ?,
                    version = version + 1, active = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    category,
                    title,
                    rule_text,
                    _json_dumps(examples),
                    str(scope or "global").strip(),
                    confidence,
                    str(source_feedback_id or existing.get("source_feedback_id") or "").strip(),
                    1 if active else 0,
                    now,
                    rid,
                ),
            )
        else:
            conn.execute(
                """
                INSERT INTO creator_profile_rules
                    (id, category, title, rule_text, examples_json, scope, confidence,
                     source_feedback_id, version, active, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?)
                """,
                (
                    rid,
                    category,
                    title,
                    rule_text,
                    _json_dumps(examples),
                    str(scope or "global").strip(),
                    confidence,
                    str(source_feedback_id or "").strip(),
                    1 if active else 0,
                    now,
                    now,
                ),
            )
        conn.commit()
    return get_creator_rule(db_path, rid)


def disable_creator_rule(db_path, rule_id, source_feedback_id=""):
    ensure_tables(db_path)
    existing = get_creator_rule(db_path, rule_id)
    if not existing:
        raise ValueError(f"规则不存在：{rule_id}")
    with connect(Path(db_path)) as conn:
        conn.execute(
            """
            UPDATE creator_profile_rules
            SET active = 0, source_feedback_id = ?, version = version + 1, updated_at = ?
            WHERE id = ?
            """,
            (str(source_feedback_id or existing.get("source_feedback_id") or ""), _now_iso(), rule_id),
        )
        conn.commit()
    return get_creator_rule(db_path, rule_id)


# ---------- F: creation_projects ----------

def create_creation_project(
    db_path,
    title,
    audience_problem="",
    user_claim="",
    selected_angle="",
    hypothesis="",
    idea_id="",
    project_id=None,
    created_by="mcp",
):
    ensure_tables(db_path)
    title = str(title or "").strip()
    if not title:
        raise ValueError("title 不能为空")
    pid = _slug_project_id(title=title, explicit=project_id)
    if get_creation_project_row(db_path, pid):
        raise ValueError(f"project_id 已存在：{pid}")
    now = _now_iso()
    with connect(Path(db_path)) as conn:
        conn.execute(
            """
            INSERT INTO creation_projects
                (project_id, idea_id, title, audience_problem, user_claim, selected_angle,
                 hypothesis, stage, created_by, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, 'topic', ?, ?, ?)
            """,
            (
                pid,
                str(idea_id or "").strip(),
                title,
                str(audience_problem or "").strip(),
                str(user_claim or "").strip(),
                str(selected_angle or "").strip(),
                str(hypothesis or "").strip(),
                str(created_by or "mcp").strip(),
                now,
                now,
            ),
        )
        if idea_id:
            conn.execute(
                "UPDATE creator_ideas SET status = 'selected', updated_at = ? WHERE id = ?",
                (now, str(idea_id).strip()),
            )
        conn.commit()
    return get_creation_project_row(db_path, pid)


def get_creation_project_row(db_path, project_id):
    ensure_tables(db_path)
    with connect(Path(db_path)) as conn:
        row = conn.execute(
            "SELECT * FROM creation_projects WHERE project_id = ?",
            (project_id,),
        ).fetchone()
    return _parse_project(row)


def list_creation_projects(db_path, stage=None, limit=50):
    ensure_tables(db_path)
    limit = max(1, min(int(limit or 50), 200))
    params = []
    where = ""
    if stage:
        stage = str(stage).strip()
        if stage not in VALID_PROJECT_STAGES:
            raise ValueError(f"stage 必须是 {sorted(VALID_PROJECT_STAGES)} 之一")
        where = "WHERE stage = ?"
        params.append(stage)
    params.append(limit)
    with connect(Path(db_path)) as conn:
        rows = conn.execute(
            f"SELECT * FROM creation_projects {where} ORDER BY updated_at DESC, rowid DESC LIMIT ?",
            params,
        ).fetchall()
    return [_parse_project(row) for row in rows]


def update_creation_project(db_path, project_id, **fields):
    ensure_tables(db_path)
    allowed = {
        "title",
        "audience_problem",
        "user_claim",
        "selected_angle",
        "hypothesis",
        "stage",
        "drop_reason",
        "current_script_version",
        "current_plan_version",
        "own_video_id",
        "openfilm_dir",
    }
    updates = {k: v for k, v in fields.items() if k in allowed and v is not None}
    if "stage" in updates and updates["stage"] not in VALID_PROJECT_STAGES:
        raise ValueError(f"stage 必须是 {sorted(VALID_PROJECT_STAGES)} 之一")
    if not updates:
        return get_creation_project_row(db_path, project_id)
    updates["updated_at"] = _now_iso()
    assignments = ", ".join(f"{col} = ?" for col in updates)
    with connect(Path(db_path)) as conn:
        conn.execute(
            f"UPDATE creation_projects SET {assignments} WHERE project_id = ?",
            (*updates.values(), project_id),
        )
        conn.commit()
    return get_creation_project_row(db_path, project_id)


# ---------- G: creation_evidences ----------

def add_project_evidence(
    db_path,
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
    ensure_tables(db_path)
    project = get_creation_project_row(db_path, project_id)
    if not project:
        raise ValueError(f"项目不存在：{project_id}")
    source_type = str(source_type or "").strip()
    if source_type not in VALID_EVIDENCE_SOURCES:
        raise ValueError(f"source_type 必须是 {sorted(VALID_EVIDENCE_SOURCES)} 之一")
    verification_status = str(verification_status or "unverified").strip()
    if verification_status not in VALID_VERIFICATION_STATUSES:
        raise ValueError(f"verification_status 必须是 {sorted(VALID_VERIFICATION_STATUSES)} 之一")
    claim_supported = str(claim_supported or "").strip()
    if not claim_supported:
        raise ValueError("claim_supported 不能为空")
    ev_id = _new_id("ev")
    now = _now_iso()
    with connect(Path(db_path)) as conn:
        conn.execute(
            """
            INSERT INTO creation_evidences
                (id, project_id, source_type, source_ref_id, author_or_origin,
                 claim_supported, excerpt, timecode, asset_path,
                 verification_status, fallback_action, used_in_segment_id, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ev_id,
                project_id,
                source_type,
                str(source_ref_id or "").strip(),
                str(author_or_origin or "").strip() or ("本人" if source_type.startswith("own_") else "外部来源"),
                claim_supported,
                str(excerpt or "").strip(),
                str(timecode or "").strip(),
                str(asset_path or "").strip(),
                verification_status,
                str(fallback_action or "").strip(),
                str(used_in_segment_id or "").strip(),
                now,
            ),
        )
        if project["stage"] == "topic":
            conn.execute(
                "UPDATE creation_projects SET stage = 'evidence', updated_at = ? WHERE project_id = ?",
                (now, project_id),
            )
        conn.commit()
    with connect(Path(db_path)) as conn:
        row = conn.execute("SELECT * FROM creation_evidences WHERE id = ?", (ev_id,)).fetchone()
    return _parse_evidence(row)


def list_project_evidences(db_path, project_id):
    ensure_tables(db_path)
    with connect(Path(db_path)) as conn:
        rows = conn.execute(
            "SELECT * FROM creation_evidences WHERE project_id = ? ORDER BY created_at ASC, rowid ASC",
            (project_id,),
        ).fetchall()
    return [_parse_evidence(row) for row in rows]


# ---------- H & I: creation_artifacts ----------

def _validate_clean_spoken_text(full_text):
    text = str(full_text or "").strip()
    if not text:
        raise ValueError("full_text 不能为空")
    if TIMECODE_LINE_RE.search(text):
        raise ValueError("口播全文 full_text 不应包含时间码（时间安排请放在 segments 或拍剪方案中）")
    return text


def save_artifact_version(
    db_path,
    project_id,
    artifact_type,
    structured,
    full_text="",
    base_version=None,
    applied_rule_ids=None,
    applied_evidence_ids=None,
    change_note="",
    created_by="mcp",
):
    ensure_tables(db_path)
    if artifact_type not in VALID_ARTIFACT_TYPES:
        raise ValueError(f"artifact_type 必须是 {sorted(VALID_ARTIFACT_TYPES)} 之一")
    project = get_creation_project_row(db_path, project_id)
    if not project:
        raise ValueError(f"项目不存在：{project_id}")
    if not isinstance(structured, dict):
        raise ValueError("structured 必须是对象")
    if artifact_type == "script":
        full_text = _validate_clean_spoken_text(full_text)
        segments = structured.get("segments")
        if segments is not None and not isinstance(segments, list):
            raise ValueError("segments 必须是数组")
    else:
        full_text = str(full_text or "").strip()

    applied_rule_ids = list(applied_rule_ids) if isinstance(applied_rule_ids, list) else []
    applied_evidence_ids = list(applied_evidence_ids) if isinstance(applied_evidence_ids, list) else []
    version_col = "current_script_version" if artifact_type == "script" else "current_plan_version"
    current_version = int(project.get(version_col) or 0)
    expected_base = current_version if base_version is None else int(base_version)
    conflict = expected_base != current_version

    with connect(Path(db_path)) as conn:
        row = conn.execute(
            "SELECT COALESCE(MAX(version_no), 0) AS max_ver FROM creation_artifacts WHERE project_id = ? AND artifact_type = ?",
            (project_id, artifact_type),
        ).fetchone()
        next_version = int(row["max_ver"]) + 1
        now = _now_iso()
        conn.execute(
            """
            INSERT INTO creation_artifacts
                (project_id, artifact_type, version_no, base_version, is_conflict_branch,
                 full_text, structured_json, applied_rule_ids_json, applied_evidence_ids_json,
                 change_note, created_by, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                project_id,
                artifact_type,
                next_version,
                expected_base,
                1 if conflict else 0,
                full_text,
                _json_dumps(structured),
                _json_dumps(applied_rule_ids),
                _json_dumps(applied_evidence_ids),
                str(change_note or "").strip(),
                str(created_by or "mcp").strip(),
                now,
            ),
        )
        # On conflict, preserve both drafts without clobbering current_version pointer.
        if not conflict:
            new_stage = project["stage"]
            if artifact_type == "script" and new_stage in {"topic", "evidence"}:
                new_stage = "script"
            elif artifact_type == "shoot_edit_plan" and new_stage in {"topic", "evidence", "script"}:
                new_stage = "plan"
            conn.execute(
                f"UPDATE creation_projects SET {version_col} = ?, stage = ?, updated_at = ? WHERE project_id = ?",
                (next_version, new_stage, now, project_id),
            )
        conn.commit()
    artifact = get_artifact_version(db_path, project_id, artifact_type, next_version)
    return {
        "project_id": project_id,
        "artifact_type": artifact_type,
        "version_no": next_version,
        "current_version": current_version if conflict else next_version,
        "conflict": conflict,
        "artifact": artifact,
    }


def get_artifact_version(db_path, project_id, artifact_type, version_no):
    ensure_tables(db_path)
    with connect(Path(db_path)) as conn:
        row = conn.execute(
            """
            SELECT * FROM creation_artifacts
            WHERE project_id = ? AND artifact_type = ? AND version_no = ?
            """,
            (project_id, artifact_type, int(version_no)),
        ).fetchone()
    return _parse_artifact(row)


def list_artifact_versions(db_path, project_id, artifact_type=None):
    ensure_tables(db_path)
    params = [project_id]
    where = "WHERE project_id = ?"
    if artifact_type:
        where += " AND artifact_type = ?"
        params.append(artifact_type)
    with connect(Path(db_path)) as conn:
        rows = conn.execute(
            f"SELECT * FROM creation_artifacts {where} ORDER BY version_no DESC",
            params,
        ).fetchall()
    return [_parse_artifact(row) for row in rows]


def activate_artifact_version(db_path, project_id, artifact_type, version_no):
    """Switch active pointer to a specific version (rollback or resolve conflict branch)."""
    ensure_tables(db_path)
    artifact = get_artifact_version(db_path, project_id, artifact_type, version_no)
    if not artifact:
        raise ValueError(f"找不到版本 {artifact_type} v{version_no}")
    version_col = "current_script_version" if artifact_type == "script" else "current_plan_version"
    with connect(Path(db_path)) as conn:
        conn.execute(
            f"UPDATE creation_projects SET {version_col} = ?, updated_at = ? WHERE project_id = ?",
            (int(version_no), _now_iso(), project_id),
        )
        conn.commit()
    return artifact


# ---------- K & L: creation_feedbacks ----------

def upsert_project_feedback(
    db_path,
    project_id,
    publish_status=None,
    unpublish_reason=None,
    own_video_id=None,
    metrics_snapshot=None,
    audience_comments=None,
    editing_issues=None,
    keep_next=None,
    change_next=None,
    experiment_next=None,
    proposed_rule_updates=None,
    feedback_id=None,
):
    ensure_tables(db_path)
    project = get_creation_project_row(db_path, project_id)
    if not project:
        raise ValueError(f"项目不存在：{project_id}")
    if publish_status is not None and publish_status not in VALID_PUBLISH_STATUSES:
        raise ValueError(f"publish_status 必须是 {sorted(VALID_PUBLISH_STATUSES)} 之一")

    existing = get_feedback(db_path, feedback_id) if feedback_id else get_latest_project_feedback(db_path, project_id)
    now = _now_iso()
    if existing:
        fid = existing["id"]
        next_publish_status = publish_status if publish_status is not None else existing["publish_status"]
        next_unpublish = unpublish_reason if unpublish_reason is not None else existing["unpublish_reason"]
        next_own_video_id = str(own_video_id) if own_video_id is not None else existing["own_video_id"]
        next_metrics = metrics_snapshot if metrics_snapshot is not None else existing["metrics_snapshot"]
        next_comments = audience_comments if audience_comments is not None else existing["audience_comments"]
        next_issues = editing_issues if editing_issues is not None else existing["editing_issues"]
        next_keep = keep_next if keep_next is not None else existing["keep_next"]
        next_change = change_next if change_next is not None else existing["change_next"]
        next_exp = experiment_next if experiment_next is not None else existing["experiment_next"]
        next_proposals = proposed_rule_updates if proposed_rule_updates is not None else existing["proposed_rule_updates"]
        with connect(Path(db_path)) as conn:
            conn.execute(
                """
                UPDATE creation_feedbacks
                SET publish_status = ?, unpublish_reason = ?, own_video_id = ?,
                    metrics_snapshot_json = ?, audience_comments_json = ?, editing_issues_json = ?,
                    keep_next = ?, change_next = ?, experiment_next = ?,
                    proposed_rule_updates_json = ?, updated_at = ?
                WHERE id = ?
                """,
                (
                    next_publish_status,
                    str(next_unpublish or "").strip(),
                    str(next_own_video_id or "").strip(),
                    _json_dumps(next_metrics),
                    _json_dumps(next_comments),
                    _json_dumps(next_issues),
                    str(next_keep or "").strip(),
                    str(next_change or "").strip(),
                    str(next_exp or "").strip(),
                    _json_dumps(next_proposals),
                    now,
                    fid,
                ),
            )
            conn.commit()
        return get_feedback(db_path, fid)

    fid = _new_id("fb")
    with connect(Path(db_path)) as conn:
        conn.execute(
            """
            INSERT INTO creation_feedbacks
                (id, project_id, publish_status, unpublish_reason, own_video_id,
                 metrics_snapshot_json, audience_comments_json, editing_issues_json,
                 keep_next, change_next, experiment_next, proposed_rule_updates_json,
                 created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                fid,
                project_id,
                publish_status or "unpublished",
                str(unpublish_reason or "").strip(),
                str(own_video_id or "").strip(),
                _json_dumps(metrics_snapshot if isinstance(metrics_snapshot, dict) else {}),
                _json_dumps(audience_comments if isinstance(audience_comments, list) else []),
                _json_dumps(editing_issues if isinstance(editing_issues, list) else []),
                str(keep_next or "").strip(),
                str(change_next or "").strip(),
                str(experiment_next or "").strip(),
                _json_dumps(proposed_rule_updates if isinstance(proposed_rule_updates, list) else []),
                now,
                now,
            ),
        )
        conn.commit()
    return get_feedback(db_path, fid)


def get_feedback(db_path, feedback_id):
    ensure_tables(db_path)
    with connect(Path(db_path)) as conn:
        row = conn.execute("SELECT * FROM creation_feedbacks WHERE id = ?", (feedback_id,)).fetchone()
    return _parse_feedback(row)


def get_latest_project_feedback(db_path, project_id):
    ensure_tables(db_path)
    with connect(Path(db_path)) as conn:
        row = conn.execute(
            "SELECT * FROM creation_feedbacks WHERE project_id = ? ORDER BY updated_at DESC, rowid DESC LIMIT 1",
            (project_id,),
        ).fetchone()
    return _parse_feedback(row)


def list_pending_rule_proposals(db_path):
    ensure_tables(db_path)
    with connect(Path(db_path)) as conn:
        rows = conn.execute(
            """
            SELECT f.*, p.title AS project_title
            FROM creation_feedbacks f
            JOIN creation_projects p ON p.project_id = f.project_id
            ORDER BY f.updated_at DESC
            """
        ).fetchall()
    pending = []
    for row in rows:
        item = _parse_feedback(row)
        project_title = item.pop("project_title", "")
        for proposal in item.get("proposed_rule_updates", []):
            if proposal.get("status") == "pending":
                pending.append(
                    {
                        "feedback_id": item["id"],
                        "project_id": item["project_id"],
                        "project_title": project_title,
                        **proposal,
                    }
                )
    return pending


def get_full_project_view(db_path, project_id, include_history=False):
    project = get_creation_project_row(db_path, project_id)
    if not project:
        return None
    current_script = (
        get_artifact_version(db_path, project_id, "script", project["current_script_version"])
        if project["current_script_version"]
        else None
    )
    current_plan = (
        get_artifact_version(db_path, project_id, "shoot_edit_plan", project["current_plan_version"])
        if project["current_plan_version"]
        else None
    )
    evidences = list_project_evidences(db_path, project_id)
    feedback = get_latest_project_feedback(db_path, project_id)
    result = {
        "project": project,
        "idea": get_idea(db_path, project["idea_id"]) if project.get("idea_id") else None,
        "current_script": current_script,
        "current_plan": current_plan,
        "evidences": evidences,
        "feedback": feedback,
    }
    if include_history:
        result["script_history"] = list_artifact_versions(db_path, project_id, "script")
        result["plan_history"] = list_artifact_versions(db_path, project_id, "shoot_edit_plan")
    return result
