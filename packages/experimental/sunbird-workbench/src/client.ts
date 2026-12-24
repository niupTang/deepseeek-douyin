import type { JsonValue } from '@deepseek-ai/dsh-util-values'

/** Fixed HTTP transport settings for one externally owned or managed Sunbird process. */
export interface SunbirdClientOptions {
  readonly baseUrl: string
  readonly timeoutMs: number
  readonly authToken?: string
  readonly hostToken?: string
}

interface InvokeEnvelope {
  readonly success?: boolean
  readonly result?: JsonValue
  readonly error?: string
  readonly code?: number
  readonly data?: JsonValue
  readonly msg?: string
  readonly message?: string
}

/** HTTP adapter for Sunbird's `/mcp/invoke` endpoint with dual-envelope and host-token support. */
export class SunbirdClient {
  readonly #baseUrl: string
  readonly #timeoutMs: number
  readonly #authToken: string | undefined
  readonly #hostToken: string | undefined

  /** @param options - validated endpoint, auth credentials, and request deadline. */
  constructor(options: SunbirdClientOptions) {
    const url = new URL(options.baseUrl)
    if (url.protocol !== 'http:' && url.protocol !== 'https:') throw new Error('Sunbird baseUrl must use HTTP or HTTPS')
    this.#baseUrl = url.toString().replace(/\/$/u, '')
    this.#timeoutMs = options.timeoutMs
    this.#authToken = options.authToken
    this.#hostToken = options.hostToken
  }

  /**
   * Invoke one tool exposed by Sunbird.
   * @param name - upstream tool name.
   * @param args - detached JSON arguments.
   * @param signal - caller cancellation.
   * @returns upstream canonical JSON result.
   */
  async invoke(name: string, args: Readonly<Record<string, JsonValue>>, signal: AbortSignal): Promise<JsonValue> {
    const deadline = AbortSignal.timeout(this.#timeoutMs)
    const headers: Record<string, string> = { 'content-type': 'application/json' }
    if (this.#authToken !== undefined) headers.authorization = `Bearer ${this.#authToken}`
    if (this.#hostToken !== undefined) headers['x-sunbird-host-token'] = this.#hostToken

    const response = await fetch(`${this.#baseUrl}/mcp/invoke`, {
      method: 'POST',
      headers,
      body: JSON.stringify({ name, arguments: args }),
      signal: AbortSignal.any([signal, deadline]),
    })
    if (!response.ok) {
      const contentType = response.headers.get('content-type') ?? ''
      if (contentType.includes('application/json')) {
        try {
          const errBody = await response.json() as InvokeEnvelope
          const detail = errBody.error ?? errBody.message ?? errBody.msg
          if (typeof detail === 'string' && detail.trim()) {
            throw new Error(`Sunbird request failed (HTTP ${response.status}): ${detail.trim()}`)
          }
        } catch (parsed) {
          if (parsed instanceof Error && parsed.message.startsWith('Sunbird request failed')) throw parsed
        }
      }
      throw new Error(`Sunbird request failed with HTTP ${response.status}`)
    }
    const envelope = await response.json() as InvokeEnvelope
    if (envelope.success === true && envelope.result !== undefined) {
      return envelope.result
    }
    if (envelope.code === 200 && envelope.data !== undefined) {
      return envelope.data
    }
    const detail = envelope.error ?? envelope.message ?? envelope.msg
    throw new Error(detail === undefined ? 'Sunbird returned an invalid response' : `Sunbird request failed: ${detail}`)
  }
}
