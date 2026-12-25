#!/usr/bin/env python3
"""Automated QA validator for koubo-harness deliverables (implements qa/ACCEPTANCE_RUBRIC.md)."""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

BANNED_PHRASES = [
    "大家好",
    "哈喽大家好",
    "欢迎来到",
    "今天我们来聊聊",
    "今天给大家分享",
    "本期视频",
    "随着人工智能的快速发展",
    "在当今数字化时代",
    "不可否认的是",
    "众所周知",
    "总而言之",
    "综上所述",
    "希望对你有帮助",
    "以上就是今天的全部内容",
    "我们下期再见",
]

VIBE_MOTION_TEMPLATES = [
    "ruler-progress",
    "light-spotlight",
    "fisheye-focus",
    "claude-typer",
    "vinyl-player",
    "candlestick-kline",
    "wechat-chat",
    "chladni-cosmic",
]

STAGE_DIRECTION_RE = re.compile(r"[（(\[【][^）)\]】]{1,24}[）)\]】]")
MARKDOWN_SYNTAX_RE = re.compile(r"(^|\n)\s*(#{1,6}\s|[-*]\s)|\*\*|__|```|`")
TIMECODE_RE = re.compile(r"\b\d{1,2}:\d{2}\b")
EFFECTIVE_CHAR_RE = re.compile(r"[\u4e00-\u9fff0-9A-Za-z]")
HOOK_SIGNAL_RE = re.compile(r"(\d+|别再|为什么|其实|实测|居然|竟然|只有|超过|不是|而是|？|\?)")
CTA_SIGNAL_RE = re.compile(r"(收藏|截图|保存|评论区|告诉我|你会选|选哪|还是|留言|？|\?)")


def count_effective_chars(text: str) -> int:
    return len(EFFECTIVE_CHAR_RE.findall(text or ""))


def validate_deliverable_dir(target_dir: Path) -> dict:
    errors = []
    warnings = []
    checks = {}
    score = 100

    required_files = ["evidence.json", "teleprompter.txt", "script.md", "shoot-edit-plan.md"]
    missing_files = [
        name for name in required_files if not (target_dir / name).is_file() or (target_dir / name).stat().st_size == 0
    ]
    checks["G0_required_files"] = len(missing_files) == 0
    if missing_files:
        errors.append(f"G0 缺少必需交付文件：{', '.join(missing_files)}")
        return {
            "status": "FAIL",
            "score": 0,
            "checked_at": datetime.now(timezone.utc).isoformat(),
            "deliverable_dir": str(target_dir),
            "checks": checks,
            "metrics": {},
            "errors": errors,
            "warnings": warnings,
        }

    teleprompter = (target_dir / "teleprompter.txt").read_text(encoding="utf-8").strip()
    shoot_plan = (target_dir / "shoot-edit-plan.md").read_text(encoding="utf-8").strip()
    try:
        evidence_raw = json.loads((target_dir / "evidence.json").read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        evidence_raw = None
        errors.append(f"G6 evidence.json 不是合法 JSON：{exc}")

    # G1: Teleprompter purity
    g1_issues = []
    if MARKDOWN_SYNTAX_RE.search(teleprompter):
        g1_issues.append("包含 Markdown 格式符号")
    if STAGE_DIRECTION_RE.search(teleprompter):
        g1_issues.append("包含括号镜头/舞台注释")
    if TIMECODE_RE.search(teleprompter):
        g1_issues.append("包含时间码")
    checks["G1_teleprompter_purity"] = len(g1_issues) == 0
    if g1_issues:
        score -= 20
        errors.append("G1 提词器正文不纯净：" + "；".join(g1_issues))

    # G2: Duration & word count (200-310 effective chars ~= 45-65s @ 4.5 chars/s)
    char_count = count_effective_chars(teleprompter)
    est_sec = round(char_count / 4.5, 1)
    checks["G2_length_45_65s"] = 200 <= char_count <= 310
    if not checks["G2_length_45_65s"]:
        score -= 20
        errors.append(f"G2 字数/时长超出红线：当前 {char_count} 字（约 {est_sec} 秒），要求 200–310 字（45–65 秒）")

    # G3: Banned AI clichés
    hit_banned = [phrase for phrase in BANNED_PHRASES if phrase in teleprompter]
    checks["G3_no_banned_phrases"] = len(hit_banned) == 0
    if hit_banned:
        score -= 15
        errors.append("G3 命中禁用慢热/AI味黑名单：" + "、".join(hit_banned))

    # G4: First 3s cold opening hook
    lines = [ln.strip() for ln in teleprompter.splitlines() if ln.strip()]
    first_line = lines[0] if lines else ""
    first_len = count_effective_chars(first_line)
    g4_ok = bool(first_line) and first_len <= 36 and bool(HOOK_SIGNAL_RE.search(first_line))
    checks["G4_cold_opening_hook"] = g4_ok
    if not g4_ok:
        score -= 15
        errors.append(
            f"G4 前 3 秒冷开场不合格：首行长度 {first_len} 字（需 <=36 字且含数字/反差/强痛点信号），首行=「{first_line[:40]}」"
        )

    # G5: Ending engagement CTA (save or comment)
    tail_text = "\n".join(lines[-2:]) if len(lines) >= 2 else (lines[-1] if lines else "")
    g5_ok = bool(CTA_SIGNAL_RE.search(tail_text))
    checks["G5_ending_engagement_hook"] = g5_ok
    if not g5_ok:
        score -= 15
        errors.append("G5 结尾缺少明确的收藏引导或二选一评论提问钩子")

    # G6: Evidence discipline
    items = evidence_raw.get("items") if isinstance(evidence_raw, dict) else evidence_raw
    g6_issues = []
    verified_count = 0
    if not isinstance(items, list) or len(items) < 2:
        g6_issues.append("证据条目少于 2 条")
    else:
        for idx, item in enumerate(items, 1):
            if not isinstance(item, dict):
                g6_issues.append(f"第 {idx} 条证据不是对象")
                continue
            status = str(item.get("verification_status") or "").strip().lower()
            if status not in ("verified", "unverified", "missing"):
                g6_issues.append(f"第 {idx} 条缺少合法 verification_status")
            elif status == "verified":
                verified_count += 1
            else:
                if not str(item.get("fallback_action") or "").strip():
                    g6_issues.append(f"第 {idx} 条非 verified 证据缺少 fallback_action 兜底方案")
        if verified_count < 1:
            g6_issues.append("至少需要 1 条 verification_status=verified 的真实证据")
    checks["G6_evidence_verified"] = len(g6_issues) == 0 and evidence_raw is not None
    if g6_issues:
        score -= 15
        errors.append("G6 证据校验未通过：" + "；".join(g6_issues))

    # G7: Shoot/edit plan completeness (audio/camera prep + Vibe-Motion + fallback + cover/title)
    matched_templates = [tpl for tpl in VIBE_MOTION_TEMPLATES if tpl in shoot_plan]
    g7_missing = []
    if not matched_templates:
        g7_missing.append("未指定任何内置 Vibe-Motion 动画模板 ID")
    if not any(k in shoot_plan for k in ("底噪", "收音", "LUFS", "降噪")):
        g7_missing.append("缺少收音/底噪检查")
    if not any(k in shoot_plan for k in ("兜底", "A-roll", "fallback")):
        g7_missing.append("缺少素材缺失兜底方案")
    if not any(k in shoot_plan for k in ("封面", "标题")):
        g7_missing.append("缺少封面与标题备选")
    checks["G7_shoot_edit_plan"] = len(g7_missing) == 0
    if g7_missing:
        score -= 15
        errors.append("G7 拍剪方案不完整：" + "；".join(g7_missing))

    # Soft pacing warning: long spoken line > 38 chars
    long_lines = [ln for ln in lines if count_effective_chars(ln) > 38]
    if long_lines:
        warnings.append(f"存在 {len(long_lines)} 行较长口播句（>38 字），建议按气口断行以便提词器阅读")
        score -= min(5, len(long_lines) * 2)

    score = max(0, score)
    all_gates_passed = all(checks.values())
    status = "PASS" if (all_gates_passed and score >= 85) else "FAIL"

    return {
        "status": status,
        "score": score,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "deliverable_dir": str(target_dir),
        "checks": checks,
        "metrics": {
            "effective_chars": char_count,
            "estimated_sec": est_sec,
            "line_count": len(lines),
            "verified_evidence_count": verified_count,
            "matched_vibe_motion_templates": matched_templates,
        },
        "errors": errors,
        "warnings": warnings,
    }


def main():
    parser = argparse.ArgumentParser(description="Validate koubo-harness deliverable directory.")
    parser.add_argument("deliverable_dir", help="Path to deliverables/<task-id>")
    parser.add_argument("--write-report", action="store_true", help="Write qa-report.json inside deliverable_dir")
    args = parser.parse_args()

    target = Path(args.deliverable_dir).expanduser().resolve()
    report = validate_deliverable_dir(target)
    if args.write_report and target.is_dir():
        (target / "qa-report.json").write_text(
            json.dumps(report, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    sys.exit(0 if report["status"] == "PASS" else 1)


if __name__ == "__main__":
    main()
