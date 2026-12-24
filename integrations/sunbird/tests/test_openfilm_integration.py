import json
import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask

from backend_app.common.database import ensure_core_tables
from backend_app.modules.codex_video_projects.routes import create_codex_video_blueprint
from backend_app.modules.creator_loop import openfilm_service, repository as creator_repository
from backend_app.modules.mcp_server.handlers import create_direct_mcp_handlers
from backend_app.modules.mcp_server.jsonrpc import handle_jsonrpc_message
from backend_app.modules.mcp_server.tools import describe_tools


class OpenFilmIntegrationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.base_dir = Path(self.tmp.name)
        self.db_path = self.base_dir / "db" / "database.db"
        self.of_home = self.base_dir / ".openfilm"
        self.of_home.mkdir(parents=True, exist_ok=True)
        ensure_core_tables(self.db_path)
        creator_repository.ensure_tables(self.db_path)
        self.handlers_factory = create_direct_mcp_handlers(self.db_path, base_dir=self.base_dir)

    def tearDown(self):
        self.tmp.cleanup()

    def _call_mcp(self, tool_name, arguments=None):
        resp = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": tool_name, "arguments": arguments or {}},
            },
            describe_tools,
            self.handlers_factory,
        )
        self.assertNotIn("error", resp, resp)
        self.assertFalse(resp["result"]["isError"], resp["result"])
        return resp["result"]["structuredContent"]

    def _make_sample_mp4(self, path):
        subprocess.run(
            [
                "ffmpeg", "-nostdin", "-y", "-v", "error",
                "-f", "lavfi", "-i", "color=c=black:s=320x240:d=1",
                "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                str(path),
            ],
            check=True,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_openfilm_list_init_render_sync_and_open_route(self):
        fake_bin = self.base_dir / "fake-openfilm"
        fake_bin.write_text("#!/bin/sh\nexit 0\n", encoding="utf-8")
        film_dir = self.base_dir / "my-film"
        film_dir.mkdir()
        (self.of_home / "run.json").write_text(
            json.dumps({"pid": 1234, "origin": "http://127.0.0.1:4747", "filmOrigin": "http://localhost:4748"}),
            encoding="utf-8",
        )
        (self.of_home / "studio.json").write_text(
            json.dumps({"recent": [{"id": "abc", "path": str(film_dir), "openedAt": 1796998933546}]}),
            encoding="utf-8",
        )

        # Create project & script via MCP
        self._call_mcp("create_creation_project", {"project_id": "of-demo", "title": "OpenFilm 整合测试"})
        self._call_mcp(
            "save_script_version",
            {"project_id": "of-demo", "full_text": "第一句测试。\n第二句测试。"},
        )

        calls = []
        real_run = subprocess.run

        def fake_runner(cmd, *args, **kwargs):
            if str(cmd[0]) != str(fake_bin):
                return real_run(cmd, *args, **kwargs)
            calls.append(cmd)
            if "open" in cmd:
                target = Path(cmd[-1]) if len(cmd) > 2 else film_dir
                (target / "film.html").write_text("<html></html>", encoding="utf-8")
                return SimpleNamespace(returncode=0, stdout="Studio ready at http://127.0.0.1:4747\n", stderr="")
            if "render" in cmd:
                out_idx = cmd.index("--out") + 1
                real_run(
                    [
                        "ffmpeg", "-nostdin", "-y", "-v", "error",
                        "-f", "lavfi", "-i", "color=c=black:s=320x240:d=1",
                        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono",
                        "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                        str(cmd[out_idx]),
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                    timeout=30,
                )
                return SimpleNamespace(returncode=0, stdout="Rendered\n", stderr="")
            return SimpleNamespace(returncode=0, stdout="", stderr="")

        env_patch = {"OPENFILM_HOME": str(self.of_home), "OPENFILM_BIN": str(fake_bin)}
        with patch.dict(os.environ, env_patch), patch.object(openfilm_service.subprocess, "run", side_effect=fake_runner):
            recent = self._call_mcp("openfilm_list_recent", {"limit": 10})
            self.assertEqual(len(recent["items"]), 1)
            self.assertEqual(recent["status"]["studio_origin"], "http://127.0.0.1:4747")

            inited = self._call_mcp(
                "openfilm_init_project",
                {"project_id": "of-demo", "film_dir": str(film_dir), "open_studio": False},
            )
            self.assertTrue((film_dir / "film.html").is_file())
            self.assertTrue((film_dir / ".sunbird-handoff" / "editing-brief.json").is_file())
            self.assertEqual(inited["project"]["openfilm_dir"], str(film_dir.resolve()))

            # Render + auto-sync delivery into Sunbird /video-projects
            # Note: _extract_cover_frame uses subprocess.run inside openfilm_service, so provide a real cover
            # OR let real ffmpeg extract frame by only patching _run_openfilm.
            cover_png = film_dir / "cover.png"
            subprocess.run(
                ["ffmpeg", "-nostdin", "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=blue:s=160x90:d=0.1", "-frames:v", "1", str(cover_png)],
                check=True,
                capture_output=True,
                timeout=20,
            )
            synced = self._call_mcp(
                "openfilm_render_and_sync",
                {"project_id": "of-demo", "version_id": "v1", "version_label": "OpenFilm 初版"},
            )
            self.assertEqual(synced["status"], "created")
            self.assertEqual(synced["cover_source"], "discovered")
            self.assertEqual(synced["subtitle_source"], "generated_fallback")

            # Verify /video-projects returns openfilmDir and /open-openfilm works
            app = Flask(__name__)
            app.register_blueprint(create_codex_video_blueprint(self.base_dir, "test-secret", get_db_path=lambda: self.db_path))
            client = app.test_client()

            listed = client.get("/video-projects").json["data"]["items"]
            self.assertEqual(len(listed), 1)
            self.assertEqual(listed[0]["id"], "of-demo")
            self.assertEqual(listed[0]["openfilmDir"], str(film_dir.resolve()))

            opened = client.post("/video-projects/of-demo/open-openfilm", json={})
            self.assertEqual(opened.status_code, 200)
            self.assertEqual(opened.json["data"]["studio_url"], "http://127.0.0.1:4747")
            self.assertEqual(opened.json["data"]["film_dir"], str(film_dir.resolve()))


if __name__ == "__main__":
    unittest.main()
