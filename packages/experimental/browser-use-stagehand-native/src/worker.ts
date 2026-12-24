/** Isolated browser runtime configures native inference in Stagehand's extension. */

import { parentPort, workerData } from 'node:worker_threads'
import { StagehandClientCreateConfigSchema } from '@browserbasehq/stagehand'
import { z } from 'zod'
import { browserInputs, openNativeBrowser, stagehandModelSchema } from './native.ts'
import { answer, request } from './worker-rpc.ts'

const port = parentPort
if (port === null) throw new Error('Stagehand attachment requires a Worker parent')
const { extensionId, cdpEndpoint, executablePath, model: configuredModel, ...config } = z.object({
  model: stagehandModelSchema.optional(),
  mode: z.enum(['launch', 'attach']),
  cdpEndpoint: z.string().optional(),
  executablePath: z.string().optional(),
  extensionId: z.string().optional(),
  headless: z.boolean(),
  operationTimeoutMs: z.number().int().positive(),
  shutdownGraceMs: z.number().int().positive(),
}).parse(workerData)
const callbackModel = StagehandClientCreateConfigSchema.parse({
  model: { generate: (args: unknown) => request(port, 'llm/generate', args) },
}).model
if (callbackModel === undefined) throw new Error('Stagehand callback model validation returned no model')
if (!('generate' in callbackModel)) throw new Error('Stagehand callback model validation returned native model settings')
const model = configuredModel ?? callbackModel
const methodSchema = z.enum(Object.keys(browserInputs) as [keyof typeof browserInputs, ...Array<keyof typeof browserInputs>])
const opening = openNativeBrowser(
  {
    ...config, model, ...extensionId === undefined ? {} : { extensionId },
    ...cdpEndpoint === undefined ? {} : { cdpEndpoint },
    ...executablePath === undefined ? {} : { executablePath },
  },
)
// Initialization failure stays observable through the host's ready request.
void opening.catch((error: unknown) => { void error })
port.on('message', (raw: unknown) => {
  void answer(raw, async (method, args) => {
    const native = await opening
    if (method === 'ready') return
    if (method === 'close') return native.close()
    return native.execute(methodSchema.parse(method), args)
  }).catch((error: unknown) => {
    console.error('Stagehand Worker protocol failed:', error)
    process.exit(1)
  })
})
