/** Sunbird content-operations tools backed by an external or managed Sunbird OS process. @module */
import { existsSync } from 'node:fs'
import { homedir } from 'node:os'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'
import type { Context } from '@deepseek-ai/cordis'
import type {} from '@deepseek-ai/dsh-skill'
import type {} from '@deepseek-ai/dsh-subprocess'
import type {} from '@deepseek-ai/dsh-tools'
import z from '@deepseek-ai/schemastery'
import { SunbirdClient } from './client.ts'
import { startInference } from './inference.ts'
import { stopSunbirdProcesses, sunbirdProcessSpecs } from './runtime.ts'
import { createSunbirdSkillProvider } from './skill.ts'
import { createSunbirdTools } from './tools.ts'

export { SunbirdClient } from './client.ts'
export type { SunbirdClientOptions } from './client.ts'
export { createSunbirdSkillProvider, SUNBIRD_KOUBO_SKILL_NAME } from './skill.ts'
export { createSunbirdTools } from './tools.ts'
export type { CreateSunbirdToolsOptions } from './tools.ts'

/** Cordis plugin name used by loader diagnostics. */
export const name = 'sunbird-workbench'
/** Model tool registry consumed by the adapter. */
export const inject = ['tools', 'subprocess', 'agentDefaultModel', 'llm']

/** Connection, managed-runtime, and mutation policy for the Sunbird service. */
export interface Config {
  readonly baseUrl?: string
  readonly timeoutMs?: number
  readonly enablePublishing?: boolean
  readonly authToken?: string
  readonly hostToken?: string
  readonly manageRuntime?: boolean
  readonly integrationRoot?: string
  readonly dataRoot?: string
}

/** Validated Sunbird adapter configuration. */
export const Config: z<Config> = z.object({
  baseUrl: z.string(),
  timeoutMs: z.number().step(1).min(1),
  enablePublishing: z.boolean(),
  authToken: z.string(),
  hostToken: z.string(),
  manageRuntime: z.boolean(),
  integrationRoot: z.string(),
  dataRoot: z.string(),
})

/** Register the Sunbird talking-head agent tools and bundled SOP skill against the configured service. */
export async function apply(ctx: Context, config: Config): Promise<void> {
  let hostToken = config.hostToken
  if (config.manageRuntime === true) {
    const packageDirectory = dirname(fileURLToPath(import.meta.url))
    const root = resolve(config.integrationRoot ?? join(packageDirectory, '../../../../integrations/sunbird'))
    const dataRoot = resolve(config.dataRoot ?? join(homedir(), '.sunbird-super-agent'))
    const python = process.platform === 'win32' ? join(root, '.venv/Scripts/python.exe') : join(root, '.venv/bin/python')
    for (const required of [join(root, 'sau_backend.py'), join(root, 'sau_frontend/package.json'), python]) {
      if (!existsSync(required)) throw new Error(`Sunbird managed runtime is not prepared: ${required}`)
    }
    const npm = await ctx.subprocess.resolveExecutable(process.platform === 'win32' ? 'npm.cmd' : 'npm')
    const inference = await startInference(ctx)
    hostToken = hostToken ?? inference.token
    ctx.effect(() => () => { inference.close() })
    ctx.effect(() => {
      const handles = sunbirdProcessSpecs({ root, dataRoot, python, npm }).map(({ name: processName, ...spec }) =>
        ctx.subprocess.spawn(processName === 'backend' ? { ...spec, env: { ...spec.env,
          SUNBIRD_DSH_URL: inference.url, SUNBIRD_DSH_TOKEN: inference.token,
        } } : spec))
      for (const [index, handle] of handles.entries()) {
        void handle.done.then((outcome) => {
          if (outcome.exitCode !== 0 || outcome.signal !== null) ctx.logger.error(`Sunbird ${index === 0 ? 'backend' : 'frontend'} stopped`, outcome)
        }, (error: unknown) => { ctx.logger.error('Sunbird process failed', error) })
      }
      return async () => { await stopSunbirdProcesses(handles) }
    })
  }

  const client = new SunbirdClient({
    baseUrl: config.baseUrl ?? 'http://127.0.0.1:5409',
    timeoutMs: config.timeoutMs ?? 120_000,
    ...(config.authToken === undefined ? {} : { authToken: config.authToken }),
    ...(hostToken === undefined ? {} : { hostToken }),
  })

  for (const tool of createSunbirdTools(client, { enablePublishing: config.enablePublishing === true })) {
    ctx.tools.register(tool)
  }

  ctx.inject(['skills'], (skillCtx) => {
    const provider = createSunbirdSkillProvider()
    skillCtx.skills.registerProvider(() => provider)
  })
}
