import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from flask import Flask

from backend_app.modules.account_diagnosis import repository as diag_repo
from backend_app.modules.auth.security import configure_auth_policy
from backend_app.modules.mcp_server.handlers import create_direct_mcp_handlers
from backend_app.modules.mcp_server.routes import create_mcp_blueprint
from backend_app.modules.mcp_server.tools import describe_tools


class FakeSerializer:
    def loads(self, token, max_age=None):
        raise ValueError("invalid")


class FakeLicenseRegistry:
    def __init__(self, valid=True, message="授权未激活，请先在太阳鸟工作台完成云端激活"):
        self.valid = valid
        self.message = message

    def context(self):
        if not self.valid:
            return None
        return mock.Mock(payload={"credentialId": "cred_test_001"})

    def status(self):
        return {
            "valid": self.valid,
            "activated": self.valid,
            "credential_id": "cred_test_001" if self.valid else "",
            "message": "" if self.valid else self.message,
        }


def _init_test_db(db_path: Path):
    import sqlite3

    with sqlite3.connect(db_path) as conn:
        conn.execute(
            """
            CREATE TABLE user_info (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type INTEGER,
                filePath TEXT,
                userName TEXT,
                status INTEGER DEFAULT 1,
                follower_count INTEGER DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE douyin_own_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT,
                sec_uid TEXT,
                user_info_id INTEGER
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE douyin_own_videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER,
                aweme_id TEXT,
                title TEXT,
                published_at TEXT,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE douyin_own_video_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id INTEGER,
                play_count INTEGER DEFAULT 0,
                completion_rate REAL DEFAULT 0,
                five_sec_completion_rate REAL DEFAULT 0,
                cover_click_rate REAL DEFAULT 0,
                two_sec_bounce_rate REAL DEFAULT 0,
                avg_play_duration REAL DEFAULT 0,
                like_count INTEGER DEFAULT 0,
                share_count INTEGER DEFAULT 0,
                comment_count INTEGER DEFAULT 0,
                collect_count INTEGER DEFAULT 0,
                profile_visit_count INTEGER DEFAULT 0,
                follower_delta INTEGER DEFAULT 0
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE publish_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                platform_type INTEGER,
                title TEXT,
                tags TEXT,
                file_list TEXT,
                account_list TEXT,
                user_info_id INTEGER,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE douyin_benchmark_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sec_uid TEXT,
                nickname TEXT,
                homepage_url TEXT,
                follower_count INTEGER DEFAULT 0,
                video_count INTEGER DEFAULT 0,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            """
            CREATE TABLE douyin_benchmark_videos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                account_id INTEGER,
                aweme_id TEXT,
                title TEXT,
                desc TEXT,
                digg_count INTEGER DEFAULT 0,
                comment_count INTEGER DEFAULT 0,
                share_count INTEGER DEFAULT 0,
                collect_count INTEGER DEFAULT 0,
                duration_ms INTEGER DEFAULT 30000,
                publish_time INTEGER DEFAULT 1700000000,
                created_at TEXT DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        # Seed own account + video
        conn.execute(
            "INSERT INTO user_info (id, type, filePath, userName, status, follower_count) "
            "VALUES (1, 3, 'cookies/own.json', '太阳鸟测试号', 1, 12500)"
        )
        conn.execute(
            "INSERT INTO douyin_own_accounts (id, name, sec_uid, user_info_id) "
            "VALUES (10, '太阳鸟测试号', 'sec_own_1', 1)"
        )
        conn.execute(
            "INSERT INTO douyin_own_videos (id, account_id, aweme_id, title, published_at) "
            "VALUES (100, 10, 'aweme_own_1', '口播开头3秒怎么抓人', '2026-12-20 12:00:00')"
        )
        conn.execute(
            "INSERT INTO douyin_own_video_metrics "
            "(video_id, play_count, completion_rate, five_sec_completion_rate, like_count, comment_count, share_count, collect_count) "
            "VALUES (100, 48000, 0.34, 0.68, 1800, 145, 320, 610)"
        )
        # Seed benchmark account + video
        conn.execute(
            "INSERT INTO douyin_benchmark_accounts (id, sec_uid, nickname, homepage_url, follower_count, video_count) "
            "VALUES (20, 'sec_bm_1', '对标拆解博主', 'https://www.douyin.com/user/test', 230000, 1)"
        )
        conn.execute(
            "INSERT INTO douyin_benchmark_videos "
            "(id, account_id, aweme_id, title, desc, digg_count, comment_count, share_count, collect_count) "
            "VALUES (200, 20, 'aweme_bm_1', 'AI工作流实操', 'AI工作流实操', 9600, 420, 880, 2100)"
        )
        conn.commit()
    diag_repo.ensure_tables(db_path)


class DshHostMcpAuthAndDiagnosisTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base_dir = Path(self.tmp.name)
        (self.base_dir / "db").mkdir(parents=True, exist_ok=True)
        self.db_path = self.base_dir / "db" / "database.db"
        _init_test_db(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def _create_app(self, license_registry):
        app = Flask(__name__)
        configure_auth_policy(app, FakeSerializer(), 3600, license_registry)
        app.register_blueprint(create_mcp_blueprint(create_direct_mcp_handlers(self.db_path, self.base_dir)))
        return app

    def test_tool_catalog_contains_37_tools_including_diagnosis_and_editing(self):
        tools = describe_tools()
        names = {tool["name"] for tool in tools}
        self.assertEqual(len(tools), 37)
        self.assertTrue(
            {
                "list_diagnosis_accounts",
                "get_account_diagnosis_facts",
                "run_account_diagnosis",
                "openfilm_rough_cut_project",
                "openfilm_inspect_project",
                "openfilm_transcribe_video",
            }.issubset(names)
        )

    def test_host_token_allows_mcp_when_license_valid_and_returns_dual_envelope(self):
        app = self._create_app(FakeLicenseRegistry(valid=True))
        client = app.test_client()
        with mock.patch.dict(os.environ, {"SUNBIRD_DSH_TOKEN": "host-secret-token-123"}, clear=False):
            resp = client.post(
                "/mcp/invoke",
                json={"name": "list_diagnosis_accounts", "arguments": {"target_type": "all"}},
                headers={"X-Sunbird-Host-Token": "host-secret-token-123"},
            )
        self.assertEqual(resp.status_code, 200)
        payload = resp.get_json()
        self.assertEqual(payload["code"], 200)
        self.assertTrue(payload["success"])
        self.assertEqual(payload["data"], payload["result"])
        self.assertEqual(len(payload["result"]["own_user_accounts"]), 1)
        self.assertEqual(len(payload["result"]["benchmark_accounts"]), 1)

    def test_host_token_never_bypasses_invalid_cloud_license(self):
        app = self._create_app(FakeLicenseRegistry(valid=False, message="云端授权已过期"))
        client = app.test_client()
        with mock.patch.dict(os.environ, {"SUNBIRD_DSH_TOKEN": "host-secret-token-123"}, clear=False):
            resp = client.post(
                "/mcp/invoke",
                json={"name": "list_diagnosis_accounts", "arguments": {}},
                headers={"X-Sunbird-Host-Token": "host-secret-token-123"},
            )
        self.assertEqual(resp.status_code, 403)
        payload = resp.get_json()
        self.assertEqual(payload["code"], 403)
        self.assertFalse(payload["success"])
        self.assertIn("云端授权已过期", payload["message"])

    def test_invalid_or_missing_host_token_rejected_with_401(self):
        app = self._create_app(FakeLicenseRegistry(valid=True))
        client = app.test_client()
        with mock.patch.dict(os.environ, {"SUNBIRD_DSH_TOKEN": "host-secret-token-123"}, clear=False):
            missing = client.post("/mcp/invoke", json={"name": "list_diagnosis_accounts", "arguments": {}})
            wrong = client.post(
                "/mcp/invoke",
                json={"name": "list_diagnosis_accounts", "arguments": {}},
                headers={"X-Sunbird-Host-Token": "wrong-token"},
            )
        self.assertEqual(missing.status_code, 401)
        self.assertEqual(wrong.status_code, 401)

    def test_host_token_only_scoped_to_mcp_routes(self):
        app = self._create_app(FakeLicenseRegistry(valid=True))

        @app.route("/private-admin-endpoint")
        def private_admin():
            return {"ok": True}

        client = app.test_client()
        with mock.patch.dict(os.environ, {"SUNBIRD_DSH_TOKEN": "host-secret-token-123"}, clear=False):
            resp = client.get(
                "/private-admin-endpoint",
                headers={"X-Sunbird-Host-Token": "host-secret-token-123"},
            )
        self.assertEqual(resp.status_code, 401)

    def test_diagnosis_facts_and_run_via_direct_report_and_dsh_structured(self):
        handlers = create_direct_mcp_handlers(self.db_path, self.base_dir)()

        own_facts = handlers["get_account_diagnosis_facts"]({"target_type": "own", "target_id": 1})
        self.assertEqual(own_facts["_meta"]["user_info_id"], 1)
        self.assertEqual(own_facts["_meta"]["own_videos_count"], 1)

        bm_facts = handlers["get_account_diagnosis_facts"]({"target_type": "benchmark", "target_id": 20})
        self.assertEqual(len(bm_facts["videos"]), 1)

        # Path A: Agent persists pre-computed structured report directly
        direct_saved = handlers["run_account_diagnosis"](
            {
                "target_type": "own",
                "target_id": 1,
                "report": {
                    "overall_score": 84,
                    "executive_summary": "完播率优秀，可强化前 3 秒强反差钩子。",
                },
            }
        )
        self.assertEqual(direct_saved["status"], "success")
        self.assertEqual(direct_saved["report"]["overall_score"], 84)

        # Fetch by report_id
        fetched = handlers["run_account_diagnosis"]({"report_id": direct_saved["id"]})
        self.assertEqual(fetched["id"], direct_saved["id"])

        # Path B: Invoke via DSH run_structured
        with mock.patch(
            "backend_app.modules.account_diagnosis.service.run_structured",
            return_value={"overall_score": 88, "executive_summary": "对标账号案例拆解密度高。"},
        ) as mocked_run:
            dsh_saved = handlers["run_account_diagnosis"]({"target_type": "benchmark", "target_id": 20})
        mocked_run.assert_called_once()
        self.assertEqual(dsh_saved["status"], "success")
        self.assertEqual(dsh_saved["report"]["overall_score"], 88)

        # Listing accounts includes summarized recent reports
        listed = handlers["list_diagnosis_accounts"]({"target_type": "all", "include_reports": True})
        self.assertEqual(len(listed["recent_reports"]), 2)
        self.assertEqual(listed["recent_reports"][0]["overall_score"], 88)


if __name__ == "__main__":
    unittest.main()
