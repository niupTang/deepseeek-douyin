/** Adapt Stagehand callback inference to one live Harness Session model. */

import type { ClientLLM } from '@browserbasehq/stagehand'
import type { Context } from '@deepseek-ai/cordis'
import type { Agent, ModelSelection } from '@deepseek-ai/dsh-agent'
import {
  BlockAssembler,
  createAssistantMessage,
  createToolResultMessage,
  createUserMessage,
  ToolCallId,
} from '@deepseek-ai/dsh-llm'
import type { ContentBlock, GenerateOptions, LlmCallConfig, RequestMessage, TokenUsage, ToolSchema } from '@deepseek-ai/dsh-llm'
import { deepFreeze, snapshotJsonValue } from '@deepseek-ai/dsh-util-values'
import type { JsonValue } from '@deepseek-ai/dsh-util-values'
import { z } from 'zod'

declare module '@deepseek-ai/dsh-llm/types' {
  interface LlmRequestPurposeMap {
    'browser-use-stagehand': true
  }
}

/** Exact model-visible request recorded before one Stagehand callback dispatch. */
export interface StagehandSessionModelRequestEventData {
  /** Exact resolved route and request controls. */
  readonly config: LlmCallConfig
  /** Exact system prompt sent through the Harness model adapter. */
  readonly system?: string
  /** Exact converted messages sent through the Harness model adapter. */
  readonly messages: RequestMessage[]
  /** Exact converted tool definitions sent through the Harness model adapter. */
  readonly tools?: ToolSchema[]
}

declare module '@deepseek-ai/dsh-session/types' {
  interface SessionEventMap {
    /** Log-only pre-dispatch record of one Stagehand callback model request. */
    'browser-use/stagehand-model-request': StagehandSessionModelRequestEventData
  }
}

type StagehandRequest = Parameters<ClientLLM['generate']>[0]
type StagehandResponse = Awaited<ReturnType<ClientLLM['generate']>>

/** Validate the structured-clone payload received from the isolated Worker. */
function parseStagehandRequest(value: unknown): StagehandRequest {
  return z.custom<StagehandRequest>((candidate) => {
    if (candidate === null || typeof candidate !== 'object') return false
    if (!('messages' in candidate) || !Array.isArray(candidate.messages)) return false
    return snapshotJsonValue(candidate) !== undefined
  }, 'Invalid Stagehand model request').parse(value)
}

function imageMediaType(value: string) {
  return z.enum(['image/png', 'image/jpeg', 'image/webp', 'image/gif']).parse(value)
}

async function convertContent(
  ctx: Context,
  content: StagehandRequest['messages'][number]['content'],
): Promise<ContentBlock[]> {
  if (typeof content === 'string') return [{ type: 'text', text: content }]
  const blocks: ContentBlock[] = []
  const parts = Array.isArray(content) ? content : [content]
  for (const part of parts) {
    if (part.type === 'text') {
      blocks.push({ type: 'text', text: part.text })
      continue
    }
    if (part.type === 'image') {
      const attachment = await ctx.attachments.saveImage({
        data: Buffer.from(part.data, 'base64'),
        mediaType: imageMediaType(part.mimeType),
      })
      blocks.push({ type: 'image', attachment })
      continue
    }
    if (part.type === 'tool_use') {
      blocks.push({
        type: 'tool-call',
        id: ToolCallId(part.id),
        name: part.name,
        arguments: JSON.stringify(part.input),
      })
      continue
    }
    blocks.push({
      type: 'text',
      text: JSON.stringify({
        toolResult: part.toolUseId,
        content: part.content,
        ...part.structuredContent === undefined ? {} : { structuredContent: part.structuredContent },
        ...part.isError === undefined ? {} : { isError: part.isError },
      }),
    })
  }
  return blocks
}

async function convertMessages(
  ctx: Context,
  request: StagehandRequest,
  route: ModelSelection,
): Promise<RequestMessage[]> {
  const messages: RequestMessage[] = []
  for (const message of request.messages) {
    if (message.role === 'assistant') {
      messages.push(createAssistantMessage({ content: await convertContent(ctx, message.content), source: route }))
      continue
    }
    const parts = typeof message.content === 'string'
      ? [{ type: 'text' as const, text: message.content }]
      : Array.isArray(message.content) ? message.content : [message.content]
    let pending = [] as typeof parts
    const flush = async () => {
      if (pending.length === 0) return
      messages.push(createUserMessage({ content: await convertContent(ctx, pending), source: { kind: 'user' } }))
      pending = [] as typeof parts
    }
    for (const part of parts) {
      if (part.type !== 'tool_result') {
        pending.push(part)
        continue
      }
      await flush()
      const content = await convertContent(ctx, part.content)
      if (part.structuredContent !== undefined) {
        content.push({ type: 'text', text: JSON.stringify(part.structuredContent) })
      }
      messages.push(createToolResultMessage({
        callId: ToolCallId(part.toolUseId),
        content,
        isError: part.isError ?? false,
      }))
    }
    await flush()
  }
  return messages
}

function convertTools(request: StagehandRequest): ToolSchema[] | undefined {
  if (!('tools' in request)) return undefined
  if (request.toolChoice?.mode === 'none' || request.tools === undefined) return undefined
  return request.tools.map(tool => ({
    name: tool.name,
    description: tool.description ?? tool.title ?? tool.name,
    parameters: structuredClone(tool.inputSchema),
  }))
}

function finishReason(assembler: BlockAssembler): string | undefined {
  const finish = assembler.finish
  if (finish === undefined) throw new Error('Stagehand Session model stream ended without a terminal finish')
  if (finish.kind === 'error' || finish.kind === 'aborted') throw new Error(finish.failure.message)
  return finish.kind
}

function stagehandUsage(usage: TokenUsage | undefined): StagehandResponse['usage'] {
  if (usage === undefined) return undefined
  return {
    inputTokens: usage.inputTokens,
    outputTokens: usage.outputTokens,
    totalTokens: usage.totalTokens ?? usage.inputTokens + usage.outputTokens,
    ...usage.reasoningTokens === undefined ? {} : { reasoningTokens: usage.reasoningTokens },
    ...usage.cacheReadTokens === undefined ? {} : { cachedInputTokens: usage.cacheReadTokens },
  }
}

function textResponse(request: StagehandRequest, assembler: BlockAssembler): StagehandResponse {
  const blocks = assembler.blocks()
  const content: Array<
    | { type: 'text'; text: string }
    | { type: 'tool_use'; id: string; name: string; input: Record<string, JsonValue> }
  > = []
  for (const block of blocks) {
    if (block.type === 'text') {
      content.push({ type: 'text', text: block.text })
      continue
    }
    if (block.type === 'tool-call') {
      let input: Record<string, JsonValue>
      try {
        input = z.record(z.string(), z.json()).parse(JSON.parse(block.arguments))
      } catch (error) {
        throw new Error(`Stagehand Session model returned invalid arguments for tool "${block.name}"`, { cause: error })
      }
      content.push({ type: 'tool_use', id: block.id, name: block.name, input })
    }
  }
  const common = {
    role: 'assistant' as const,
    content,
    stopReason: finishReason(assembler),
    usage: stagehandUsage(assembler.usage),
  }
  if (request.responseFormat?.type === 'json_schema') {
    const text = blocks.filter((block): block is Extract<ContentBlock, { type: 'text' }> => block.type === 'text')
      .map(block => block.text).join('')
    let structuredContent: Record<string, JsonValue>
    try {
      structuredContent = z.record(z.string(), z.json()).parse(JSON.parse(text))
    } catch (error) {
      throw new Error('Stagehand Session model returned invalid structured JSON', { cause: error })
    }
    return { ...common, outputFormat: 'json_schema', structuredContent }
  }
  return { ...common, outputFormat: 'text' }
}

/** Create a Stagehand callback model bound to the exact live Agent. */
function createStagehandSessionModel(ctx: Context, agent: Agent, signal: AbortSignal): ClientLLM {
  return {
    async generate(request) {
      signal.throwIfAborted()
      const route = agent.model.current()
      if (route === undefined) throw new Error('Stagehand requires a model selected for this Session')
      const messages = await convertMessages(ctx, request, route)
      const tools = convertTools(request)
      const structuredInstruction = request.responseFormat?.type === 'json_schema'
        ? `Return only a JSON object matching this JSON Schema:\n${JSON.stringify(request.responseFormat.schema)}`
        : undefined
      const toolInstruction = 'toolChoice' in request && request.toolChoice?.mode === 'required'
        ? 'Call one of the provided tools.'
        : undefined
      const system = [request.systemPrompt, structuredInstruction, toolInstruction]
        .filter(value => value !== undefined).join('\n\n') || undefined
      const call = await ctx.llm.prepareCall({
        ...route,
        ...request.temperature === undefined ? {} : { temperature: request.temperature },
        ...request.stopSequences === undefined ? {} : { stop: request.stopSequences },
      }, signal)
      const options: GenerateOptions = deepFreeze({
        ...call.config,
        messages,
        ...tools === undefined ? {} : { tools },
        ...system === undefined ? {} : { system },
        sessionId: agent.id,
        purpose: 'browser-use-stagehand',
        signal,
      })
      agent.session.append('browser-use/stagehand-model-request', {
        config: call.config,
        ...system === undefined ? {} : { system },
        messages,
        ...tools === undefined ? {} : { tools },
      })
      const assembler = new BlockAssembler()
      for await (const chunk of call.stream(options)) {
        signal.throwIfAborted()
        assembler.push(chunk)
      }
      signal.throwIfAborted()
      return textResponse(request, assembler)
    },
  }
}

/**
 * Validate and execute one Worker-owned Stagehand request with the live Session model.
 * @param ctx - Host context providing model routing and attachment storage.
 * @param agent - exact live Agent whose route and Session own the request.
 * @param signal - active browser-tool cancellation signal.
 * @param request - untrusted Worker payload validated before conversion.
 * @returns the Stagehand callback response returned through the Worker.
 */
export function generateWithStagehandSessionModel(
  ctx: Context,
  agent: Agent,
  signal: AbortSignal,
  request: unknown,
): Promise<unknown> {
  return createStagehandSessionModel(ctx, agent, signal).generate(parseStagehandRequest(request))
}
