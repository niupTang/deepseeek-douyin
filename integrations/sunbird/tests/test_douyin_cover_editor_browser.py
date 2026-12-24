"""Exercise cover selection against a local editor with competing image inputs."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import IsolatedAsyncioTestCase

from PIL import Image
from playwright.async_api import async_playwright

from uploader.douyin_uploader.main import DouYinVideo


EDITOR = """
<button id="choose" onclick="document.querySelector('#editor').hidden=false">选择封面</button>
<section id="editor" hidden>
  <button id="vertical" disabled onclick="window.mode='vertical'">设置竖封面</button>
  <div style="position:relative;width:180px;height:60px">
    <div><div>上传封面</div></div>
    <div class="semi-upload" style="position:absolute;inset:0">
      <input id="cover" class="semi-upload-hidden-input" type="file" hidden accept="image/*">
      <input class="semi-upload-hidden-input-replace" type="file" hidden>
      <div class="semi-upload-drag-area" style="width:100%;height:100%;background:#333;color:white"
           onclick="document.querySelector('#cover').click()">+</div>
    </div>
  </div>
  <label>生成参考图<input id="reference" class="semi-upload-hidden-input" type="file" hidden></label>
  <button id="complete" disabled onclick="document.querySelector('#editor').hidden=true;
  setTimeout(()=>{document.querySelector('#choose').remove();window.previewReady=true},120)">完成</button>
</section>
<script>
window.uploads=[];window.mode='horizontal';window.referenceChanged=false;
document.querySelector('#cover').addEventListener('change',async event=>{
  const file=event.target.files[0];const bitmap=await createImageBitmap(file);
  window.uploads.push({mode:window.mode,width:bitmap.width,height:bitmap.height});
  if(window.mode==='horizontal')document.querySelector('#vertical').disabled=false;
  else document.querySelector('#complete').disabled=false;
});
document.querySelector('#reference').addEventListener('change',()=>window.referenceChanged=true);
</script>
"""


class DouyinCoverEditorBrowserTest(IsolatedAsyncioTestCase):
    async def test_uploads_both_covers_without_touching_the_reference_image_input(self):
        with TemporaryDirectory() as directory:
            portrait = Path(directory) / 'portrait.png'
            Image.new('RGB', (108, 144), '#143258').save(portrait)
            async with async_playwright() as playwright:
                browser = await playwright.chromium.launch(headless=True)
                try:
                    page = await browser.new_page()
                    await page.route('**/*', lambda route: route.abort())
                    await page.set_content(EDITOR)
                    publisher = DouYinVideo('test', 'unused.mp4', [], 0, 'unused.json')
                    await publisher.set_thumbnail(page, portrait)
                    self.assertEqual([
                        {'mode': 'horizontal', 'width': 1440, 'height': 1080},
                        {'mode': 'vertical', 'width': 108, 'height': 144},
                    ], await page.evaluate('window.uploads'))
                    self.assertFalse(await page.evaluate('window.referenceChanged'))
                    self.assertTrue(await page.locator('#editor').is_hidden())
                    self.assertTrue(await page.evaluate('window.previewReady'))
                finally:
                    await browser.close()
