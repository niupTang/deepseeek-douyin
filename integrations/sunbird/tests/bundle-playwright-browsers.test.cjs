const assert = require('node:assert/strict')
const fs = require('node:fs')
const os = require('node:os')
const path = require('node:path')
const test = require('node:test')

const { assertBrowserBundle, resolvePython } = require('../scripts/bundle-playwright-browsers.cjs')

test('accepts a complete Chromium bundle', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'sunbird-playwright-'))
  for (const directory of ['chromium-1169', 'chromium_headless_shell-1169', 'ffmpeg-1011']) {
    fs.mkdirSync(path.join(root, directory))
  }

  assert.doesNotThrow(() => assertBrowserBundle(root))
})

test('rejects a bundle without the headless shell', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'sunbird-playwright-'))
  fs.mkdirSync(path.join(root, 'chromium-1169'))
  fs.mkdirSync(path.join(root, 'ffmpeg-1011'))

  assert.throws(() => assertBrowserBundle(root), /headless shell/i)
})

test('uses the project virtual environment when available', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'sunbird-python-'))
  const executable = path.join(root, process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python')
  fs.mkdirSync(path.dirname(executable), { recursive: true })
  fs.writeFileSync(executable, '')

  assert.equal(resolvePython(root), executable)
})
