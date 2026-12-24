import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from backend_app.modules.creator_loop import editing_service, repository as creator_repo
from backend_app.modules.materials import motion_library


def _synthesize_talking_head_mp4(target_path: Path):
    """Synthesize a real 5s portrait MP4 with [0-1.5s tone] + [1.5-3.2s silence] + [3.2-5.0s tone]."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        raise unittest.SkipTest("ffmpeg not installed")
    subprocess.run(
        [
            ffmpeg,
            "-nostdin",
            "-y",
            "-v",
            "error",
            "-f",
            "lavfi",
            "-i",
            "color=c=0x1e293b:s=720x1280:r=30:d=5",
            "-f",
            "lavfi",
            "-i",
            (
                "aevalsrc=exprs='if(lt(t,1.5),0.3*sin(2*PI*440*t),"
                "if(lt(t,3.2),0,0.3*sin(2*PI*520*t)))':s=48000:d=5"
            ),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            str(target_path),
        ],
        check=True,
        capture_output=True,
        text=True,
        timeout=60,
    )


class KouboEditingPipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base_dir = Path(self.tmp.name)
        (self.base_dir / "db").mkdir(parents=True, exist_ok=True)
        self.db_path = self.base_dir / "db" / "database.db"
        creator_repo.ensure_tables(self.db_path)
        motion_library.ensure_tables(self.db_path)

    def tearDown(self):
        self.tmp.cleanup()

    def test_build_speech_segments_and_subtitle_remap(self):
        segments = editing_service.build_speech_segments(
            total_duration=10.0,
            silences=[(2.0, 4.0), (7.0, 8.5)],
            pad_sec=0.1,
            min_clip_sec=0.35,
        )
        self.assertEqual(len(segments), 3)
        self.assertAlmostEqual(segments[0]["src_start"], 0.0, places=2)
        self.assertAlmostEqual(segments[0]["src_end"], 2.1, places=2)
        self.assertAlmostEqual(segments[1]["src_start"], 3.9, places=2)
        self.assertAlmostEqual(segments[1]["timeline_start"], 2.1, places=2)

        remapped = editing_service.remap_subtitles_to_timeline(
            [
                {"start": 0.2, "end": 1.8, "text": "第一句口播"},
                {"start": 2.4, "end": 3.5, "text": "完全在静音里"},
                {"start": 4.2, "end": 6.5, "text": "第二句核心观点"},
            ],
            segments,
        )
        self.assertEqual(len(remapped), 2)
        self.assertEqual(remapped[0]["text"], "第一句口播")
        self.assertEqual(remapped[1]["text"], "第二句核心观点")
        self.assertAlmostEqual(remapped[1]["start"], 2.4, places=2)

    def test_end_to_end_rough_cut_denoise_silence_cut_subtitles_and_motion_overlay(self):
        raw_mp4 = self.base_dir / "raw_koubo.mp4"
        _synthesize_talking_head_mp4(raw_mp4)

        project = creator_repo.create_creation_project(
            self.db_path,
            title="AI 口播一键粗剪测试",
            user_claim="剪辑必须自动化",
            project_id="test-koubo-edit",
        )
        assets = motion_library.list_assets(self.db_path, limit=10)
        first_asset_id = assets[0]["id"]

        def fake_transcriber(_media_path):
            return (
                {
                    "engine": "faster-whisper",
                    "language": "zh",
                    "duration": 5.0,
                    "text": "大家好这是第一段。去掉中间停顿看第二段。",
                    "segments": [
                        {"start": 0.1, "end": 1.4, "text": "大家好这是第一段"},
                        {"start": 3.3, "end": 4.8, "text": "去掉中间停顿看第二段"},
                    ],
                },
                "base",
            )

        pid = project["project_id"]
        result = editing_service.rough_cut_to_openfilm(
            self.db_path,
            base_dir=self.base_dir,
            source_video=raw_mp4,
            project_id=pid,
            denoise=True,
            remove_silence=True,
            silence_db=-30.0,
            min_silence_sec=0.4,
            pad_sec=0.1,
            transcribe=True,
            jump_cut_zoom=True,
            burn_captions_track=True,
            motion_overlays=[{"asset_id": first_asset_id, "at": 0.5, "duration": 2.0}],
            transcriber=fake_transcriber,
        )

        # Verify silence was detected and trimmed non-destructively
        self.assertEqual(result["viewport"]["orientation"], "portrait")
        self.assertEqual(result["viewport"]["width"], 1080)
        self.assertEqual(result["viewport"]["height"], 1920)
        self.assertTrue(result["audio"]["applied"])
        self.assertEqual(result["segment_count"], 2)
        self.assertGreater(result["removed_silence_sec"], 1.0)
        self.assertLess(result["edited_duration_sec"], 4.0)

        # Verify generated OpenFilm artifacts
        film_dir = Path(result["film_dir"])
        film_html = (film_dir / "film.html").read_text(encoding="utf-8")
        self.assertIn('width=1080, height=1920', film_html)
        self.assertIn('assets/main_clean.mp4#t=', film_html)
        self.assertIn('pages/captions.html', film_html)
        self.assertIn('class="aroll jump-in"', film_html)
        self.assertEqual(len(result["motion_pages"]), 1)
        self.assertIn(result["motion_pages"][0]["rel_src"], film_html)

        # Verify sidecar VTT & timeline-aligned SRT
        vtt_text = Path(result["vtt_path"]).read_text(encoding="utf-8")
        srt_text = Path(result["srt_path"]).read_text(encoding="utf-8")
        self.assertTrue(vtt_text.startswith("WEBVTT"))
        self.assertIn("大家好这是第一段", srt_text)
        self.assertIn("去掉中间停顿看第二段", srt_text)

        # Verify OpenFilm directory bound back to creation project
        updated_project = creator_repo.get_creation_project_row(self.db_path, pid)
        self.assertEqual(updated_project["openfilm_dir"], str(film_dir))

        # Verify inspect_openfilm_project command construction
        fake_proc = mock.Mock(returncode=0, stdout="loudness: -14.1 LUFS\nOK", stderr="")
        with mock.patch("backend_app.modules.creator_loop.openfilm_service.find_openfilm_bin", return_value="/usr/bin/openfilm"):
            inspected = editing_service.inspect_openfilm_project(
                self.db_path,
                project_id=pid,
                target="0-3",
                loudness=-14,
                runner=lambda args, **kwargs: fake_proc,
            )
        self.assertEqual(inspected["command"], ["openfilm", "look", "0-3", "--loudness=-14.0"])
        self.assertIn("-14.1 LUFS", inspected["output"])


if __name__ == "__main__":
    unittest.main()
