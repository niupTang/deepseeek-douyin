import type { SkillCandidate } from '@deepseek-ai/dsh-skill'
import type { JsonValue } from '@deepseek-ai/dsh-util-values'
import { describe, expect, it, vi } from 'vitest'
import { createSunbirdSkillProvider, SUNBIRD_KOUBO_SKILL_NAME } from '../src/skill.ts'
import { createSunbirdTools } from '../src/tools.ts'

function execContext() {
  return { signal: AbortSignal.timeout(1_000) } as never
}

describe('createSunbirdTools', () => {
  it('registers 10 tools by default and 11 when enablePublishing is true', () => {
    const invoke = vi.fn(() => Promise.resolve({ ok: true }))
    const defaultTools = createSunbirdTools({ invoke })
    expect(defaultTools.map(tool => tool.name)).toEqual([
      'sunbird_benchmark',
      'sunbird_diagnose_account',
      'sunbird_search_context',
      'sunbird_idea_and_profile',
      'sunbird_project',
      'sunbird_add_evidence',
      'sunbird_save_draft',
      'sunbird_openfilm',
      'sunbird_motion_library',
      'sunbird_feedback_loop',
    ])

    const withPublishing = createSunbirdTools({ invoke }, { enablePublishing: true })
    expect(withPublishing.map(tool => tool.name)).toContain('sunbird_publish_video')
    expect(withPublishing).toHaveLength(11)
  })

  it('routes actions to the corresponding Sunbird MCP tools with cleaned arguments', async () => {
    const calls: Array<{ tool: string; args: Readonly<Record<string, JsonValue>> }> = []
    const invoke = vi.fn((tool: string, args: Readonly<Record<string, JsonValue>>) => {
      calls.push({ tool, args })
      return Promise.resolve({ tool, echoed: args })
    })
    const tools = new Map(createSunbirdTools({ invoke }, { enablePublishing: true }).map(tool => [tool.name, tool]))
    const callTool = async (name: string, args: Record<string, JsonValue>): Promise<void> => {
      const tool = tools.get(name)
      if (tool === undefined) throw new Error(`Missing tool ${name}`)
      const result = await tool.execute(args, execContext())
      expect(typeof result).toBe('string')
    }

    await callTool('sunbird_search_context', { query: '口播开头', limit_per_source: 3 })
    await callTool('sunbird_diagnose_account', { action: 'list_accounts', target_type: 'own' })
    await callTool('sunbird_diagnose_account', { action: 'get_facts', target_type: 'own', target_id: 1 })
    await callTool('sunbird_diagnose_account', { action: 'run_diagnosis', target_type: 'benchmark', target_id: 20 })
    await callTool('sunbird_project', { action: 'create', title: 'AI口播闭环', user_claim: '先证据再落稿' })
    await callTool('sunbird_save_draft', { kind: 'script', project_id: 'p1', full_text: '大家好' })
    await callTool('sunbird_save_draft', { kind: 'shoot_edit_plan', project_id: 'p1', plan: { scenes: [] } })
    await callTool('sunbird_motion_library', { action: 'export_page', asset_id: 'a1', project_id: 'p1' })
    await callTool('sunbird_openfilm', {
      action: 'rough_cut',
      source_video: '/tmp/raw.mp4',
      project_id: 'p1',
      remove_silence: true,
      motion_overlays: [{ asset_id: 'preset_vm_ruler_progress', at: 5 }],
    })
    await callTool('sunbird_openfilm', { action: 'inspect_edit', project_id: 'p1', loudness: -14 })
    await callTool('sunbird_openfilm', { action: 'transcribe_video', source_video: '/tmp/raw.mp4', output_srt: '/tmp/out.srt' })
    await callTool('sunbird_openfilm', { action: 'init_project', project_id: 'p1', open_studio: true })
    await callTool('sunbird_feedback_loop', {
      action: 'apply_rules',
      feedback_id: 'fb1',
      decisions: [{ proposal_id: 'pr1', decision: 'approved' }],
    })
    await callTool('sunbird_publish_video', {
      platform_type: 3,
      file_list: ['/tmp/out.mp4'],
      account_list: ['douyin_1'],
      title: '成片测试',
    })

    expect(calls).toEqual([
      { tool: 'search_creation_context', args: { query: '口播开头', limit_per_source: 3 } },
      { tool: 'list_diagnosis_accounts', args: { target_type: 'own' } },
      { tool: 'get_account_diagnosis_facts', args: { target_type: 'own', target_id: 1 } },
      { tool: 'run_account_diagnosis', args: { target_type: 'benchmark', target_id: 20 } },
      { tool: 'create_creation_project', args: { title: 'AI口播闭环', user_claim: '先证据再落稿' } },
      { tool: 'save_script_version', args: { project_id: 'p1', full_text: '大家好' } },
      { tool: 'save_shoot_edit_plan', args: { project_id: 'p1', plan: { scenes: [] } } },
      { tool: 'motion_export_openfilm_page', args: { asset_id: 'a1', project_id: 'p1' } },
      {
        tool: 'openfilm_rough_cut_project',
        args: {
          source_video: '/tmp/raw.mp4',
          project_id: 'p1',
          remove_silence: true,
          motion_overlays: [{ asset_id: 'preset_vm_ruler_progress', at: 5 }],
        },
      },
      { tool: 'openfilm_inspect_project', args: { project_id: 'p1', loudness: -14 } },
      { tool: 'openfilm_transcribe_video', args: { source_video: '/tmp/raw.mp4', output_srt: '/tmp/out.srt' } },
      { tool: 'openfilm_init_project', args: { project_id: 'p1', open_studio: true } },
      { tool: 'apply_rule_updates', args: { feedback_id: 'fb1', decisions: [{ proposal_id: 'pr1', decision: 'approved' }] } },
      { tool: 'publish_video', args: { platform_type: 3, file_list: ['/tmp/out.mp4'], account_list: ['douyin_1'], title: '成片测试' } },
    ])
  })

  it('rejects action calls missing required action-specific parameters', async () => {
    const invoke = vi.fn(() => Promise.resolve({ ok: true }))
    const tools = new Map(createSunbirdTools({ invoke }).map(tool => [tool.name, tool]))
    const diagnose = tools.get('sunbird_diagnose_account')
    if (diagnose === undefined) throw new Error('Missing sunbird_diagnose_account tool')
    await expect(diagnose.execute({ action: 'get_facts', target_type: 'own' }, execContext()))
      .rejects.toThrow('Missing required parameter "target_id" for action "get_facts".')
    expect(invoke).not.toHaveBeenCalled()
  })
})

describe('createSunbirdSkillProvider', () => {
  it('exposes the bundled sunbird-koubo-agent SOP skill', async () => {
    const provider = createSunbirdSkillProvider()
    const listed = await provider.list({ signal: AbortSignal.timeout(1_000) })
    const candidates: readonly SkillCandidate[] = 'candidates' in listed ? listed.candidates : listed
    expect(candidates).toHaveLength(1)
    const first = candidates[0]
    if (first === undefined) throw new Error('Expected one bundled skill candidate')
    expect(first.name).toBe(SUNBIRD_KOUBO_SKILL_NAME)
    expect(first.source).toBe('bundled')

    const loaded = await provider.get(first, { signal: AbortSignal.timeout(1_000) })
    if (loaded === undefined) throw new Error('Expected bundled skill content')
    expect(loaded.content).toContain('sunbird_search_context')
    expect(loaded.content).toContain('sunbird_diagnose_account')
    expect(loaded.content).toContain('sunbird_openfilm')
    expect(loaded.content).toContain('apply_rules')
  })
})
