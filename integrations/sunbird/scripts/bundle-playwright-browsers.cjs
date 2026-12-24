const fs = require('node:fs')
const path = require('node:path')
const { spawnSync } = require('node:child_process')

function resolvePython(root) {
  const relative = process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python'
  const projectPython = path.join(root, relative)
  return fs.existsSync(projectPython) ? projectPython : process.platform === 'win32' ? 'python' : 'python3'
}

function assertBrowserBundle(directory) {
  const entries = fs.existsSync(directory) ? fs.readdirSync(directory) : []
  if (!entries.some((entry) => /^chromium-\d+$/.test(entry))) {
    throw new Error('Playwright Chromium is missing from the browser bundle')
  }
  if (!entries.some((entry) => /^chromium_headless_shell-\d+$/.test(entry))) {
    throw new Error('Playwright Chromium headless shell is missing from the browser bundle')
  }
  if (!entries.some((entry) => /^ffmpeg-\d+$/.test(entry))) {
    throw new Error('Playwright FFmpeg is missing from the browser bundle')
  }
}

function bundleBrowsers(root = path.resolve(__dirname, '..')) {
  const source = process.env.PLAYWRIGHT_BROWSERS_PATH || path.join(root, 'ms-playwright')
  const target = path.join(root, 'build-resources', 'ms-playwright')
  fs.mkdirSync(source, { recursive: true })

  const result = spawnSync(resolvePython(root), ['-m', 'playwright', 'install', 'chromium'], {
    cwd: root,
    env: { ...process.env, PLAYWRIGHT_BROWSERS_PATH: source },
    stdio: 'inherit',
  })
  if (result.error) throw result.error
  if (result.status !== 0) throw new Error(`Playwright browser installation failed with exit code ${result.status}`)

  assertBrowserBundle(source)
  fs.rmSync(target, { recursive: true, force: true })
  fs.mkdirSync(path.dirname(target), { recursive: true })
  fs.cpSync(source, target, { recursive: true })
  assertBrowserBundle(target)
  process.stdout.write(`Playwright browsers bundled in ${target}\n`)
}

module.exports = { assertBrowserBundle, bundleBrowsers, resolvePython }

if (require.main === module) bundleBrowsers()
