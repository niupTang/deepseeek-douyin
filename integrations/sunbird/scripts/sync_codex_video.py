#!/usr/bin/env python3
"""Register a completed Codex render in the local Sunbird workbench."""
import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from backend_app.modules.codex_video_projects.store import register_delivery, registry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", type=Path, required=True)
    parser.add_argument("--manifest", type=Path)
    parser.add_argument("--cover", type=Path)
    parser.add_argument("--openfilm-dir", type=Path)
    parser.add_argument("--base-dir", type=Path, default=Path(os.environ.get("SAU_BASE_DIR") or Path.home() / ".sunbird-super-agent"))
    args = parser.parse_args()
    manifest = args.manifest or args.video.with_suffix(".workbench.json")
    if args.openfilm_dir is not None and manifest.is_file():
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if isinstance(data, dict):
            data["openfilmDir"] = str(args.openfilm_dir.expanduser().resolve())
            manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    try:
        result = register_delivery(registry(args.base_dir), manifest, args.video, args.cover)
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        parser.exit(1, f"工作台同步失败：{exc}\n")
    print(json.dumps({"status": result, "workbench": "/video-projects"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
