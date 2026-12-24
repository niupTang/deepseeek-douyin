#!/usr/bin/env python3
"""Seed initial Sunbird creator profile rules (idempotent)."""

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend_app.modules.creator_loop import repository

DEFAULT_RULES = [
    {
        "id": "rule_core_one_problem",
        "category": "structure_rule",
        "title": "一条视频只解决一个观众问题",
        "rule_text": "开篇直奔具体问题或实物对比，不先铺陈宏大行业背景；结尾完整回答开场问题即收尾，不强加无意义下集预告。",
    },
    {
        "id": "rule_taboo_no_fabrication",
        "category": "taboo",
        "title": "禁止编造亲历与无依据数字",
        "rule_text": "用户已给出的判断原样保留，绝不把对标作者的经历、报价或成绩改写成太阳鸟本人经历；无法核验的金额或图纸细节一律回真人口播，不放模拟数字。",
    },
    {
        "id": "rule_shooting_visual_intent",
        "category": "shooting_rule",
        "title": "每句先定看人、看证据还是看操作",
        "rule_text": "先明确每一段口播观众应该看人、看实物证据还是看操作录屏，再决定是否加运镜；情绪表达段留出真人眼神和手势。",
    },
    {
        "id": "rule_editing_evidence_sync",
        "category": "editing_pitfall",
        "title": "数字、截图与素材顺序同口径核对",
        "rule_text": "交付前带声音核对：数字与截图同口径，换观点即撤旧证据，主讲全屏就收同人小窗，字幕与字卡校同词、结论跟随原声；多素材对比（如 A/B）必须按素材 ID 核对顺序。",
    },
    {
        "id": "rule_editing_funasr_review",
        "category": "editing_pitfall",
        "title": "转写核对工具名、人名、数字与剪口",
        "rule_text": "口播转写保留源时间字幕，与原声核对工具名、人名、数字与剪口；基础词表仅作校对提醒，识别错误在校稿中修正后再剪。",
    },
]


def seed_rules(db_path):
    repository.ensure_tables(db_path)
    created = []
    skipped = []
    for item in DEFAULT_RULES:
        if repository.get_creator_rule(db_path, item["id"]):
            skipped.append(item["id"])
            continue
        rule = repository.upsert_creator_rule(
            db_path,
            category=item["category"],
            title=item["title"],
            rule_text=item["rule_text"],
            rule_id=item["id"],
            confidence="confirmed",
            active=True,
        )
        created.append(rule["id"])
    return {"created": created, "skipped": skipped}


def main():
    parser = argparse.ArgumentParser(description="Seed initial Sunbird creator profile rules")
    parser.add_argument("--base-dir", type=Path)
    parser.add_argument("--db-path", type=Path)
    args = parser.parse_args()
    if args.db_path:
        db_path = args.db_path
    else:
        env_dir = os.environ.get("SAU_BASE_DIR", "").strip()
        base = args.base_dir or (Path(env_dir) if env_dir else Path.home() / ".sunbird-super-agent")
        db_path = base / "db" / "database.db"
    result = seed_rules(db_path)
    print(f"Seeded creator profile rules into {db_path}: created={len(result['created'])}, skipped={len(result['skipped'])}")


if __name__ == "__main__":
    main()
