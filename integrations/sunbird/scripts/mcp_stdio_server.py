#!/usr/bin/env python3
"""Standard stdio MCP server for Sunbird Creator Closed-Loop.

Usage:
  # Direct local SQLite mode (works even when Sunbird desktop/backend is stopped):
  python scripts/mcp_stdio_server.py --direct-db

  # Proxy mode to running Sunbird HTTP backend:
  python scripts/mcp_stdio_server.py --url http://127.0.0.1:5409 --token <token>
"""

import argparse
import json
import os
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend_app.modules.mcp_server.handlers import create_direct_mcp_handlers
from backend_app.modules.mcp_server.jsonrpc import handle_jsonrpc_message
from backend_app.modules.mcp_server.tools import describe_tools


def _default_base_dir():
    env_dir = os.environ.get("SAU_BASE_DIR", "").strip()
    if env_dir:
        return Path(env_dir).expanduser().resolve()
    home_super = Path.home() / ".sunbird-super-agent"
    if (home_super / "db" / "database.db").is_file() or home_super.is_dir():
        return home_super
    return ROOT


def _proxy_http(url, token, message):
    data = json.dumps(message, ensure_ascii=False).encode("utf-8")
    headers = {
        "Content-Type": "application/json; charset=utf-8",
        "Accept": "application/json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = Request(url.rstrip("/") + "/mcp", data=data, headers=headers, method="POST")
    try:
        with urlopen(req, timeout=180) as resp:
            raw = resp.read().decode("utf-8").strip()
            return json.loads(raw) if raw else None
    except (HTTPError, URLError) as exc:
        req_id = message.get("id") if isinstance(message, dict) else None
        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32000, "message": f"Sunbird HTTP 后端不可用：{exc}"},
        }


def run_stdio_loop(dispatch_fn, stdin=None, stdout=None):
    in_stream = stdin or sys.stdin
    out_stream = stdout or sys.stdout
    for raw_line in in_stream:
        line = raw_line.strip()
        if not line:
            continue
        try:
            message = json.loads(line)
        except json.JSONDecodeError as exc:
            resp = {
                "jsonrpc": "2.0",
                "id": None,
                "error": {"code": -32700, "message": f"Parse error: {exc}"},
            }
        else:
            resp = dispatch_fn(message)
        if resp is not None:
            out_stream.write(json.dumps(resp, ensure_ascii=False) + "\n")
            out_stream.flush()


def main():
    parser = argparse.ArgumentParser(description="Sunbird Creator Loop stdio MCP server")
    parser.add_argument("--direct-db", action="store_true", help="Read/write local SQLite directly without HTTP backend")
    parser.add_argument("--base-dir", type=Path, help="Override Sunbird base directory (defaults to SAU_BASE_DIR or ~/.sunbird-super-agent)")
    parser.add_argument("--db-path", type=Path, help="Explicit path to database.db")
    parser.add_argument("--url", default=os.environ.get("SAU_BACKEND_URL", ""), help="Proxy MCP JSON-RPC calls to HTTP backend")
    parser.add_argument("--token", default=os.environ.get("SAU_TOKEN", ""), help="Bearer token for HTTP proxy mode")
    args = parser.parse_args()

    use_http = bool(args.url) and not args.direct_db
    if use_http:
        dispatch = lambda msg: _proxy_http(args.url, args.token, msg)
    else:
        base_dir = (args.base_dir or _default_base_dir()).expanduser().resolve()
        db_path = (args.db_path or (base_dir / "db" / "database.db")).expanduser().resolve()
        handlers_factory = create_direct_mcp_handlers(db_path, base_dir=base_dir)
        dispatch = lambda msg: handle_jsonrpc_message(msg, describe_tools, handlers_factory)

    run_stdio_loop(dispatch)


if __name__ == "__main__":
    main()
