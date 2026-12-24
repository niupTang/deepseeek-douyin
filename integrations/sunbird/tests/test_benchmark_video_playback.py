import tempfile
import unittest
from pathlib import Path

from flask import Flask

from backend_app.modules.benchmark import video_cache
from backend_app.modules.benchmark.routes import create_benchmark_blueprint


class BenchmarkVideoPlaybackTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.db_path = self.root / "db" / "database.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.download_calls = []

    def tearDown(self):
        self.tmp.cleanup()

    def _fake_download(self, video_url, work_dir):
        self.download_calls.append(video_url)
        out = Path(work_dir) / "source.mp4"
        # Write >4KB valid-looking payload so cache-hit threshold (>4096) passes
        out.write_bytes(b"\x00\x00\x00\x18ftypmp42" + b"A" * 8192)
        return out

    def _make_client(self):
        app = Flask(__name__)
        app.config["SECRET_KEY"] = "test-secret-key"
        noop = lambda *args, **kwargs: None
        bp = create_benchmark_blueprint(
            lambda: self.db_path,
            noop,
            noop,
            noop,
            noop,
            noop,
            noop,
            noop,
            noop,
            noop,
            noop,
            noop,
            noop,
            noop,
            base_dir=self.root,
            secret_key=app.config["SECRET_KEY"],
            download_douyin_video=self._fake_download,
        )
        app.register_blueprint(bp)
        return app.test_client()

    def test_resolve_cache_hit_and_range_streaming(self):
        client = self._make_client()
        url = "https://www.douyin.com/video/7414063678749773108"

        # First call: downloads and caches
        r1 = client.post("/benchmark/douyin/videos/resolve-media", json={"videoUrl": url})
        self.assertEqual(r1.status_code, 200)
        d1 = r1.get_json()["data"]
        self.assertFalse(d1["cached"])
        self.assertEqual(len(self.download_calls), 1)
        self.assertTrue(d1["streamUrl"].startswith("/assets/benchmark-video/"))
        self.assertEqual(d1["filename"], "aweme_7414063678749773108.mp4")

        # Second call: instant cache hit, zero extra downloads
        r2 = client.post("/benchmark/douyin/videos/resolve-media", json={"videoUrl": url})
        self.assertEqual(r2.status_code, 200)
        d2 = r2.get_json()["data"]
        self.assertTrue(d2["cached"])
        self.assertEqual(len(self.download_calls), 1)

        # HTTP Range streaming returns 206 Partial Content
        stream = client.get(d2["streamUrl"], headers={"Range": "bytes=0-15"})
        self.assertEqual(stream.status_code, 206)
        self.assertEqual(len(stream.data), 16)
        self.assertTrue(stream.data.startswith(b"\x00\x00\x00\x18ftypmp42"))

        # Attachment download mode
        dl = client.get(f"{d2['streamUrl']}?download=1")
        self.assertEqual(dl.status_code, 200)
        self.assertIn("attachment", dl.headers.get("Content-Disposition", ""))

        # Invalid ticket is rejected with 404
        bad = client.get("/assets/benchmark-video/tampered-ticket")
        self.assertEqual(bad.status_code, 404)

    def test_rejects_non_douyin_url(self):
        client = self._make_client()
        res = client.post(
            "/benchmark/douyin/videos/resolve-media",
            json={"videoUrl": "https://example.com/video/123"},
        )
        self.assertEqual(res.status_code, 400)
        self.assertEqual(len(self.download_calls), 0)

    def test_cache_key_generation(self):
        self.assertEqual(
            video_cache.video_cache_key("https://www.douyin.com/video/1234567890"),
            "aweme_1234567890",
        )


if __name__ == "__main__":
    unittest.main()
