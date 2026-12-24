"""One-click talking-head (口播) rough-cut, audio cleanup, subtitle alignment, and OpenFilm assembly."""

import html
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from backend_app.modules.idea_radar import media as idea_radar_media
from backend_app.modules.materials import motion_library

from . import handoff_service, openfilm_service, repository

SILENCE_START_RE = re.compile(r"silence_start:\s*([0-9]+(?:\.[0-9]+)?)")
SILENCE_END_RE = re.compile(r"silence_end:\s*([0-9]+(?:\.[0-9]+)?)")
SLUG_SAFE_RE = re.compile(r"[^a-zA-Z0-9_-]+")


def _slugify(value, fallback="koubo-edit"):
    cleaned = SLUG_SAFE_RE.sub("-", str(value or "").strip()).strip("-_").lower()
    return cleaned[:48] or fallback


def _require_tool(name):
    binary = shutil.which(name)
    if not binary:
        raise RuntimeError(f"未找到本机 {name} 命令，请先安装 FFmpeg")
    return binary


def probe_media(video_path):
    """Probe duration, resolution, fps, and audio presence via ffprobe."""
    path = Path(video_path).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"源视频不存在：{path}")
    ffprobe = _require_tool("ffprobe")
    proc = subprocess.run(
        [
            ffprobe,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=30,
    )
    payload = json.loads(proc.stdout or "{}")
    streams = payload.get("streams") or []
    fmt = payload.get("format") or {}
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)

    width = int((video_stream or {}).get("width") or 1080)
    height = int((video_stream or {}).get("height") or 1920)
    # Respect rotation metadata on phone recordings (90 / 270 swaps display dimensions).
    rotation = 0
    for sd in (video_stream or {}).get("side_data_list") or []:
        if "rotation" in sd:
            try:
                rotation = abs(int(float(sd["rotation"])))
            except (TypeError, ValueError):
                rotation = 0
    if not rotation:
        tags = (video_stream or {}).get("tags") or {}
        if "rotate" in tags:
            try:
                rotation = abs(int(float(tags["rotate"])))
            except (TypeError, ValueError):
                rotation = 0
    if rotation in (90, 270):
        width, height = height, width

    duration = float(fmt.get("duration") or (video_stream or {}).get("duration") or 0.0)
    fps = 30.0
    rate = str((video_stream or {}).get("avg_frame_rate") or (video_stream or {}).get("r_frame_rate") or "")
    if "/" in rate:
        num, den = rate.split("/", 1)
        try:
            if float(den) > 0:
                fps = round(float(num) / float(den), 3)
        except ValueError:
            pass

    return {
        "path": str(path),
        "duration": round(duration, 3),
        "width": width,
        "height": height,
        "fps": fps,
        "has_video": video_stream is not None,
        "has_audio": audio_stream is not None,
        "orientation": "portrait" if height >= width else "landscape",
    }


def _find_rnnoise_model(base_dir=None):
    sunbird_root = Path(__file__).resolve().parents[3]
    candidates = [
        os.environ.get("SUNBIRD_RNNOISE_MODEL", "").strip(),
        str(Path(base_dir) / "models" / "bd.rnnn") if base_dir else "",
        str(sunbird_root / "models" / "bd.rnnn"),
        str(Path.home() / ".sunbird-super-agent" / "models" / "bd.rnnn"),
    ]
    for candidate in candidates:
        if candidate and Path(candidate).is_file():
            return str(Path(candidate).resolve())
    return None


def _escape_ffmpeg_filter_path(path_str):
    return str(path_str).replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


def clean_audio_track(source_video, output_video, base_dir=None, denoise=True, target_lufs=-14.0):
    """Copy video losslessly while cleaning talking-head audio (HPF + declick + RNNoise/FFT + loudnorm)."""
    src = Path(source_video).expanduser().resolve()
    dst = Path(output_video).expanduser().resolve()
    dst.parent.mkdir(parents=True, exist_ok=True)
    meta = probe_media(src)
    if not denoise or not meta["has_audio"]:
        if src != dst:
            shutil.copy2(src, dst)
        return {
            "output_path": str(dst),
            "applied": False,
            "denoiser": "none",
            "target_lufs": None,
            "meta": meta,
        }

    ffmpeg = _require_tool("ffmpeg")
    rnnoise_model = _find_rnnoise_model(base_dir=base_dir)
    if rnnoise_model:
        denoise_filter = f"arnndn=m='{_escape_ffmpeg_filter_path(rnnoise_model)}'"
        denoiser_name = f"rnnoise:{Path(rnnoise_model).name}"
    else:
        denoise_filter = "afftdn=nf=-25:tn=1"
        denoiser_name = "afftdn"

    lufs = float(target_lufs or -14.0)
    audio_chain = f"highpass=f=85,adeclick,{denoise_filter},loudnorm=I={lufs:.1f}:TP=-1.5:LRA=11"
    subprocess.run(
        [
            ffmpeg,
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-i",
            str(src),
            "-c:v",
            "copy",
            "-af",
            audio_chain,
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-ar",
            "48000",
            "-movflags",
            "+faststart",
            str(dst),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=600,
    )
    return {
        "output_path": str(dst),
        "applied": True,
        "denoiser": denoiser_name,
        "filter_chain": audio_chain,
        "target_lufs": lufs,
        "meta": probe_media(dst),
    }


def parse_silencedetect_stderr(stderr_text, total_duration):
    """Parse FFmpeg silencedetect log lines into [(start, end), ...] silence ranges."""
    silences = []
    current_start = None
    for line in str(stderr_text or "").splitlines():
        m_start = SILENCE_START_RE.search(line)
        if m_start:
            current_start = max(0.0, float(m_start.group(1)))
            continue
        m_end = SILENCE_END_RE.search(line)
        if m_end:
            end_val = min(float(total_duration), float(m_end.group(1)))
            start_val = 0.0 if current_start is None else current_start
            if end_val > start_val:
                silences.append((start_val, end_val))
            current_start = None
    if current_start is not None and float(total_duration) > current_start:
        silences.append((current_start, float(total_duration)))
    return silences


def build_speech_segments(total_duration, silences, pad_sec=0.10, min_clip_sec=0.35, merge_gap_sec=0.15):
    """Invert silence ranges into padded, merged speech intervals with output timeline positions."""
    total = max(0.0, float(total_duration or 0.0))
    if total <= 0:
        return []

    raw_keep = []
    cursor = 0.0
    for s_start, s_end in sorted(silences):
        s_start = max(0.0, min(total, float(s_start)))
        s_end = max(s_start, min(total, float(s_end)))
        if s_start > cursor:
            raw_keep.append((cursor, s_start))
        cursor = max(cursor, s_end)
    if cursor < total:
        raw_keep.append((cursor, total))

    if not raw_keep:
        raw_keep = [(0.0, total)]

    # Pad speech edges so breaths/syllables are not clipped harshly.
    padded = []
    pad = max(0.0, float(pad_sec or 0.0))
    for start, end in raw_keep:
        p_start = max(0.0, start - pad)
        p_end = min(total, end + pad)
        if p_end - p_start >= max(0.05, float(min_clip_sec or 0.0)):
            padded.append((p_start, p_end))

    if not padded:
        padded = [(0.0, total)]

    # Merge tiny gaps so cuts never stutter.
    merged = []
    gap = max(0.0, float(merge_gap_sec or 0.0))
    for start, end in padded:
        if merged and start - merged[-1][1] <= gap:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))

    timeline_cursor = 0.0
    segments = []
    for idx, (src_start, src_end) in enumerate(merged, 1):
        dur = round(src_end - src_start, 3)
        if dur <= 0:
            continue
        t_start = round(timeline_cursor, 3)
        t_end = round(timeline_cursor + dur, 3)
        segments.append(
            {
                "index": idx,
                "src_start": round(src_start, 3),
                "src_end": round(src_end, 3),
                "timeline_start": t_start,
                "timeline_end": t_end,
                "duration": dur,
            }
        )
        timeline_cursor = t_end
    return segments


def detect_speech_segments(
    video_path,
    duration=None,
    silence_db=-32.0,
    min_silence_sec=0.45,
    pad_sec=0.10,
    min_clip_sec=0.35,
):
    """Run FFmpeg silencedetect and return non-destructive speech cut segments."""
    path = Path(video_path).expanduser().resolve()
    total_duration = float(duration) if duration is not None else probe_media(path)["duration"]
    ffmpeg = _require_tool("ffmpeg")
    proc = subprocess.run(
        [
            ffmpeg,
            "-nostdin",
            "-hide_banner",
            "-i",
            str(path),
            "-af",
            f"silencedetect=noise={float(silence_db):.1f}dB:d={float(min_silence_sec):.2f}",
            "-f",
            "null",
            "-",
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=300,
    )
    silences = parse_silencedetect_stderr(proc.stderr, total_duration)
    segments = build_speech_segments(
        total_duration,
        silences,
        pad_sec=pad_sec,
        min_clip_sec=min_clip_sec,
    )
    edited_duration = round(sum(seg["duration"] for seg in segments), 3)
    removed = round(max(0.0, total_duration - edited_duration), 3)
    return {
        "source_duration_sec": round(total_duration, 3),
        "edited_duration_sec": edited_duration,
        "removed_silence_sec": removed,
        "silence_count": len(silences),
        "segments": segments,
    }


def _format_ts(seconds, decimal_sep=","):
    ms = max(0, int(round(float(seconds or 0.0) * 1000)))
    hours = ms // 3_600_000
    minutes = (ms % 3_600_000) // 60_000
    secs = (ms % 60_000) // 1000
    millis = ms % 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d}{decimal_sep}{millis:03d}"


def write_vtt(segments, target_path):
    """Write WebVTT subtitle file (native OpenFilm sidecar format)."""
    lines = ["WEBVTT", ""]
    for item in segments:
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        start = _format_ts(item.get("start", 0.0), decimal_sep=".")
        end = _format_ts(item.get("end", 0.0), decimal_sep=".")
        lines.append(f"{start} --> {end}")
        lines.append(text)
        lines.append("")
    target = Path(target_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8")
    return target


def write_srt(segments, target_path):
    """Write standard SubRip (.srt) subtitle file."""
    blocks = []
    idx = 1
    for item in segments:
        text = str(item.get("text") or "").strip()
        if not text:
            continue
        start = _format_ts(item.get("start", 0.0), decimal_sep=",")
        end = _format_ts(item.get("end", 0.0), decimal_sep=",")
        blocks.append(f"{idx}\n{start} --> {end}\n{text}")
        idx += 1
    target = Path(target_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n\n".join(blocks) + ("\n" if blocks else ""), encoding="utf-8")
    return target


def remap_subtitles_to_timeline(transcript_segments, cut_segments):
    """Remap source-time transcript segments onto the silence-cut output timeline."""
    mapped = []
    for sub in transcript_segments or []:
        text = str(sub.get("text") or "").strip()
        if not text:
            continue
        sub_start = float(sub.get("start") or 0.0)
        sub_end = float(sub.get("end") or sub_start)
        if sub_end <= sub_start:
            continue

        # Find the best overlapping cut segment(s) and map proportionally.
        overlaps = []
        for cut in cut_segments:
            ov_start = max(sub_start, float(cut["src_start"]))
            ov_end = min(sub_end, float(cut["src_end"]))
            if ov_end > ov_start + 0.02:
                out_start = float(cut["timeline_start"]) + (ov_start - float(cut["src_start"]))
                out_end = float(cut["timeline_start"]) + (ov_end - float(cut["src_start"]))
                overlaps.append((out_start, out_end))
        if not overlaps:
            continue
        mapped.append(
            {
                "start": round(overlaps[0][0], 3),
                "end": round(overlaps[-1][1], 3),
                "text": text,
            }
        )
    return mapped


def transcribe_video_file(
    video_path,
    base_dir=None,
    output_srt=None,
    output_vtt=None,
    whisper_model=None,
    transcriber=None,
):
    """Transcribe a local video/audio file using faster-whisper and optionally export SRT/VTT."""
    src = Path(video_path).expanduser().resolve()
    if not src.is_file():
        raise FileNotFoundError(f"媒体文件不存在：{src}")

    download_root = (Path(base_dir).expanduser().resolve() / ".sau-cache" / "whisper") if base_dir else None
    if download_root:
        download_root.mkdir(parents=True, exist_ok=True)

    if transcriber is not None:
        transcript_data, model_used = transcriber(src)
    else:
        prev_model = os.environ.get("IDEA_RADAR_WHISPER_MODEL")
        try:
            if whisper_model:
                os.environ["IDEA_RADAR_WHISPER_MODEL"] = str(whisper_model)
            transcript_data, model_used = idea_radar_media.transcribe_media(
                src,
                download_root=download_root,
            )
        finally:
            if whisper_model:
                if prev_model is None:
                    os.environ.pop("IDEA_RADAR_WHISPER_MODEL", None)
                else:
                    os.environ["IDEA_RADAR_WHISPER_MODEL"] = prev_model

    segments = transcript_data.get("segments") or []
    srt_path = str(write_srt(segments, output_srt)) if output_srt else None
    vtt_path = str(write_vtt(segments, output_vtt)) if output_vtt else None
    return {
        "source_path": str(src),
        "engine": transcript_data.get("engine", "faster-whisper"),
        "model": model_used,
        "language": transcript_data.get("language", "zh"),
        "duration": transcript_data.get("duration", 0.0),
        "text": transcript_data.get("text", ""),
        "segment_count": len(segments),
        "segments": segments,
        "srt_path": srt_path,
        "vtt_path": vtt_path,
    }


def _render_captions_page_html(timeline_subtitles, duration, width, height):
    """Generate a deterministic OpenFilm `window.film` caption overlay page editable in Studio."""
    is_portrait = height >= width
    bottom_pct = "15%" if is_portrait else "8%"
    font_size = 54 if is_portrait else 48
    max_width = "88%" if is_portrait else "78%"
    cues_json = json.dumps(timeline_subtitles, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {int(width)}px;
    height: {int(height)}px;
    background: transparent;
    overflow: hidden;
    font-family: "PingFang SC", "Noto Sans CJK SC", "Microsoft YaHei", system-ui, sans-serif;
  }}
  #caption-wrap {{
    position: absolute;
    left: 50%;
    bottom: {bottom_pct};
    transform: translateX(-50%);
    max-width: {max_width};
    text-align: center;
    pointer-events: none;
  }}
  #caption-text {{
    display: inline-block;
    padding: 12px 24px;
    border-radius: 14px;
    background: rgba(15, 23, 42, 0.72);
    color: #ffffff;
    font-size: {font_size}px;
    font-weight: 800;
    line-height: 1.35;
    letter-spacing: 0.02em;
    text-shadow: 0 2px 10px rgba(0, 0, 0, 0.55);
    opacity: 0;
  }}
</style>
</head>
<body>
<div id="caption-wrap"><span id="caption-text"></span></div>
<script type="module">
const CUES = {cues_json};
const el = document.getElementById('caption-text');

window.film = {{
  duration: {round(float(duration or 0.0), 3)},
  width: {int(width)},
  height: {int(height)},
  frame(t) {{
    let active = null;
    for (let i = 0; i < CUES.length; i++) {{
      const cue = CUES[i];
      if (t >= cue.start && t <= cue.end) {{
        active = cue;
        break;
      }}
    }}
    if (!active) {{
      el.textContent = '';
      el.style.opacity = '0';
      return;
    }}
    el.textContent = active.text;
    el.style.opacity = '1';
  }},
}};
window.film.frame(0);
</script>
</body>
</html>
"""


def _render_film_html(
    title,
    width,
    height,
    video_rel_src,
    cut_segments,
    edited_duration,
    has_captions_page=False,
    motion_clips=None,
    jump_cut_zoom=True,
):
    """Build a valid, Studio-editable OpenFilm film.html using non-destructive #t=in,out trims."""
    overlay_tags = []
    for idx, clip in enumerate(motion_clips or [], 1):
        src = html.escape(clip["src"], quote=True)
        at = round(float(clip.get("at", 0.0)), 3)
        dur = clip.get("duration")
        src_with_t = f"{src}#t=0,{round(float(dur), 3)}" if dur else src
        styles = []
        for prop in ("left", "top", "width", "height"):
            if clip.get(prop) is not None:
                styles.append(f"{prop}: {int(clip[prop])}px")
        style_attr = f' style="{"; ".join(styles)}"' if styles else ""
        overlay_tags.append(
            f'    <iframe id="motion-{idx}" src="{src_with_t}" at="{at}"{style_attr}></iframe>'
        )

    caption_section = ""
    if has_captions_page and edited_duration > 0:
        caption_section = (
            "  <section id=\"captions-track\">\n"
            f'    <iframe id="captions" src="pages/captions.html#t=0,{round(edited_duration, 3)}" at="0"></iframe>\n'
            "  </section>\n"
        )

    overlay_section = ""
    if overlay_tags:
        overlay_section = "  <section id=\"motion-track\">\n" + "\n".join(overlay_tags) + "\n  </section>\n"

    aroll_tags = []
    for seg in cut_segments:
        cls = "aroll jump-in" if (jump_cut_zoom and seg["index"] % 2 == 0) else "aroll"
        aroll_tags.append(
            f'    <video id="aroll-{seg["index"]}" '
            f'src="{html.escape(video_rel_src, quote=True)}#t={seg["src_start"]},{seg["src_end"]}" '
            f'at="{seg["timeline_start"]}" class="{cls}"></video>'
        )

    safe_title = html.escape(str(title or "Sunbird 口播工程"))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{safe_title}</title>
<meta name="viewport" content="width={int(width)}, height={int(height)}">
<style>
  .aroll {{
    width: 100%;
    height: 100%;
    object-fit: cover;
  }}
  .jump-in {{
    scale: 1.07;
  }}
</style>
</head>
<body>
{caption_section}{overlay_section}  <section id="aroll-track">
{chr(10).join(aroll_tags)}
  </section>
</body>
</html>
"""


def rough_cut_to_openfilm(
    db_path,
    base_dir,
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
    transcriber=None,
    runner=None,
):
    """End-to-end talking-head rough cut -> audio denoise -> subtitle alignment -> OpenFilm film.html."""
    src = Path(source_video).expanduser().resolve()
    if not src.is_file():
        raise FileNotFoundError(f"原始口播视频不存在：{src}")

    project = repository.get_creation_project_row(db_path, project_id) if project_id else None
    if project_id and not project:
        raise ValueError(f"项目不存在：{project_id}")

    resolved_title = title or (project or {}).get("title") or src.stem
    if film_dir:
        target_dir = Path(film_dir).expanduser().resolve()
    elif project and project.get("openfilm_dir"):
        target_dir = Path(project["openfilm_dir"]).expanduser().resolve()
    else:
        slug = project_id or _slugify(src.stem)
        target_dir = (Path(base_dir).expanduser().resolve() / "openfilm-projects" / slug).resolve()

    assets_dir = target_dir / "assets"
    pages_dir = target_dir / "pages"
    assets_dir.mkdir(parents=True, exist_ok=True)
    pages_dir.mkdir(parents=True, exist_ok=True)

    # Step 1: Audio cleanup (lossless video copy + HPF + adeclick + RNNoise/FFT + loudnorm)
    clean_video = assets_dir / "main_clean.mp4"
    audio_info = clean_audio_track(
        src,
        clean_video,
        base_dir=base_dir,
        denoise=denoise,
        target_lufs=target_lufs,
    )
    media_meta = audio_info["meta"]
    width = 1080 if media_meta["orientation"] == "portrait" else 1920
    height = 1920 if media_meta["orientation"] == "portrait" else 1080

    # Step 2: Silence detection & non-destructive cut segments
    if remove_silence and media_meta["has_audio"]:
        cut_info = detect_speech_segments(
            clean_video,
            duration=media_meta["duration"],
            silence_db=silence_db,
            min_silence_sec=min_silence_sec,
            pad_sec=pad_sec,
        )
    else:
        dur = round(float(media_meta["duration"]), 3)
        cut_info = {
            "source_duration_sec": dur,
            "edited_duration_sec": dur,
            "removed_silence_sec": 0.0,
            "silence_count": 0,
            "segments": [
                {
                    "index": 1,
                    "src_start": 0.0,
                    "src_end": dur,
                    "timeline_start": 0.0,
                    "timeline_end": dur,
                    "duration": dur,
                }
            ],
        }
    cut_segments = cut_info["segments"]
    edited_duration = cut_info["edited_duration_sec"]

    # Step 3: Local faster-whisper transcription -> sidecar VTT (OpenFilm) + remapped SRT (Sunbird)
    vtt_path = assets_dir / "main_clean.vtt"
    srt_path = target_dir / "subtitles.srt"
    transcript_result = None
    timeline_subtitles = []
    transcription_error = None
    if transcribe and media_meta["has_audio"]:
        try:
            transcript_result = transcribe_video_file(
                clean_video,
                base_dir=base_dir,
                output_vtt=vtt_path,
                whisper_model=whisper_model,
                transcriber=transcriber,
            )
            timeline_subtitles = remap_subtitles_to_timeline(transcript_result["segments"], cut_segments)
            write_srt(timeline_subtitles, srt_path)
        except Exception as exc:
            transcription_error = str(exc)

    # Step 4: Optional editable captions.html overlay track
    captions_page_path = None
    if burn_captions_track and timeline_subtitles:
        captions_page_path = pages_dir / "captions.html"
        captions_page_path.write_text(
            _render_captions_page_html(timeline_subtitles, edited_duration, width, height),
            encoding="utf-8",
        )

    # Step 5: Optional Vibe-Motion animated overlays exported directly from motion_library
    motion_clips = []
    exported_motion_pages = []
    for idx, overlay in enumerate(motion_overlays or [], 1):
        if not isinstance(overlay, dict) or not overlay.get("asset_id"):
            continue
        exported = motion_library.export_to_openfilm_project(
            db_path,
            asset_id=overlay["asset_id"],
            film_dir=str(target_dir),
            filename=overlay.get("filename"),
        )
        exported_path = Path(exported["page_path"])
        rel_src = exported_path.relative_to(target_dir).as_posix()
        motion_clips.append(
            {
                "src": rel_src,
                "at": overlay.get("at", 0.0),
                "duration": overlay.get("duration") or exported.get("asset", {}).get("duration"),
                "left": overlay.get("left"),
                "top": overlay.get("top"),
                "width": overlay.get("width"),
                "height": overlay.get("height"),
            }
        )
        exported_motion_pages.append(
            {
                "asset_id": overlay["asset_id"],
                "page_path": str(exported_path),
                "rel_src": rel_src,
                "at": overlay.get("at", 0.0),
            }
        )

    # Step 6: Write film.html + rough-cut manifest
    film_html_path = target_dir / "film.html"
    film_html_path.write_text(
        _render_film_html(
            title=resolved_title,
            width=width,
            height=height,
            video_rel_src="assets/main_clean.mp4",
            cut_segments=cut_segments,
            edited_duration=edited_duration,
            has_captions_page=captions_page_path is not None,
            motion_clips=motion_clips,
            jump_cut_zoom=jump_cut_zoom,
        ),
        encoding="utf-8",
    )

    manifest = {
        "project_id": project_id,
        "title": resolved_title,
        "source_video": str(src),
        "clean_video": str(clean_video),
        "viewport": {"width": width, "height": height, "orientation": media_meta["orientation"]},
        "audio": {
            "applied": audio_info["applied"],
            "denoiser": audio_info["denoiser"],
            "target_lufs": audio_info["target_lufs"],
        },
        "cuts": cut_info,
        "subtitles": {
            "count": len(timeline_subtitles),
            "vtt_path": str(vtt_path) if vtt_path.is_file() else None,
            "srt_path": str(srt_path) if srt_path.is_file() else None,
            "captions_page": str(captions_page_path) if captions_page_path else None,
            "error": transcription_error,
        },
        "motion_pages": exported_motion_pages,
    }
    (target_dir / ".sunbird-rough-cut.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    # Mirror handoff & bind project if project_id was supplied
    if project_id:
        view = repository.get_full_project_view(db_path, project_id, include_history=False)
        if view and view.get("current_script"):
            handoff = handoff_service.export_production_handoff(db_path, base_dir=base_dir, project_id=project_id)
            local_handoff = target_dir / ".sunbird-handoff"
            local_handoff.mkdir(parents=True, exist_ok=True)
            (local_handoff / "teleprompter.txt").write_text(handoff["teleprompter_text"], encoding="utf-8")
            (local_handoff / "shoot-list.md").write_text(handoff["shoot_list_md"], encoding="utf-8")
            (local_handoff / "editing-brief.json").write_text(
                json.dumps(handoff["editing_brief"], ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        repository.update_creation_project(db_path, project_id, openfilm_dir=str(target_dir))

    render_sync_result = None
    if render:
        if not project_id:
            raise ValueError("启用 render=True 自动同步成片时，请提供 project_id")
        render_sync_result = openfilm_service.render_and_sync_openfilm(
            db_path,
            base_dir=base_dir,
            project_id=project_id,
            film_dir=str(target_dir),
            subtitle_path=str(srt_path) if srt_path.is_file() else None,
            runner=runner,
        )

    studio_info = None
    if open_studio:
        studio_info = openfilm_service.open_in_openfilm_studio(
            film_dir=str(target_dir),
            open_browser=True,
            runner=runner,
        )

    return {
        "film_dir": str(target_dir),
        "film_html_path": str(film_html_path),
        "clean_video_path": str(clean_video),
        "vtt_path": str(vtt_path) if vtt_path.is_file() else None,
        "srt_path": str(srt_path) if srt_path.is_file() else None,
        "captions_page_path": str(captions_page_path) if captions_page_path else None,
        "viewport": manifest["viewport"],
        "audio": manifest["audio"],
        "source_duration_sec": cut_info["source_duration_sec"],
        "edited_duration_sec": edited_duration,
        "removed_silence_sec": cut_info["removed_silence_sec"],
        "segment_count": len(cut_segments),
        "subtitle_count": len(timeline_subtitles),
        "transcription_error": transcription_error,
        "motion_pages": exported_motion_pages,
        "render_sync": render_sync_result,
        "studio": studio_info,
    }


def inspect_openfilm_project(
    db_path,
    project_id=None,
    film_dir=None,
    target=None,
    full=False,
    loudness=None,
    runner=None,
):
    """Run `openfilm look` on a project directory to inspect frames, contact sheets, and loudness."""
    resolved_dir = film_dir
    if not resolved_dir and project_id:
        row = repository.get_creation_project_row(db_path, project_id)
        if row and row.get("openfilm_dir"):
            resolved_dir = row["openfilm_dir"]
    if not resolved_dir:
        raise ValueError("缺少 film_dir 或已绑定 OpenFilm 工程的 project_id")

    folder = Path(resolved_dir).expanduser().resolve()
    if not folder.is_dir():
        raise ValueError(f"OpenFilm 工程目录不存在：{folder}")

    args = ["look"]
    if target:
        args.append(str(target))
    if full:
        args.append("--full")
    if loudness is not None:
        args.append(f"--loudness={float(loudness):.1f}")

    proc = openfilm_service._run_openfilm(args, cwd=folder, open_browser=False, timeout=180, runner=runner)
    output = f"{proc.stdout or ''}\n{proc.stderr or ''}".strip()
    return {
        "film_dir": str(folder),
        "command": ["openfilm", *args],
        "output": output,
    }
