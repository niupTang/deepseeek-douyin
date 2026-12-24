import io
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from flask import Flask

from backend_app.common.database import connect, ensure_core_tables
from backend_app.modules.benchmark import repository as benchmark_repository
from backend_app.modules.codex_video_projects.store import registry as video_registry
from backend_app.modules.creator_loop import repository as creator_repository
from backend_app.modules.creator_loop.routes import create_creator_loop_blueprint
from backend_app.modules.mcp_server.handlers import create_direct_mcp_handlers
from backend_app.modules.mcp_server.jsonrpc import handle_jsonrpc_message
from backend_app.modules.mcp_server.routes import create_mcp_blueprint
from backend_app.modules.mcp_server.tools import describe_tools
from backend_app.modules.own_content_review import repository as own_repository
from scripts.mcp_stdio_server import run_stdio_loop
from scripts.seed_creator_profile import seed_rules


class CreatorLoopMcpTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.base_dir = Path(self.tmp.name)
        self.db_path = self.base_dir / "db" / "database.db"
        ensure_core_tables(self.db_path)
        benchmark_repository.ensure_tables(self.db_path)
        own_repository.ensure_tables(self.db_path)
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
        result = resp["result"]
        self.assertFalse(result["isError"], result)
        return result["structuredContent"]

    def _seed_external_data(self):
        with connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO douyin_benchmark_videos (id, video_url, title, like_count, author_name)
                VALUES (101, 'https://douyin.com/v/101', 'AI 生成厂房模型对比实测', '12000', '架构师老张')
                """
            )
            conn.execute(
                """
                INSERT INTO douyin_benchmark_video_analysis (video_id, summary, hook, core_viewpoint)
                VALUES (101, '用双模型对比切入软件交付价值', '先给两个模型让观众盲选', '可追溯图纸才是软件公司护城河')
                """
            )
            conn.execute(
                "INSERT INTO douyin_own_accounts (id, name) VALUES (1, '太阳鸟')"
            )
            conn.execute(
                """
                INSERT INTO douyin_own_videos (id, account_id, source_key, title, published_at)
                VALUES (201, 1, 'src-201', '两个厂房模型谁敢拿去报价', '2026-12-16')
                """
            )
            conn.execute(
                """
                INSERT INTO douyin_own_video_metrics (video_id, play_count, like_count, completion_rate, comment_count)
                VALUES (201, 18500, 920, 0.36, 84)
                """
            )
            conn.execute(
                """
                INSERT INTO file_records (filename, filesize, file_path)
                VALUES ('厂房模型_A_图纸.mp4', 12.5, '/tmp/factory_a.mp4')
                """
            )
            conn.commit()

        # Simulate a synced external edit delivery for the same project_id
        version_dir = video_registry(self.base_dir) / "factory-model-quote" / "v1"
        version_dir.mkdir(parents=True, exist_ok=True)
        manifest = {
            "schemaVersion": 1,
            "project": {"id": "factory-model-quote", "title": "两个厂房模型，你敢拿哪一个去报价？"},
            "version": {
                "id": "v1",
                "label": "初剪 v1",
                "engine": "openfilm",
                "createdAt": "2026-12-15T15:00:00+00:00",
                "durationMs": 53000,
                "issues": [
                    {
                        "id": "iss-ab-order",
                        "startMs": 5000,
                        "endMs": 12000,
                        "title": "A/B 模型顺序差点颠倒",
                        "description": "转场后左右位置需要保持固定",
                        "status": "resolved",
                        "severity": "blocking",
                        "fixVersionLabel": "v1",
                    }
                ],
            },
            "files": {},
            "hashes": {},
        }
        (version_dir / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False), encoding="utf-8")

    def test_full_closed_loop_a_to_l_and_evolution_back_to_d(self):
        self._seed_external_data()
        seed_res = seed_rules(self.db_path)
        self.assertEqual(len(seed_res["created"]), 5)
        self.assertEqual(len(seed_rules(self.db_path)["created"]), 0)

        # A: Capture idea
        idea = self._call_mcp(
            "capture_idea",
            {
                "raw_input": "我做了两个厂房模型，第一个按图纸生成，第二个随机生成，想聊聊 AI 对软件公司的影响。",
                "user_claim": "软件公司以后卖的不是画图速度，而是每个数字能查回图纸出处。",
            },
        )
        self.assertEqual(idea["status"], "inbox")

        # E reads A + B + C + D in one call
        ctx = self._call_mcp("search_creation_context", {"query": "厂房模型", "idea_id": idea["id"]})
        self.assertEqual(ctx["idea"]["id"], idea["id"])
        self.assertEqual(len(ctx["profile_rules"]), 5)
        self.assertEqual(len(ctx["benchmark_hits"]), 1)
        self.assertEqual(len(ctx["own_videos"]), 1)
        self.assertEqual(len(ctx["local_materials"]), 1)
        self.assertEqual(len(ctx["recent_editing_issues"]), 1)

        # F: Create project
        proj = self._call_mcp(
            "create_creation_project",
            {
                "project_id": "factory-model-quote",
                "idea_id": idea["id"],
                "title": "两个厂房模型，你敢拿哪一个去报价？",
                "audience_problem": "正在给客户做定制软件的人想知道验收护城河在哪",
                "user_claim": idea["user_claim"],
                "selected_angle": "用客户验收时追问柱子出处讲清软件公司价值",
                "hypothesis": "先给双模型让观众选择比先讲行业背景更能引出验收讨论",
            },
        )
        self.assertEqual(proj["project_id"], "factory-model-quote")

        # G: Add verified and missing evidences
        ev1 = self._call_mcp(
            "add_project_evidence",
            {
                "project_id": "factory-model-quote",
                "source_type": "own_material",
                "author_or_origin": "太阳鸟本人",
                "claim_supported": "A 按图纸生成，B 随机生成",
                "asset_path": "/tmp/factory_a.mp4",
                "verification_status": "verified",
            },
        )
        ev2 = self._call_mcp(
            "add_project_evidence",
            {
                "project_id": "factory-model-quote",
                "source_type": "own_experience",
                "author_or_origin": "太阳鸟本人",
                "claim_supported": "原图纸局部柱子核对",
                "verification_status": "missing",
                "fallback_action": "缺可公开图纸时回真人提出问题，不画虚假对应线",
            },
        )
        self.assertEqual(ev2["verification_status"], "missing")

        # H: Save clean script (v1) and verify timecode rejection
        bad_resp = handle_jsonrpc_message(
            {
                "jsonrpc": "2.0",
                "id": 2,
                "method": "tools/call",
                "params": {
                    "name": "save_script_version",
                    "arguments": {
                        "project_id": "factory-model-quote",
                        "full_text": "00:00-00:05 这两个厂房模型你敢拿哪个报价？",
                    },
                },
            },
            describe_tools,
            self.handlers_factory,
        )
        self.assertTrue(bad_resp["result"]["isError"])

        script_v1 = self._call_mcp(
            "save_script_version",
            {
                "project_id": "factory-model-quote",
                "full_text": "这两个厂房模型，你敢拿哪一个去报价？\n第一个是根据图纸生成的，第二个是随机生成的。",
                "segments": [
                    {"id": "seg_01", "purpose": "hook", "text": "这两个厂房模型，你敢拿哪一个去报价？", "locked": True},
                    {"id": "seg_02", "purpose": "reveal", "text": "第一个是根据图纸生成的，第二个是随机生成的。", "locked": False},
                ],
                "applied_rule_ids": ["rule_core_one_problem"],
                "applied_evidence_ids": [ev1["id"], ev2["id"]],
            },
        )
        self.assertEqual(script_v1["version_no"], 1)
        self.assertFalse(script_v1["conflict"])

        # Optimistic lock conflict preserves both versions without clobbering v1
        conflict_save = self._call_mcp(
            "save_script_version",
            {
                "project_id": "factory-model-quote",
                "base_version": 0,
                "full_text": "并发修改的另一版开头。",
            },
        )
        self.assertTrue(conflict_save["conflict"])
        self.assertEqual(conflict_save["version_no"], 2)
        self.assertEqual(conflict_save["current_version"], 1)

        # I: Save shoot & edit plan and export handoff bundle
        plan_v1 = self._call_mcp(
            "save_shoot_edit_plan",
            {
                "project_id": "factory-model-quote",
                "plan": {
                    "shooting_groups": [{"group": "真人口播", "segment_ids": ["seg_01", "seg_02"], "status": "todo"}],
                    "segment_shots": [
                        {
                            "segment_id": "seg_01",
                            "visual_mode": "evidence",
                            "instruction": "双画面同角度展示 A/B 模型",
                            "asset_labels": ["A_图纸", "B_随机"],
                            "fallback": "无",
                        }
                    ],
                    "cover_spec": {"headline": "这两个模型，你敢用哪个报价？", "layout": "人物占半幅"},
                    "preflight_checks": [{"rule_id": "rule_editing_evidence_sync", "check": "确认 A/B 顺序不颠倒"}],
                },
            },
        )
        self.assertEqual(plan_v1["version_no"], 1)

        handoff = self._call_mcp("export_production_handoff", {"project_id": "factory-model-quote"})
        self.assertTrue(Path(handoff["files"]["teleprompter"]).is_file())
        self.assertTrue(Path(handoff["files"]["shoot_list"]).is_file())
        self.assertTrue(Path(handoff["files"]["editing_brief"]).is_file())
        self.assertEqual(handoff["editing_brief"]["projectId"], "factory-model-quote")

        # J -> K: Deliveries & publish binding & feedback
        deliveries = self._call_mcp("get_project_deliveries", {"project_id": "factory-model-quote"})
        self.assertEqual(len(deliveries["versions"]), 1)
        self.assertEqual(len(deliveries["resolved_issues"]), 1)

        bound = self._call_mcp(
            "bind_published_work",
            {"project_id": "factory-model-quote", "publish_status": "published", "own_video_id": "201"},
        )
        self.assertEqual(bound["feedback"]["publish_status"], "published")
        self.assertEqual(bound["feedback"]["metrics_snapshot"]["play_count"], 18500)

        fb = self._call_mcp(
            "record_project_feedback",
            {
                "project_id": "factory-model-quote",
                "keep_next": "开场前 5 秒双实物盲选互动很好",
                "change_next": "第 2 段停顿稍长，下次直接切对比标签",
                "experiment_next": "下一条测一下实物+图纸同框缩放",
                "audience_comments": [{"text": "甲方确实只认能查出处的报价", "tag": "praise"}],
            },
        )
        self.assertEqual(len(fb["editing_issues"]), 1)

        # L -> D: Propose rule update, verify NOT active before approval, then approve!
        proposed = self._call_mcp(
            "propose_rule_updates",
            {
                "feedback_id": fb["id"],
                "proposals": [
                    {
                        "action": "create",
                        "reason": "盲选实物开场评论区讨论率明显更高",
                        "rule": {
                            "id": "rule_opening_blind_ab",
                            "category": "opening_rule",
                            "title": "有双版本实物时优先用盲选提问开场",
                            "rule_text": "前 5 秒并排展示 A/B 实物，不提前揭晓答案，直接抛选择题。",
                            "confidence": "confirmed",
                        },
                    }
                ],
            },
        )
        proposal_id = proposed["added"][0]["proposal_id"]

        # Must NOT appear in active profile before user approval
        before_profile = self._call_mcp("get_creator_profile", {})
        self.assertNotIn("rule_opening_blind_ab", [r["id"] for r in before_profile["rules"]])

        applied = self._call_mcp(
            "apply_rule_updates",
            {
                "feedback_id": fb["id"],
                "decisions": [{"proposal_id": proposal_id, "decision": "approved"}],
            },
        )
        self.assertEqual(len(applied["applied_rules"]), 1)

        # Now appears automatically in next search_creation_context (closed loop complete!)
        next_ctx = self._call_mcp("search_creation_context", {"query": "模型"})
        self.assertIn("rule_opening_blind_ab", [r["id"] for r in next_ctx["profile_rules"]])

    def test_unpublished_and_published_no_metrics_states_are_distinct(self):
        proj_a = self._call_mcp("create_creation_project", {"title": "未发布项目"})
        res_a = self._call_mcp(
            "bind_published_work",
            {"project_id": proj_a["project_id"], "publish_status": "unpublished", "unpublish_reason": "缺素材"},
        )
        self.assertEqual(res_a["feedback"]["publish_status"], "unpublished")
        self.assertEqual(res_a["project"]["stage"], "dropped")

        proj_b = self._call_mcp("create_creation_project", {"title": "刚发布尚无数据"})
        res_b = self._call_mcp(
            "bind_published_work",
            {"project_id": proj_b["project_id"], "publish_status": "published"},
        )
        self.assertEqual(res_b["feedback"]["publish_status"], "published_no_metrics")

    def test_stdio_mcp_protocol_and_http_teleprompter_route(self):
        # Test stdio JSON-RPC loop end-to-end
        lines = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-03-26"}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}),
        ]
        out = io.StringIO()
        run_stdio_loop(
            lambda msg: handle_jsonrpc_message(msg, describe_tools, self.handlers_factory),
            stdin=io.StringIO("\n".join(lines) + "\n"),
            stdout=out,
        )
        responses = [json.loads(line) for line in out.getvalue().splitlines() if line.strip()]
        self.assertEqual(len(responses), 2)
        self.assertEqual(responses[0]["result"]["serverInfo"]["name"], "sunbird-creator-mcp")
        tool_names = {t["name"] for t in responses[1]["result"]["tools"]}
        self.assertTrue({"capture_idea", "search_creation_context", "export_production_handoff", "apply_rule_updates"} <= tool_names)

        # Test Flask HTTP routes (/mcp + /creator-loop + signed teleprompter page)
        app = Flask(__name__)
        app.register_blueprint(create_mcp_blueprint(self.handlers_factory))
        app.register_blueprint(create_creator_loop_blueprint(lambda: self.db_path, self.base_dir, "test-secret"))
        client = app.test_client()

        mcp_resp = client.post("/mcp", json={"jsonrpc": "2.0", "id": 9, "method": "ping"})
        self.assertEqual(mcp_resp.status_code, 200)
        self.assertEqual(mcp_resp.json["result"], {})

        proj = client.post("/creator-loop/projects", json={"title": "提词测试"}).json["data"]
        client.post(
            f"/creator-loop/projects/{proj['project_id']}/script",
            json={"full_text": "第一句口播测试。\n第二句口播测试。"},
        )
        link = client.get(f"/creator-loop/projects/{proj['project_id']}/teleprompter-link").json["data"]
        page = client.get(link["path"])
        self.assertEqual(page.status_code, 200)
        self.assertIn("第一句口播测试", page.get_data(as_text=True))
        self.assertEqual(client.get("/assets/creator-teleprompter/invalid-ticket").status_code, 404)


if __name__ == "__main__":
    unittest.main()
