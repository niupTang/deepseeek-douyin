import { createServer } from 'node:http'
import { afterEach, describe, expect, it } from 'vitest'
import { SunbirdClient } from '../src/client.ts'

const servers: Array<ReturnType<typeof createServer>> = []

afterEach(async () => {
  await Promise.all(servers.splice(0).map(server => new Promise<void>((resolve) => {
    server.close(() => { resolve() })
  })))
})

describe('SunbirdClient', () => {
  it('invokes the configured Sunbird tool endpoint with legacy { success, result } envelope', async () => {
    const server = createServer((request, response) => {
      expect(request.url).toBe('/mcp/invoke')
      let body = ''
      request.setEncoding('utf8')
      request.on('data', (chunk: string) => { body += chunk })
      request.on('end', () => {
        expect(JSON.parse(body)).toEqual({ name: 'list_benchmark_videos', arguments: { page: 2 } })
        response.setHeader('content-type', 'application/json')
        response.end(JSON.stringify({ success: true, result: { items: [1] } }))
      })
    })
    servers.push(server)
    await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve))
    const address = server.address()
    if (address === null || typeof address === 'string') throw new Error('test server did not bind')

    const client = new SunbirdClient({ baseUrl: `http://127.0.0.1:${address.port}`, timeoutMs: 1_000 })
    await expect(client.invoke('list_benchmark_videos', { page: 2 }, AbortSignal.timeout(1_000)))
      .resolves.toEqual({ items: [1] })
  })

  it('sends x-sunbird-host-token and accepts Sunbird { code: 200, data } envelope', async () => {
    const server = createServer((request, response) => {
      expect(request.headers['x-sunbird-host-token']).toBe('dsh-host-token')
      response.setHeader('content-type', 'application/json')
      response.end(JSON.stringify({ code: 200, msg: 'success', data: { accounts: [{ id: 1 }] } }))
    })
    servers.push(server)
    await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve))
    const address = server.address()
    if (address === null || typeof address === 'string') throw new Error('test server did not bind')

    const client = new SunbirdClient({
      baseUrl: `http://127.0.0.1:${address.port}`,
      timeoutMs: 1_000,
      hostToken: 'dsh-host-token',
    })
    await expect(client.invoke('list_diagnosis_accounts', {}, AbortSignal.timeout(1_000)))
      .resolves.toEqual({ accounts: [{ id: 1 }] })
  })

  it('surfaces structured JSON license errors cleanly on HTTP 403', async () => {
    const server = createServer((_request, response) => {
      response.statusCode = 403
      response.setHeader('content-type', 'application/json')
      response.end(JSON.stringify({ code: 403, msg: '授权未激活，请先在太阳鸟工作台完成云端激活' }))
    })
    servers.push(server)
    await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve))
    const address = server.address()
    if (address === null || typeof address === 'string') throw new Error('test server did not bind')

    const client = new SunbirdClient({
      baseUrl: `http://127.0.0.1:${address.port}`,
      timeoutMs: 1_000,
      hostToken: 'dsh-host-token',
    })
    await expect(client.invoke('list_diagnosis_accounts', {}, AbortSignal.timeout(1_000)))
      .rejects.toThrow('Sunbird request failed (HTTP 403): 授权未激活，请先在太阳鸟工作台完成云端激活')
  })

  it('reports upstream failures without leaking raw non-JSON response bodies', async () => {
    const server = createServer((_request, response) => {
      response.statusCode = 500
      response.end('secret response body')
    })
    servers.push(server)
    await new Promise<void>(resolve => server.listen(0, '127.0.0.1', resolve))
    const address = server.address()
    if (address === null || typeof address === 'string') throw new Error('test server did not bind')

    const client = new SunbirdClient({ baseUrl: `http://127.0.0.1:${address.port}`, timeoutMs: 1_000 })
    await expect(client.invoke('collect_douyin_account', {}, AbortSignal.timeout(1_000)))
      .rejects.toThrow('Sunbird request failed with HTTP 500')
  })
})
