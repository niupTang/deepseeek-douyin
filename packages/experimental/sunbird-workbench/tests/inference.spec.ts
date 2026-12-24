import { expect, it } from 'vitest'
import { startInference } from '../src/inference.ts'

it('uses the live DSH selection per call, never returns reasoning or partial results', async () => {
  let model = 'a'
  const host = await startInference({
    agentDefaultModel: { currentSelection: () => ({ provider: 'test', model }) },
    llm: { async *stream(options: { model: string }) {
      yield { type: 'reasoning-delta', text: 'private' }
      yield { type: 'text-delta', text: options.model }
      yield { type: 'finish', reason: { kind: model === 'bad' ? 'error' : 'stop' } }
    } },
  } as never)
  try {
    const post = (token = host.token, prompt = 'hello') => fetch(host.url, { method: 'POST', headers: { authorization: `Bearer ${token}`, 'content-type': 'application/json' }, body: JSON.stringify({ prompt }) })
    expect((await post('wrong')).status).toBe(403)
    expect((await post(host.token, '')).status).toBe(400)
    expect(await (await post()).json()).toMatchObject({ text: 'a' })
    model = 'b'
    expect(await (await post()).json()).toMatchObject({ text: 'b' })
    model = 'bad'
    expect((await post()).status).toBe(502)
  } finally { host.close() }
})
