from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase
from unittest.mock import AsyncMock, Mock, patch

from PIL import Image
from playwright.async_api import TimeoutError as PlaywrightTimeoutError

from uploader.douyin_uploader.main import DouYinVideo, make_horizontal_thumbnail


class DouyinPublishDefaultsTest(IsolatedAsyncioTestCase):
    def setUp(self):
        self.publisher = DouYinVideo("测试", "video.mp4", [], 0, "account.json")

    async def test_turns_off_each_cross_posting_control(self):
        first = Mock(set_checked=AsyncMock())
        second = Mock(set_checked=AsyncMock())
        locator = Mock(all=AsyncMock(return_value=[first, second]))
        radio = Mock(count=AsyncMock(return_value=0))
        page = Mock(locator=Mock(return_value=locator), get_by_text=Mock(return_value=radio))

        await self.publisher.disable_cross_posting(page)

        first.set_checked.assert_awaited_once_with(False)
        second.set_checked.assert_awaited_once_with(False)
        page.locator.assert_called_once_with(
            '[class^="info"] > [class^="first-part"] div div.semi-switch input.semi-switch-native-control'
        )

    async def test_page_without_cross_posting_controls_can_continue(self):
        locator = Mock(all=AsyncMock(return_value=[]))
        radio = Mock(count=AsyncMock(return_value=0))
        page = Mock(locator=Mock(return_value=locator), get_by_text=Mock(return_value=radio))

        await self.publisher.disable_cross_posting(page)

        locator.all.assert_awaited_once()

    async def test_keeps_the_explicit_douyin_only_option_when_already_selected(self):
        label = Mock(get_attribute=AsyncMock(return_value="true"), click=AsyncMock())
        option = Mock(locator=Mock(return_value=label))
        radio = Mock(count=AsyncMock(return_value=1), first=option)
        page = Mock(get_by_text=Mock(return_value=radio))

        await self.publisher.disable_cross_posting(page)

        page.get_by_text.assert_called_once_with("不同时发布", exact=True)
        label.get_attribute.assert_awaited_once_with("data-checked")
        label.click.assert_not_called()
        page.locator.assert_not_called()

    async def test_selects_the_label_when_cross_posting_is_on(self):
        label = Mock(get_attribute=AsyncMock(side_effect=["false", "true"]), click=AsyncMock())
        option = Mock(locator=Mock(return_value=label))
        radio = Mock(count=AsyncMock(return_value=1), first=option)
        page = Mock(get_by_text=Mock(return_value=radio))

        await self.publisher.disable_cross_posting(page)

        label.click.assert_awaited_once()
        page.locator.assert_not_called()

    def test_landscape_cover_preserves_top_and_bottom_of_the_portrait(self):
        with TemporaryDirectory() as directory:
            source = Path(directory) / "portrait.png"
            target = Path(directory) / "landscape.png"
            image = Image.new("RGB", (300, 400), (200, 100, 60))
            image.paste((50, 100, 200), (0, 350, 300, 400))
            image.save(source)

            make_horizontal_thumbnail(source, target)

            with Image.open(target) as landscape:
                self.assertEqual((1440, 1080), landscape.size)
                self.assertEqual((200, 100, 60), landscape.getpixel((720, 0)))
                self.assertEqual((50, 100, 200), landscape.getpixel((720, 1079)))

    async def test_uploads_a_landscape_cover_when_vertical_cover_is_locked(self):
        received = []

        async def read_upload(path):
            with Image.open(path) as image:
                received.append(image.size)

        open_editor = Mock(last=Mock(click=AsyncMock()))
        vertical = Mock(is_enabled=AsyncMock(return_value=False), click=AsyncMock())
        complete = Mock(click=AsyncMock(), wait_for=AsyncMock())
        page = Mock(
            get_by_text=Mock(return_value=open_editor),
            get_by_role=Mock(side_effect=[vertical, complete]),
        )

        async def upload_cover(page, path):
            await read_upload(path)

        with TemporaryDirectory() as directory:
            source = Path(directory) / "portrait.png"
            Image.new("RGB", (300, 400), "white").save(source)
            with patch("uploader.douyin_uploader.main.upload_thumbnail_file", side_effect=upload_cover), \
                    patch("uploader.douyin_uploader.main.wait_for_thumbnail_previews", AsyncMock()):
                await self.publisher.set_thumbnail(page, source)

        self.assertEqual([(1440, 1080), (300, 400)], received)
        vertical.click.assert_awaited_once()
        complete.click.assert_awaited_once()
        complete.wait_for.assert_awaited_once_with(state="hidden", timeout=15000)

    async def test_submit_checks_result_without_clicking_again_on_timeout(self):
        button = Mock(click=AsyncMock())
        page = Mock(
            get_by_role=Mock(return_value=button),
            wait_for_url=AsyncMock(side_effect=PlaywrightTimeoutError("等待作品列表超时")),
        )

        with self.assertRaisesRegex(RuntimeError, "请先核对作品列表"):
            await self.publisher.submit(page)

        button.click.assert_awaited_once()
