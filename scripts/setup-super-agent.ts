/** Prepare the vendored Sunbird runtime used by the Super-agent profile. */
import { existsSync, rmSync } from 'node:fs'
import { resolve } from 'node:path'
import { spawnSync } from 'node:child_process'

const repositoryRoot = resolve(import.meta.dirname, '..')
const sunbirdRoot = resolve(repositoryRoot, 'integrations/sunbird')
const frontendRoot = resolve(sunbirdRoot, 'sau_frontend')
const openfilmCliRoot = resolve(sunbirdRoot, '.openfilm-cli')
const openfilmBin = resolve(
  openfilmCliRoot,
  process.platform === 'win32' ? 'node_modules/.bin/openfilm.cmd' : 'node_modules/.bin/openfilm',
)
const venvPython = resolve(sunbirdRoot, process.platform === 'win32' ? '.venv/Scripts/python.exe' : '.venv/bin/python')

function pythonVersion(argv: readonly string[]): readonly [number, number] | undefined {
  const [command, ...args] = argv
  if (command === undefined) return undefined
  const result = spawnSync(command, [...args, '--version'], { encoding: 'utf8' })
  const match = `${result.stdout}${result.stderr}`.match(/Python (\d+)\.(\d+)/u)
  return match === null ? undefined : [Number(match[1]), Number(match[2])]
}

function supported(version: readonly [number, number] | undefined): boolean {
  return version !== undefined && (version[0] > 3 || version[0] === 3 && version[1] >= 11)
}

function selectPython(): readonly string[] {
  const candidates = process.platform === 'win32'
    ? [['py', '-3.13'], ['py', '-3.12'], ['py', '-3.11'], ['python']]
    : [['python3.13'], ['python3.12'], ['python3.11'], ['python3']]
  const selected = candidates.find(candidate => supported(pythonVersion(candidate)))
  if (selected === undefined) throw new Error('DeepSeek Super-agent requires Python 3.11 or newer')
  return selected
}

function run(argv: readonly string[], cwd = repositoryRoot, env?: NodeJS.ProcessEnv): void {
  const [command, ...args] = argv
  if (command === undefined) throw new Error('Cannot run an empty command')
  const result = spawnSync(command, args, { cwd, env: { ...process.env, ...env }, stdio: 'inherit' })
  if (result.error) throw result.error
  if (result.status !== 0) throw new Error(`${command} failed with exit code ${result.status}`)
}

if (existsSync(venvPython) && !supported(pythonVersion([venvPython]))) rmSync(resolve(sunbirdRoot, '.venv'), { recursive: true, force: true })
if (!existsSync(venvPython)) run([...selectPython(), '-m', 'venv', resolve(sunbirdRoot, '.venv')])
run([venvPython, '-m', 'pip', 'install', '--upgrade', 'pip'])
run([venvPython, '-m', 'pip', 'install', '-r', 'requirements.txt'], sunbirdRoot)
run(['npm', 'ci'], frontendRoot)
run([venvPython, '-m', 'playwright', 'install', 'chromium'], sunbirdRoot, {
  PLAYWRIGHT_BROWSERS_PATH: resolve(sunbirdRoot, 'ms-playwright'),
})
if (!existsSync(openfilmBin)) {
  run(['npm', 'install', '--no-audit', '--no-fund', '--prefix', openfilmCliRoot, 'openfilm'], sunbirdRoot)
}
process.stdout.write('DeepSeek Super-agent runtime (including OpenFilm CLI) is ready.\n')
