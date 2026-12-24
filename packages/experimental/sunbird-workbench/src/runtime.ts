import { isAbsolute, resolve } from 'node:path'
import type { SubprocessHandle, SubprocessSpawnSpec } from '@deepseek-ai/dsh-subprocess'

/** Executables and repository root required by the managed Sunbird runtime. */
export interface SunbirdRuntimeInput {
  readonly root: string
  readonly python: string
  readonly npm: string
  readonly dataRoot?: string
}

/** Named process request owned by the Sunbird plugin lifecycle. */
export interface SunbirdProcessSpec extends SubprocessSpawnSpec {
  readonly name: 'backend' | 'frontend'
}

/**
 * Build explicit process requests for the vendored Sunbird services.
 * @param input - absolute source, executable, and optional data locations.
 * @returns backend and frontend requests in startup order.
 */
export function sunbirdProcessSpecs(input: SunbirdRuntimeInput): readonly SunbirdProcessSpec[] {
  if (!isAbsolute(input.root)) throw new Error('Sunbird integration root must be absolute')
  if (input.dataRoot !== undefined && !isAbsolute(input.dataRoot)) throw new Error('Sunbird data root must be absolute')
  const stdio = { stdin: 'ignore' as const, stdout: 'inherit' as const, stderr: 'inherit' as const }
  const environment = input.dataRoot === undefined
    ? {}
    : { env: { SAU_BASE_DIR: input.dataRoot, SAU_APP_DIR: input.root } }
  const common = { stdio, graceMs: 5_000, ...environment }
  return [
    { name: 'backend', argv: [input.python, '-u', 'sau_backend.py'], cwd: input.root, ...common },
    { name: 'frontend', argv: [input.npm, 'run', 'dev', '--', '--host', '127.0.0.1', '--port', '5173'], cwd: resolve(input.root, 'sau_frontend'), ...common },
  ]
}

/** Stop every managed process and await process-range quiescence. */
export async function stopSunbirdProcesses(handles: readonly SubprocessHandle[]): Promise<void> {
  for (const handle of handles) handle.terminate()
  const results = await Promise.all(handles.map(async handle => await handle.waitForExit()))
  if (results.some(result => !result)) throw new Error('Sunbird process cleanup could not confirm quiescence')
}
