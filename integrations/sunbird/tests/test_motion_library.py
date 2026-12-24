import tempfile
import unittest
from pathlib import Path

from flask import Flask

from backend_app.modules.creator_loop import context_service, repository as creator_repo
from backend_app.modules.materials import motion_library
from backend_app.modules.materials.routes import create_materials_blueprint
from backend_app.modules.mcp_server.handlers import create_direct_mcp_handlers
from backend_app.modules.mcp_server.jsonrpc import handle_jsonrpc_message
from backend_app.modules.mcp_server.tools import describe_tools


class MotionLibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db_path = self.root / "db" / "database.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.film_dir = self.root / "demo_film"
        self.film_dir.mkdir(parents=True, exist_ok=True)
        (self.film_dir / "film.html").write_text("<html></html>", encoding="utf-8")

    def tearDown(self):
        self.tmp.cleanup()

    def test_starter_presets_and_all_eight_vibe_motion_templates_render_openfilm_html(self):
        templates = motion_library.list_templates()
        self.assertEqual(len(templates), 8)

        assets = motion_library.list_assets(self.db_path)
        self.assertEqual(len(assets), 8)

        # Idempotent re-listing does not duplicate presets
        assets_again = motion_library.list_assets(self.db_path)
        self.assertEqual(len(assets_again), 8)

        by_tpl = {a["template_id"]: a for a in assets}
        # Verify authentic vibe-motion renderer signatures
        self.assertIn("uMoireIntensity", motion_library.render_motion_html(by_tpl["fisheye-focus"]))
        self.assertIn("feGaussianBlur", motion_library.render_motion_html(by_tpl["light-spotlight"]))
        self.assertIn("toAnchoredColor", motion_library.render_motion_html(by_tpl["ruler-progress"]))
        self.assertIn("9.2 + (-2.2 - 9.2)", motion_library.render_motion_html(by_tpl["claude-typer"]))
        self.assertIn("repeating-radial-gradient", motion_library.render_motion_html(by_tpl["vinyl-player"]))
        self.assertIn("#e66767", motion_library.render_motion_html(by_tpl["candlestick-kline"]))
        self.assertIn("#95ec69", motion_library.render_motion_html(by_tpl["wechat-chat"]))
        self.assertIn("chladniVal", motion_library.render_motion_html(by_tpl["chladni-cosmic"]))

        for asset in assets:
            export_html = motion_library.render_motion_html(asset, preview_autoplay=False)
            self.assertIn("window.film", export_html)
            self.assertIn("function frame(t)", export_html)
            self.assertNotIn("motion:seek", export_html)

            preview_html = motion_library.render_motion_html(asset, preview_autoplay=True)
            self.assertIn("motion:seek", preview_html)
            self.assertIn("requestAnimationFrame", preview_html)

    def test_custom_html_crud_and_openfilm_export(self):
        custom_src = (
            "<!doctype html><html><body><div id='x'>Hi</div>"
            "<script>window.film={width:1080,height:1920,duration:3.0,ready:true,frame:function(t){}};</script>"
            "</body></html>"
        )
        created = motion_library.create_asset(
            self.db_path,
            name="自定义片尾提示",
            template_id="custom",
            tags=["片尾", "自定义"],
            custom_html=custom_src,
        )
        self.assertEqual(created["category"], "custom")
        self.assertEqual(created["usage_count"], 0)

        preview = motion_library.render_motion_html(created, preview_autoplay=True)
        self.assertIn("motion:seek", preview)
        raw_export = motion_library.render_motion_html(created, preview_autoplay=False)
        self.assertNotIn("motion:seek", raw_export)

        updated = motion_library.update_asset(
            self.db_path, created["id"], name="自定义片尾提示 V2", duration=3.5
        )
        self.assertEqual(updated["name"], "自定义片尾提示 V2")
        self.assertAlmostEqual(updated["duration"], 3.5)

        exported = motion_library.export_to_openfilm_project(
            self.db_path, created["id"], film_dir=str(self.film_dir), filename="outro_cta"
        )
        out_path = Path(exported["page_path"])
        self.assertTrue(out_path.is_file())
        self.assertEqual(exported["relative_path"], "pages/outro_cta.html")
        self.assertEqual(exported["asset"]["usage_count"], 1)

        creator_repo.ensure_tables(self.db_path)
        proj = creator_repo.create_creation_project(self.db_path, title="测试动画导出项目")
        creator_repo.update_creation_project(self.db_path, proj["project_id"], openfilm_dir=str(self.film_dir))
        exported2 = motion_library.export_to_openfilm_project(
            self.db_path, created["id"], project_id=proj["project_id"], filename="bound_page"
        )
        self.assertTrue((self.film_dir / "pages" / "bound_page.html").is_file())
        self.assertEqual(exported2["asset"]["usage_count"], 2)
        self.assertEqual(exported2["asset"]["last_used_project_id"], proj["project_id"])

        ctx = context_service.search_creation_context(self.db_path, base_dir=self.root, query="片尾")
        self.assertTrue(any(m["id"] == created["id"] for m in ctx["motion_assets"]))

        removed = motion_library.delete_asset(self.db_path, created["id"])
        self.assertIsNotNone(removed)
        self.assertIsNone(motion_library.get_asset(self.db_path, created["id"]))

    def test_http_routes_end_to_end(self):
        app = Flask(__name__)
        app.register_blueprint(create_materials_blueprint(lambda: self.db_path, self.root))
        client = app.test_client()

        tpl_res = client.get("/materials/motion/templates")
        self.assertEqual(tpl_res.status_code, 200)
        self.assertEqual(len(tpl_res.get_json()["data"]), 8)

        list_res = client.get("/materials/motion/assets?with_preview=1")
        self.assertEqual(list_res.status_code, 200)
        items = list_res.get_json()["data"]
        self.assertEqual(len(items), 8)
        self.assertIn("window.film", items[0]["preview_html"])

        create_res = client.post(
            "/materials/motion/assets",
            json={
                "name": "完播率跃升尺",
                "template_id": "ruler-progress",
                "tags": ["测试", "刻度"],
                "params": {"labelText": "5秒留存", "phaseOneTarget": 62, "phaseThreeTarget": 94},
            },
        )
        self.assertEqual(create_res.status_code, 200)
        aid = create_res.get_json()["data"]["id"]

        preview_res = client.post(
            "/materials/motion/preview",
            json={"template_id": "light-spotlight", "params": {"labelText": "OPENFILM"}},
        )
        self.assertEqual(preview_res.status_code, 200)
        self.assertIn("OPENFILM", preview_res.get_json()["data"]["html"])

        html_json = client.get(f"/materials/motion/assets/{aid}/html?format=json")
        self.assertEqual(html_json.status_code, 200)
        self.assertIn("5秒留存", html_json.get_json()["data"]["html"])

        export_res = client.post(
            f"/materials/motion/assets/{aid}/export-openfilm",
            json={"film_dir": str(self.film_dir), "filename": "retention_ruler"},
        )
        self.assertEqual(export_res.status_code, 200)
        self.assertEqual(export_res.get_json()["data"]["relative_path"], "pages/retention_ruler.html")
        self.assertTrue((self.film_dir / "pages" / "retention_ruler.html").is_file())

        del_res = client.delete(f"/materials/motion/assets/{aid}")
        self.assertEqual(del_res.status_code, 200)

    def test_mcp_jsonrpc_motion_tools(self):
        get_handlers = create_direct_mcp_handlers(self.db_path, base_dir=self.root)

        list_resp = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "motion_list_assets", "arguments": {"category": "fisheye"}},
            },
            describe_tools,
            get_handlers,
        )
        self.assertFalse(list_resp["result"].get("isError"))
        data = list_resp["result"]["structuredContent"]
        self.assertGreaterEqual(data["count"], 1)
        self.assertEqual(len(data["templates"]), 8)

        create_resp = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "motion_create_asset",
                    "arguments": {
                        "name": "MCP 黑胶单集",
                        "template_id": "vinyl-player",
                        "params": {"songTitle": "EP.20 复盘闭环"},
                    },
                },
            },
            describe_tools,
            get_handlers,
        )
        created = create_resp["result"]["structuredContent"]
        self.assertEqual(created["template_id"], "vinyl-player")

        export_resp = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": {
                    "name": "motion_export_openfilm_page",
                    "arguments": {
                        "asset_id": created["id"],
                        "film_dir": str(self.film_dir),
                        "filename": "mcp_vinyl_card",
                    },
                },
            },
            describe_tools,
            get_handlers,
        )
        exported = export_resp["result"]["structuredContent"]
        self.assertEqual(exported["relative_path"], "pages/mcp_vinyl_card.html")
        self.assertTrue((self.film_dir / "pages" / "mcp_vinyl_card.html").is_file())


if __name__ == "__main__":
    unittest.main()
