from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from PIL import Image
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from uploader.douyin_uploader import main as uploader


class PendingFileChooser:
    def __init__(self, chooser):
        self.chooser = chooser

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        return False

    @property
    async def value(self):
        return self.chooser


class DouyinCoverUploadTest(IsolatedAsyncioTestCase):
    def setUp(self):
        self.publisher = uploader.DouYinVideo("测试", "video.mp4", [], 0, "account.json")
        preview_patch = patch.object(uploader, "wait_for_thumbnail_previews", AsyncMock(),
                                     create=True)
        self.preview_wait = preview_patch.start()
        self.addCleanup(preview_patch.stop)

    def page(self, *, vertical_enabled=False, vertical_error=None, complete_error=None,
             screenshot_error=None):
        events = []

        async def click_vertical(**kwargs):
            events.append("vertical")
            if vertical_error:
                raise vertical_error

        async def click_complete(**kwargs):
            events.append("complete")
            if complete_error:
                raise complete_error

        async def closed(**kwargs):
            events.append("editor-closed")

        opened = Mock(last=Mock(click=AsyncMock()))
        vertical = Mock(is_enabled=AsyncMock(return_value=vertical_enabled),
                        click=AsyncMock(side_effect=click_vertical))
        complete = Mock(click=AsyncMock(side_effect=click_complete),
                        wait_for=AsyncMock(side_effect=closed))
        # The old global file selector must never be involved in a successful upload.
        wrong_input = Mock(last=Mock(set_input_files=AsyncMock(
            side_effect=AssertionError("unrelated hidden file input was used"))))
        page = Mock(
            get_by_text=Mock(return_value=opened),
            get_by_role=Mock(side_effect=lambda role, name, **kwargs:
                             vertical if name == "设置竖封面" else complete),
            locator=Mock(return_value=wrong_input),
            screenshot=AsyncMock(side_effect=screenshot_error),
        )
        return SimpleNamespace(page=page, events=events, vertical=vertical, complete=complete)

    async def test_file_upload_uses_chooser_from_the_visible_upload_control(self):
        chooser = Mock(set_files=AsyncMock())
        button = Mock(click=AsyncMock())
        container = Mock(locator=Mock(return_value=button))
        label = Mock(locator=Mock(return_value=container), click=AsyncMock())
        page = Mock(
            expect_file_chooser=Mock(return_value=PendingFileChooser(chooser)),
            get_by_text=Mock(return_value=label),
        )
        path = Path("the-selected-cover.png")

        await uploader.upload_thumbnail_file(page, path)

        page.expect_file_chooser.assert_called_once_with(timeout=15000)
        page.get_by_text.assert_called_once_with("上传封面", exact=True)
        label.locator.assert_called_once_with("xpath=ancestor::div[.//input[@type='file']][1]")
        container.locator.assert_called_once_with(".semi-upload-drag-area")
        label.click.assert_not_awaited()
        button.click.assert_awaited_once_with(timeout=15000)
        chooser.set_files.assert_awaited_once_with(path)
        page.locator.assert_not_called()

    async def test_file_selection_failure_is_not_treated_as_a_successful_upload(self):
        selection_error = RuntimeError("cover upload rejected")
        chooser = Mock(set_files=AsyncMock(side_effect=selection_error))
        button = Mock(click=AsyncMock())
        container = Mock(locator=Mock(return_value=button))
        label = Mock(locator=Mock(return_value=container), click=AsyncMock())
        page = Mock(
            expect_file_chooser=Mock(return_value=PendingFileChooser(chooser)),
            get_by_text=Mock(return_value=label),
        )

        with self.assertRaises(RuntimeError) as raised:
            await uploader.upload_thumbnail_file(page, Path("cover.png"))

        self.assertIs(selection_error, raised.exception)
        button.click.assert_awaited_once_with(timeout=15000)
        label.click.assert_not_awaited()

    async def test_locked_vertical_cover_uploads_landscape_then_original_before_saving(self):
        state = self.page()
        sizes = []

        async def previews_ready(page):
            self.assertEqual("editor-closed", state.events[-1])
            state.events.append("previews-ready")

        self.preview_wait.side_effect = previews_ready

        async def selected(page, path):
            self.assertIs(state.page, page)
            with Image.open(path) as image:
                sizes.append(image.size)
            state.events.append("upload")

        with TemporaryDirectory() as directory:
            source = Path(directory) / "portrait.png"
            Image.new("RGB", (300, 400), "white").save(source)
            with patch.object(uploader, "upload_thumbnail_file", AsyncMock(side_effect=selected),
                              create=True):
                await self.publisher.set_thumbnail(state.page, source)

        self.assertEqual([(1440, 1080), (300, 400)], sizes)
        self.assertEqual(["upload", "vertical", "upload", "complete", "editor-closed", "previews-ready"],
                         state.events)
        state.vertical.click.assert_awaited_once_with(timeout=60000)
        state.complete.wait_for.assert_awaited_once_with(state="hidden", timeout=15000)
        self.preview_wait.assert_awaited_once_with(state.page)
        state.page.locator.assert_not_called()

    async def test_available_vertical_cover_does_not_upload_a_redundant_horizontal_image(self):
        state = self.page(vertical_enabled=True)
        upload = AsyncMock(side_effect=lambda *args: state.events.append("upload"))

        with patch.object(uploader, "upload_thumbnail_file", upload, create=True):
            await self.publisher.set_thumbnail(state.page, Path("cover.png"))

        self.assertEqual(["vertical", "upload", "complete", "editor-closed"], state.events)
        upload.assert_awaited_once_with(state.page, Path("cover.png"))
        self.preview_wait.assert_awaited_once_with(state.page)
        state.page.locator.assert_not_called()

    async def test_loading_editor_cannot_save_or_continue_after_vertical_timeout(self):
        error = PlaywrightTimeoutError("vertical remains disabled")
        state = self.page(vertical_error=error)
        with TemporaryDirectory() as directory:
            source = Path(directory) / "cover.png"
            Image.new("RGB", (300, 400)).save(source)
            upload = AsyncMock()
            with patch.object(uploader, "upload_thumbnail_file", upload, create=True):
                with self.assertRaisesRegex(RuntimeError, "未提交发布") as raised:
                    await self.publisher.set_thumbnail(state.page, source)

        self.assertIs(error, raised.exception.__cause__)
        self.assertEqual(1, upload.await_count)
        state.complete.click.assert_not_awaited()
        state.complete.wait_for.assert_not_awaited()
        self.preview_wait.assert_not_awaited()

    async def test_confirmation_failure_keeps_the_original_cause_when_screenshot_also_fails(self):
        error = PlaywrightTimeoutError("save rejected")
        state = self.page(vertical_enabled=True, complete_error=error,
                          screenshot_error=OSError("screenshot unavailable"))

        with patch.object(uploader, "upload_thumbnail_file", AsyncMock(), create=True):
            with self.assertRaisesRegex(RuntimeError, "未提交发布") as raised:
                await self.publisher.set_thumbnail(state.page, Path("cover.png"))

        self.assertIs(error, raised.exception.__cause__)
        state.complete.wait_for.assert_not_awaited()
        self.preview_wait.assert_not_awaited()
        state.page.screenshot.assert_awaited_once()

    async def test_file_selection_error_blocks_confirmation(self):
        error = RuntimeError("chooser rejected the image")
        state = self.page(vertical_enabled=True)

        with patch.object(uploader, "upload_thumbnail_file", AsyncMock(side_effect=error),
                          create=True):
            with self.assertRaisesRegex(RuntimeError, "未提交发布") as raised:
                await self.publisher.set_thumbnail(state.page, Path("cover.png"))

        self.assertIs(error, raised.exception.__cause__)
        state.complete.click.assert_not_awaited()
        self.preview_wait.assert_not_awaited()

    async def test_confirmation_is_not_success_until_the_editor_closes(self):
        error = PlaywrightTimeoutError("editor did not close after save")
        state = self.page(vertical_enabled=True)
        state.complete.wait_for.side_effect = error

        with patch.object(uploader, "upload_thumbnail_file", AsyncMock(), create=True):
            with self.assertRaisesRegex(RuntimeError, "未提交发布") as raised:
                await self.publisher.set_thumbnail(state.page, Path("cover.png"))

        self.assertIs(error, raised.exception.__cause__)
        state.complete.click.assert_awaited_once()
        self.preview_wait.assert_not_awaited()
        state.page.screenshot.assert_awaited_once()

    async def test_saved_editor_cannot_continue_until_the_cover_previews_are_ready(self):
        error = PlaywrightTimeoutError("cover previews remained placeholders")
        state = self.page(vertical_enabled=True)
        self.preview_wait.side_effect = error

        with patch.object(uploader, "upload_thumbnail_file", AsyncMock(), create=True):
            with self.assertRaisesRegex(RuntimeError, "未提交发布") as raised:
                await self.publisher.set_thumbnail(state.page, Path("cover.png"))

        self.assertIs(error, raised.exception.__cause__)
        self.assertEqual(["vertical", "complete", "editor-closed"], state.events)
        self.preview_wait.assert_awaited_once_with(state.page)
        state.page.screenshot.assert_awaited_once()

    async def test_missing_cover_does_not_open_or_save_the_editor(self):
        page = Mock()

        await self.publisher.set_thumbnail(page, None)

        self.assertEqual([], page.mock_calls)
        self.preview_wait.assert_not_awaited()
