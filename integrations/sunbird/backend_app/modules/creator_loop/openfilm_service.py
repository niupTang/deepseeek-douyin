"""Lightweight OpenFilm CLI & Studio bridge for Sunbird Creator Loop (I -> J -> K)."""

import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from backend_app.modules.codex_video_projects.store import COVERS, register_delivery, registry, valid_id

from . import handoff_service, repository

URL_RE = re.compile(r"https?://[^\s'\"<>]+")


def openfilm_home():
    override = os.environ.get("OPENFILM_HOME", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return (Path.home() / ".openfilm").resolve()


def find_openfilm_bin():
    sunbird_root = Path(__file__).resolve().parents[3]
    managed_bin_name = "openfilm.cmd" if os.name == "nt" else "openfilm"
    candidates = [
        os.environ.get("OPENFILM_BIN", "").strip(),
        str(sunbird_root / ".openfilm-cli" / "node_modules" / ".bin" / managed_bin_name),
        str(Path.home() / ".local" / "bin" / "openfilm"),
        shutil.which("openfilm") or "",
        str(Path.home() / ".hermes" / "node" / "bin" / "openfilm"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(Path(candidate))
    return None


def _read_json(path, fallback):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return fallback


def get_openfilm_status():
    home = openfilm_home()
    run_info = _read_json(home / "run.json", {})
    binary = find_openfilm_bin()
    return {
        "available": bool(binary),
        "binary": binary or "",
        "studio_origin": run_info.get("origin") or "",
        "film_origin": run_info.get("filmOrigin") or "",
        "pid": run_info.get("pid"),
    }


def list_recent_openfilm_projects(limit=20):
    limit = max(1, min(int(limit or 20), 100))
    home = openfilm_home()
    studio = _read_json(home / "studio.json", {})
    recent = studio.get("recent") if isinstance(studio, dict) else []
    items = []
    for entry in (recent or [])[:limit]:
        if not isinstance(entry, dict):
            continue
        raw_path = str(entry.get("path") or "").strip()
        if not raw_path:
            continue
        p = Path(raw_path)
        exists = p.is_dir()
        mp4s = sorted(str(f) for f in p.glob("*.mp4")) if exists else []
        items.append(
            {
                "id": entry.get("id") or "",
                "name": p.name,
                "path": raw_path,
                "opened_at": entry.get("openedAt"),
                "exists": exists,
                "has_film_html": (p / "film.html").is_file() if exists else False,
                "mp4_files": mp4s,
            }
        )
    return {
        "status": get_openfilm_status(),
        "items": items,
    }


def _run_openfilm(args, cwd=None, open_browser=False, timeout=180, runner=None):
    binary = find_openfilm_bin()
    if not binary:
        raise RuntimeError("未找到本机 openfilm 命令，请确认 ~/.local/bin/openfilm 已安装")
    env = dict(os.environ)
    if not open_browser:
        env["OPENFILM_NO_BROWSER"] = "1"
    else:
        env.pop("OPENFILM_NO_BROWSER", None)
    exec_fn = runner or subprocess.run
    result = exec_fn(
        [binary, *args],
        cwd=str(cwd) if cwd else None,
        env=env,
        capture_output=True,
        text=True,
        timeout=timeout,
    )
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or "").strip()
        raise RuntimeError(f"openfilm {' '.join(args)} 执行失败（exit {result.returncode}）：{detail}")
    return result


def open_in_openfilm_studio(film_dir=None, open_browser=True, runner=None):
    """Start or focus OpenFilm Studio on a given film directory."""
    args = ["open"]
    resolved_dir = ""
    if film_dir:
        target = Path(film_dir).expanduser().resolve()
        if not target.exists():
            raise ValueError(f"OpenFilm 工程目录不存在：{target}")
        if not target.is_dir():
            raise ValueError(f"路径不是目录：{target}")
        resolved_dir = str(target)
        args.append(resolved_dir)
    result = _run_openfilm(args, cwd=resolved_dir or None, open_browser=open_browser, timeout=60, runner=runner)
    combined = f"{result.stdout or ''}\n{result.stderr or ''}"
    match = URL_RE.search(combined)
    status = get_openfilm_status()
    studio_url = match.group(0) if match else status.get("studio_origin") or "http://127.0.0.1:4747"
    return {
        "film_dir": resolved_dir,
        "studio_url": studio_url,
        "output": combined.strip(),
    }


def init_openfilm_project(
    db_path,
    base_dir,
    project_id,
    film_dir=None,
    open_studio=False,
    runner=None,
):
    """Export creator_loop handoff and initialize/bind an OpenFilm project folder."""
    project = repository.get_creation_project_row(db_path, project_id)
    if not project:
        raise ValueError(f"项目不存在：{project_id}")

    if film_dir:
        target = Path(film_dir).expanduser().resolve()
    elif project.get("openfilm_dir"):
        target = Path(project["openfilm_dir"]).expanduser().resolve()
    else:
        target = (Path(base_dir).expanduser().resolve() / "openfilm-projects" / project_id).resolve()

    target.mkdir(parents=True, exist_ok=True)

    # Export canonical handoff + mirror into <film_dir>/.sunbird-handoff/ for OpenFilm agent reference.
    handoff = None
    view = repository.get_full_project_view(db_path, project_id, include_history=False)
    if view and view.get("current_script"):
        handoff = handoff_service.export_production_handoff(db_path, base_dir=base_dir, project_id=project_id)
        local_handoff = target / ".sunbird-handoff"
        local_handoff.mkdir(parents=True, exist_ok=True)
        (local_handoff / "teleprompter.txt").write_text(handoff["teleprompter_text"], encoding="utf-8")
        (local_handoff / "shoot-list.md").write_text(handoff["shoot_list_md"], encoding="utf-8")
        (local_handoff / "editing-brief.json").write_text(
            json.dumps(handoff["editing_brief"], ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    studio_info = None
    if not (target / "film.html").is_file() or open_studio:
        studio_info = open_in_openfilm_studio(target, open_browser=open_studio, runner=runner)

    updated = repository.update_creation_project(db_path, project_id, openfilm_dir=str(target))
    return {
        "project": updated,
        "film_dir": str(target),
        "has_film_html": (target / "film.html").is_file(),
        "handoff_files": handoff["files"] if handoff else None,
        "studio": studio_info,
    }


def _discover_cover(film_dir, explicit_cover=None):
    if explicit_cover:
        p = Path(explicit_cover).expanduser().resolve()
        if p.is_file() and p.suffix.lower() in COVERS:
            return p
        raise ValueError(f"封面文件不存在或格式不支持：{p}")
    search_dirs = [film_dir, film_dir.parent / "cover", film_dir.parent.parent / "02_预览"]
    for directory in search_dirs:
        if not directory.is_dir():
            continue
        for name in ("cover.png", "cover.jpg", "cover.jpeg", "cover.webp"):
            candidate = directory / name
            if candidate.is_file() and candidate.stat().st_size > 0:
                return candidate
        for candidate in sorted(directory.iterdir()):
            if candidate.is_file() and candidate.suffix.lower() in COVERS and candidate.stat().st_size > 0:
                return candidate
    return None


def _discover_subtitle(film_dir, explicit_subtitle=None):
    if explicit_subtitle:
        p = Path(explicit_subtitle).expanduser().resolve()
        if p.is_file() and p.suffix.lower() == ".srt":
            return p
        raise ValueError(f"字幕文件不存在或不是 .srt：{p}")
    search_dirs = [film_dir, film_dir.parent, film_dir.parent.parent / "01_成片"]
    for directory in search_dirs:
        if not directory.is_dir():
            continue
        for candidate in sorted(directory.glob("*.srt")):
            if candidate.is_file() and candidate.stat().st_size > 0:
                return candidate
    return None


def _format_srt_ms(ms):
    ms = max(0, int(ms))
    hours = ms // 3_600_000
    minutes = (ms % 3_600_000) // 60_000
    seconds = (ms % 60_000) // 1000
    millis = ms % 1000
    return f"{hours:02d}:{minutes:02d}:{seconds:02d},{millis:03d}"


def _build_fallback_srt(text, target_path):
    lines = [ln.strip() for ln in str(text or "").splitlines() if ln.strip()] or ["口播成片"]
    blocks = []
    cursor_ms = 0
    for idx, line in enumerate(lines, 1):
        duration_ms = max(1500, min(8000, len(line) * 220))
        blocks.append(f"{idx}\n{_format_srt_ms(cursor_ms)} --> {_format_srt_ms(cursor_ms + duration_ms)}\n{line}")
        cursor_ms += duration_ms
    target_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")
    return target_path


def _extract_cover_frame(video_path, target_cover):
    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-y", "-v", "error",
            "-i", str(video_path), "-frames:v", "1", str(target_cover),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )
    return target_cover


def render_and_sync_openfilm(
    db_path,
    base_dir,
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
    runner=None,
):
    """Render an OpenFilm project to MP4 and register it into Sunbird /video-projects."""
    if not valid_id(project_id):
        raise ValueError("project_id 只接受小写字母、数字、下划线或连字符")

    project = repository.get_creation_project_row(db_path, project_id)
    resolved_dir = Path(film_dir).expanduser().resolve() if film_dir else (
        Path(project["openfilm_dir"]).expanduser().resolve() if project and project.get("openfilm_dir") else None
    )
    if resolved_dir is None or not resolved_dir.is_dir():
        raise ValueError("请提供有效的 OpenFilm 工程目录 film_dir，或先调用 openfilm_init_project 绑定")

    stamp = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    ver_id = str(version_id or f"v-{stamp}").strip().lower()
    if not valid_id(ver_id):
        raise ValueError("version_id 只接受小写字母、数字、下划线或连字符")
    ver_label = str(version_label or f"OpenFilm {ver_id}").strip()
    title = (project or {}).get("title") or resolved_dir.name

    if video_path:
        out_mp4 = Path(video_path).expanduser().resolve()
    else:
        out_mp4 = resolved_dir / f"{resolved_dir.name}.mp4"

    render_output = ""
    if not skip_render:
        extra = [str(a) for a in (render_args or [])]
        cmd = ["render", "--out", str(out_mp4), *extra]
        res = _run_openfilm(cmd, cwd=resolved_dir, open_browser=False, timeout=1800, runner=runner)
        render_output = f"{res.stdout or ''}\n{res.stderr or ''}".strip()

    if not out_mp4.is_file() or out_mp4.stat().st_size == 0:
        raise ValueError(f"未找到有效渲染成片 MP4：{out_mp4}")

    with TemporaryDirectory(prefix="sunbird-openfilm-sync-") as tmp:
        tmp_dir = Path(tmp)
        cover = _discover_cover(resolved_dir, explicit_cover=cover_path)
        cover_source = "discovered"
        if cover is None:
            cover = _extract_cover_frame(out_mp4, tmp_dir / "cover.png")
            cover_source = "extracted_first_frame"

        subtitle = _discover_subtitle(resolved_dir, explicit_subtitle=subtitle_path)
        subtitle_source = "discovered"
        if subtitle is None:
            view = repository.get_full_project_view(db_path, project_id, include_history=False) if project else None
            fallback_text = (view or {}).get("current_script", {}).get("full_text") if view else title
            subtitle = _build_fallback_srt(fallback_text or title, tmp_dir / "captions.srt")
            subtitle_source = "generated_fallback"

        manifest_path = tmp_dir / "delivery.workbench.json"
        manifest = {
            "projectId": project_id,
            "versionId": ver_id,
            "title": title,
            "versionLabel": ver_label,
            "engine": "openfilm",
            "cover": str(cover),
            "subtitle": str(subtitle),
            "openfilmDir": str(resolved_dir),
            "issues": issues if isinstance(issues, list) else [],
        }
        manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        sync_status = register_delivery(registry(base_dir), manifest_path, out_mp4, cover=cover)

    if project:
        repository.update_creation_project(db_path, project_id, openfilm_dir=str(resolved_dir), stage="producing")

    return {
        "status": sync_status,
        "project_id": project_id,
        "version_id": ver_id,
        "version_label": ver_label,
        "film_dir": str(resolved_dir),
        "video_path": str(out_mp4),
        "cover_source": cover_source,
        "subtitle_source": subtitle_source,
        "workbench": "/video-projects",
        "render_output": render_output,
    }
