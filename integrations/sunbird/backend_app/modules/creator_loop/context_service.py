import json
import re
from pathlib import Path

from backend_app.common.database import connect
from backend_app.modules.codex_video_projects.store import read_record, registry, valid_id

from . import repository


def _tokenize_query(query):
    text = str(query or "").strip().lower()
    if not text:
        return []
    tokens = [tok for tok in re.split(r"[\s,，。；;、/|]+", text) if len(tok) >= 2]
    if not tokens and text:
        tokens = [text]
    return tokens[:8]


def _score_text(tokens, *fields):
    if not tokens:
        return 1
    haystack = " ".join(str(f or "") for f in fields).lower()
    return sum(1 for tok in tokens if tok in haystack)


def _table_exists(conn, table_name):
    row = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None


def _parse_json_safe(raw, fallback):
    if not raw:
        return fallback
    if not isinstance(raw, str):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return fallback


def _search_benchmarks(conn, tokens, benchmark_video_ids=None, limit=5):
    if not _table_exists(conn, "douyin_benchmark_videos"):
        return []
    has_analysis = _table_exists(conn, "douyin_benchmark_video_analysis")
    has_transcript = _table_exists(conn, "douyin_benchmark_video_transcripts")
    has_accounts = _table_exists(conn, "douyin_benchmark_accounts")

    select_cols = [
        "v.id AS video_id",
        "v.title",
        "v.video_url",
        "v.like_count",
        "v.comment_count",
        "v.author_name",
        "v.created_at",
    ]
    joins = []
    if has_accounts:
        select_cols.append("a.nickname AS account_nickname")
        joins.append("LEFT JOIN douyin_benchmark_accounts a ON a.id = v.account_id")
    if has_analysis:
        select_cols.extend(["an.summary", "an.hook", "an.core_viewpoint", "an.reusable_points"])
        joins.append("LEFT JOIN douyin_benchmark_video_analysis an ON an.video_id = v.id")
    if has_transcript:
        select_cols.extend(["tr.cleaned_transcript", "tr.radar_json"])
        joins.append("LEFT JOIN douyin_benchmark_video_transcripts tr ON tr.video_id = v.id")

    where = ""
    params = []
    explicit_ids = [int(x) for x in (benchmark_video_ids or []) if str(x).isdigit()]
    if explicit_ids:
        placeholders = ", ".join("?" for _ in explicit_ids)
        where = f"WHERE v.id IN ({placeholders})"
        params.extend(explicit_ids)

    sql = f"""
        SELECT {', '.join(select_cols)}
        FROM douyin_benchmark_videos v
        {' '.join(joins)}
        {where}
        ORDER BY v.id DESC
        LIMIT 120
    """
    rows = conn.execute(sql, params).fetchall()
    scored = []
    for row in rows:
        item = dict(row)
        score = (
            100
            if explicit_ids
            else _score_text(
                tokens,
                item.get("title"),
                item.get("summary"),
                item.get("hook"),
                item.get("core_viewpoint"),
                item.get("cleaned_transcript"),
            )
        )
        if score <= 0:
            continue
        radar = _parse_json_safe(item.pop("radar_json", None), None)
        transcript = str(item.get("cleaned_transcript") or "")
        scored.append(
            (
                score,
                {
                    "video_id": item["video_id"],
                    "author": item.get("author_name") or item.get("account_nickname") or "",
                    "title": item.get("title") or "",
                    "video_url": item.get("video_url") or "",
                    "like_count": item.get("like_count"),
                    "comment_count": item.get("comment_count"),
                    "summary": item.get("summary") or "",
                    "hook": item.get("hook") or "",
                    "core_viewpoint": item.get("core_viewpoint") or "",
                    "reusable_points": item.get("reusable_points") or "",
                    "transcript_excerpt": transcript[:600],
                    "radar_summary": radar if isinstance(radar, dict) else None,
                },
            )
        )
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


def _search_own_videos(conn, tokens, limit=5):
    if not _table_exists(conn, "douyin_own_videos"):
        return []
    has_metrics = _table_exists(conn, "douyin_own_video_metrics")
    if has_metrics:
        sql = """
            SELECT v.id, v.title, v.video_url, v.published_at, v.content_format,
                   v.transcript, v.notes, m.play_count, m.like_count,
                   m.completion_rate, m.comment_count, m.share_count
            FROM douyin_own_videos v
            LEFT JOIN douyin_own_video_metrics m ON m.video_id = v.id
            ORDER BY v.id DESC
            LIMIT 100
        """
    else:
        sql = """
            SELECT id, title, video_url, published_at, content_format, transcript, notes
            FROM douyin_own_videos
            ORDER BY id DESC
            LIMIT 100
        """
    rows = conn.execute(sql).fetchall()
    scored = []
    for row in rows:
        item = dict(row)
        score = _score_text(tokens, item.get("title"), item.get("transcript"), item.get("notes"))
        if score <= 0:
            continue
        item["transcript_excerpt"] = str(item.pop("transcript", "") or "")[:400]
        scored.append((score, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


def _search_materials(conn, tokens, limit=5):
    if not _table_exists(conn, "file_records"):
        return []
    rows = conn.execute("SELECT id, filename, filesize, file_path, upload_time FROM file_records ORDER BY id DESC LIMIT 100").fetchall()
    scored = []
    for row in rows:
        item = dict(row)
        score = _score_text(tokens, item.get("filename"), item.get("file_path"))
        if score <= 0:
            continue
        scored.append((score, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


def _search_motion_assets(conn, tokens, limit=5):
    if not _table_exists(conn, "motion_assets"):
        return []
    rows = conn.execute(
        """
        SELECT id, name, template_id, category, description, tags_json,
               width, height, duration, usage_count, last_used_project_id, updated_at
        FROM motion_assets
        ORDER BY usage_count DESC, updated_at DESC
        LIMIT 100
        """
    ).fetchall()
    scored = []
    for row in rows:
        item = dict(row)
        tags = _parse_json_safe(item.pop("tags_json", "[]"), [])
        item["tags"] = tags if isinstance(tags, list) else []
        score = _score_text(
            tokens,
            item.get("name"),
            item.get("template_id"),
            item.get("category"),
            item.get("description"),
            " ".join(str(t) for t in item["tags"]),
        )
        if score <= 0:
            continue
        scored.append((score, item))
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [item for _, item in scored[:limit]]


def _recent_editing_issues(base_dir, limit=10):
    if not base_dir:
        return []
    root = registry(base_dir)
    if not root.is_dir():
        return []
    issues = []
    for project_dir in root.iterdir():
        if not valid_id(project_dir.name) or not project_dir.is_dir() or project_dir.is_symlink():
            continue
        records = []
        for version_dir in project_dir.iterdir():
            if valid_id(version_dir.name) and version_dir.is_dir():
                record = read_record(version_dir)
                if record:
                    records.append(record)
        if not records:
            continue
        records.sort(key=lambda r: (r["version"]["createdAt"], r["version"]["id"]), reverse=True)
        latest = records[0]
        for issue in latest["version"].get("issues", []):
            issues.append(
                {
                    "project_id": latest["project"]["id"],
                    "project_title": latest["project"]["title"],
                    "version_label": latest["version"]["label"],
                    "created_at": latest["version"]["createdAt"],
                    **issue,
                }
            )
    issues.sort(key=lambda x: x.get("created_at", ""), reverse=True)
    return issues[:limit]


def get_creator_profile(db_path, category=None, include_experimental=True):
    rules = repository.list_creator_rules(
        db_path,
        category=category,
        include_experimental=include_experimental,
        include_inactive=False,
    )
    grouped = {}
    for rule in rules:
        grouped.setdefault(rule["category"], []).append(rule)
    return {
        "rules": rules,
        "grouped_by_category": grouped,
        "count": len(rules),
    }


def search_creation_context(
    db_path,
    base_dir=None,
    query="",
    idea_id=None,
    benchmark_video_ids=None,
    limit_per_source=5,
):
    """Aggregate A (ideas), B (benchmarks), C (own videos/materials/issues), and D (profile rules)."""
    repository.ensure_tables(db_path)
    limit = max(1, min(int(limit_per_source or 5), 20))
    idea = repository.get_idea(db_path, idea_id) if idea_id else None
    effective_query = str(query or "").strip() or (
        f"{idea.get('title', '')} {idea.get('raw_input', '')}" if idea else ""
    )
    tokens = _tokenize_query(effective_query)

    profile = get_creator_profile(db_path, include_experimental=True)
    recent_ideas = repository.list_ideas(db_path, status="inbox", limit=limit)

    with connect(Path(db_path)) as conn:
        benchmark_hits = _search_benchmarks(conn, tokens, benchmark_video_ids=benchmark_video_ids, limit=limit)
        own_videos = _search_own_videos(conn, tokens, limit=limit)
        local_materials = _search_materials(conn, tokens, limit=limit)
        motion_assets = _search_motion_assets(conn, tokens, limit=limit)

    recent_issues = _recent_editing_issues(base_dir, limit=limit)
    pending_proposals = repository.list_pending_rule_proposals(db_path)

    return {
        "query": effective_query,
        "idea": idea,
        "inbox_ideas": recent_ideas,
        "profile_rules": profile["rules"],
        "profile_by_category": profile["grouped_by_category"],
        "benchmark_hits": benchmark_hits,
        "own_videos": own_videos,
        "local_materials": local_materials,
        "motion_assets": motion_assets,
        "recent_editing_issues": recent_issues,
        "pending_rule_proposals_count": len(pending_proposals),
    }
