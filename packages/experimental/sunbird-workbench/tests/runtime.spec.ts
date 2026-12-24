import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { sunbirdProcessSpecs } from '../src/runtime.ts'

describe('sunbirdProcessSpecs', () => {
  it('starts the vendored backend and frontend without shell interpretation', () => {
    const root = resolve('/workspace/integrations/sunbird')
    const specs = sunbirdProcessSpecs({ root, python: '/workspace/.venv/bin/python', npm: '/usr/bin/npm' })

    expect(specs).toEqual([
      expect.objectContaining({
        name: 'backend',
        argv: ['/workspace/.venv/bin/python', '-u', 'sau_backend.py'],
        cwd: root,
      }),
      expect.objectContaining({
        name: 'frontend',
        argv: ['/usr/bin/npm', 'run', 'dev', '--', '--host', '127.0.0.1', '--port', '5173'],
        cwd: resolve(root, 'sau_frontend'),
      }),
    ])
  })

  it('rejects a relative integration root', () => {
    expect(() => sunbirdProcessSpecs({ root: 'integrations/sunbird', python: 'python', npm: 'npm' }))
      .toThrow('absolute')
  })
})
