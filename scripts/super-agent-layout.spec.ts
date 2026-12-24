import { existsSync } from 'node:fs'
import { execFileSync } from 'node:child_process'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'

const repositoryRoot = resolve(import.meta.dirname, '..')
const sunbirdRoot = resolve(repositoryRoot, 'integrations/sunbird')

describe('Super-agent repository layout', () => {
  it('contains the Sunbird backend, frontend, and license in this repository', () => {
    for (const relative of ['LICENSE', 'sau_backend.py', 'requirements.txt', 'sau_frontend/package.json']) {
      expect(existsSync(resolve(sunbirdRoot, relative)), `${relative} is missing`).toBe(true)
    }
  })

  it('does not vendor machine-local state or generated dependencies', () => {
    expect(existsSync(resolve(sunbirdRoot, '.git'))).toBe(false)
    const generated = ['.venv', 'sau_frontend/node_modules', 'ms-playwright', 'sau_frontend/dist/index.html', '.sunbird-web-license.json', 'db/database.db']
    const ignored = execFileSync('git', ['check-ignore', '--no-index', ...generated.map(relative => `integrations/sunbird/${relative}`)], {
      cwd: repositoryRoot,
      encoding: 'utf8',
    }).trim().split('\n')
    expect(ignored).toHaveLength(generated.length)
  })
})
