"""Local on-demand video cache for in-workbench Douyin benchmark playback."""

import hashlib
import mimetypes
import re
import shutil
import threading
import uuid
from pathlib import Path

VIDEO_ID_RE = re.compile(r"/video/(\d+)")
ALLOWED_EXTS = {".mp4", ".mov", ".webm", ".m4v", ".mkv"}
MIME_BY_EXT = {
    ".mp4": "video/mp4",
    ".m4v": "video/mp4",
    ".mov": "video/quicktime",
    ".webm": "video/webm",
    ".mkv": "video/x-matroska",
}
MAX_CACHED_VIDEOS = 60

_locks_guard = threading.Lock()
_download_locks = {}


def cache_root(base_dir):
    root = (Path(base_dir).expanduser().resolve()) / ".sau-cache" / "benchmark-videos"
    root.mkdir(parents=True, exist_ok=True)
    return root


def video_cache_key(video_url):
    text = str(video_url or "").strip()
    match = VIDEO_ID_RE.search(text)
    if match:
        return f"aweme_{match.group(1)}"
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]
    return f"vid_{digest}"


def _lock_for(key):
    with _locks_guard:
        lock = _download_locks.get(key)
        if lock is None:
            lock = threading.Lock()
            _download_locks[key] = lock
        return lock


def find_cached_file(base_dir, key):
    root = cache_root(base_dir)
    for ext in (".mp4", ".m4v", ".webm", ".mov", ".mkv"):
        candidate = root / f"{key}{ext}"
        if candidate.is_file() and not candidate.is_symlink() and candidate.stat().st_size > 4096:
            return candidate
    return None


def _prune_cache(root, keep_name=None):
    files = [
        p for p in root.iterdir()
        if p.is_file() and not p.is_symlink() and p.suffix.lower() in ALLOWED_EXTS
    ]
    if len(files) <= MAX_CACHED_VIDEOS:
        return
    files.sort(key=lambda p: p.stat().st_mtime)
    for stale in files[: max(0, len(files) - MAX_CACHED_VIDEOS)]:
        if stale.name == keep_name:
            continue
        try:
            stale.unlink(missing_ok=True)
        except OSError:
            pass


def mime_for_path(path):
    suffix = Path(path).suffix.lower()
    if suffix in MIME_BY_EXT:
        return MIME_BY_EXT[suffix]
    guessed, _ = mimetypes.guess_type(str(path))
    return guessed or "video/mp4"


def ensure_cached_video(base_dir, video_url, download_fn):
    """Return cached local video file path, downloading once on cache miss."""
    if not download_fn:
        raise RuntimeError("当前后端未配置抖音视频下载能力")

    root = cache_root(base_dir)
    key = video_cache_key(video_url)

    existing = find_cached_file(base_dir, key)
    if existing is not None:
        return {
            "path": existing,
            "filename": existing.name,
            "cached": True,
            "sizeBytes": existing.stat().st_size,
            "mimeType": mime_for_path(existing),
        }

    with _lock_for(key):
        existing = find_cached_file(base_dir, key)
        if existing is not None:
            return {
                "path": existing,
                "filename": existing.name,
                "cached": True,
                "sizeBytes": existing.stat().st_size,
                "mimeType": mime_for_path(existing),
            }

        tmp_dir = root / f".tmp_{key}_{uuid.uuid4().hex[:8]}"
        tmp_dir.mkdir(parents=True, exist_ok=True)
        try:
            downloaded = Path(download_fn(video_url, tmp_dir))
            if not downloaded.is_file() or downloaded.stat().st_size <= 0:
                raise RuntimeError("视频解析完成但未生成有效文件")
            ext = downloaded.suffix.lower()
            if ext not in ALLOWED_EXTS:
                ext = ".mp4"
            target = root / f"{key}{ext}"
            shutil.move(str(downloaded), str(target))
        finally:
            shutil.rmtree(tmp_dir, ignore_errors=True)

        _prune_cache(root, keep_name=target.name)
        return {
            "path": target,
            "filename": target.name,
            "cached": False,
            "sizeBytes": target.stat().st_size,
            "mimeType": mime_for_path(target),
        }
