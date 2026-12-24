/** High-cohesion Sunbird talking-head (口播) agent tool surface over the 34 Sunbird MCP tools. @module */
import { defineTool } from '@deepseek-ai/dsh-tools'
import type { ToolDefinition } from '@deepseek-ai/dsh-tools'
import type { JsonValue } from '@deepseek-ai/dsh-util-values'
import type { SunbirdClient } from './client.ts'

const OUTPUT = { type: 'string' } as const
const json = (value: JsonValue): string => JSON.stringify(value, null, 2)
const render = (_args: unknown, value: string) => [{ type: 'text' as const, text: value }]

const OBJECT_ITEM = { type: 'object', additionalProperties: true } as const

function cleanArgs(entries: Record<string, JsonValue | undefined>): Record<string, JsonValue> {
  const result: Record<string, JsonValue> = {}
  for (const [key, value] of Object.entries(entries)) {
    if (value !== undefined) result[key] = value
  }
  return result
}

function requireField<T>(value: T | undefined, field: string, action: string): T {
  if (value === undefined) {
    throw new Error(`Missing required parameter "${field}" for action "${action}".`)
  }
  return value
}

/** Options controlling which Sunbird tools are exposed to the agent. */
export interface CreateSunbirdToolsOptions {
  readonly enablePublishing?: boolean
}

/**
 * Build the 10-tool (or 11-tool when publishing is enabled) talking-head creation
 * and account-diagnosis tool suite backed by a `SunbirdClient`.
 */
export function createSunbirdTools(
  client: Pick<SunbirdClient, 'invoke'>,
  options: CreateSunbirdToolsOptions = {},
): readonly ToolDefinition[] {
  const invoke = async (
    tool: string,
    args: Record<string, JsonValue | undefined>,
    signal: AbortSignal,
  ): Promise<string> => json(await client.invoke(tool, cleanArgs(args), signal))

  const tools: ToolDefinition[] = [
    // 1. Benchmark intelligence & viral breakdown
    defineTool({
      name: 'sunbird_benchmark',
      description: 'Collect, browse, break down, and extract content angles from Douyin benchmark accounts and videos in Sunbird.',
      parameters: {
        action: {
          type: 'string',
          enum: ['collect_account', 'list_videos', 'analyze_video', 'idea_radar'] as const,
          required: true,
          description: 'Benchmark action: collect_account, list_videos, analyze_video, or idea_radar.',
        },
        homepage_url: { type: 'string', description: 'Douyin account homepage URL (required for collect_account).' },
        max_videos: { type: 'integer', description: 'Max recent videos to collect, 1-50 (for collect_account).' },
        account_id: { type: 'integer', description: 'Benchmark account id (required for list_videos).' },
        page: { type: 'integer', description: 'Page number starting at 1 (for list_videos).' },
        page_size: { type: 'integer', description: 'Items per page, 1-100 (for list_videos).' },
        video_id: { type: 'integer', description: 'Benchmark video id (required for analyze_video and idea_radar).' },
        target_direction: { type: 'string', description: 'Target creator direction (for idea_radar).' },
        force: { type: 'boolean', description: 'Force recomputation instead of returning cached results.' },
        force_transcription: { type: 'boolean', description: 'Force re-transcribing audio (for idea_radar).' },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => {
        switch (args.action) {
          case 'collect_account':
            return invoke('collect_douyin_account', {
              homepage_url: requireField(args.homepage_url, 'homepage_url', args.action),
              max_videos: args.max_videos,
            }, exec.signal)
          case 'list_videos':
            return invoke('list_benchmark_videos', {
              account_id: requireField(args.account_id, 'account_id', args.action),
              page: args.page,
              page_size: args.page_size,
            }, exec.signal)
          case 'analyze_video':
            return invoke('analyze_benchmark_video', {
              video_id: requireField(args.video_id, 'video_id', args.action),
              force: args.force,
            }, exec.signal)
          case 'idea_radar':
            return invoke('run_idea_radar', {
              video_id: requireField(args.video_id, 'video_id', args.action),
              target_direction: args.target_direction,
              force: args.force,
              force_transcription: args.force_transcription,
            }, exec.signal)
        }
      },
    }),

    // 2. Account diagnosis (own & benchmark)
    defineTool({
      name: 'sunbird_diagnose_account',
      description: 'List diagnosable own/benchmark Douyin accounts, inspect structured account performance facts, or run and persist an account diagnosis report.',
      parameters: {
        action: {
          type: 'string',
          enum: ['list_accounts', 'get_facts', 'run_diagnosis'] as const,
          required: true,
          description: 'Diagnosis action: list_accounts, get_facts, or run_diagnosis.',
        },
        target_type: {
          type: 'string',
          enum: ['all', 'own', 'benchmark'] as const,
          description: 'Scope: all/own/benchmark for list_accounts; own/benchmark for get_facts and run_diagnosis.',
        },
        target_id: {
          type: 'integer',
          description: 'Account id: user_info.id for own accounts, benchmark account id for benchmark accounts.',
        },
        include_reports: { type: 'boolean', description: 'Include recent diagnosis report summaries (for list_accounts).' },
        report_limit: { type: 'integer', description: 'Max recent report summaries to include, 1-50 (for list_accounts).' },
        report_id: { type: 'integer', description: 'Existing report id to fetch directly (optional for run_diagnosis).' },
        report: {
          type: 'object',
          additionalProperties: true,
          description: 'Optional pre-computed structured diagnosis report object to persist directly into Sunbird history.',
        },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => {
        switch (args.action) {
          case 'list_accounts':
            return invoke('list_diagnosis_accounts', {
              target_type: args.target_type,
              include_reports: args.include_reports,
              report_limit: args.report_limit,
            }, exec.signal)
          case 'get_facts':
            return invoke('get_account_diagnosis_facts', {
              target_type: requireField(args.target_type, 'target_type', args.action),
              target_id: requireField(args.target_id, 'target_id', args.action),
            }, exec.signal)
          case 'run_diagnosis':
            if (args.report_id !== undefined) {
              return invoke('run_account_diagnosis', { report_id: args.report_id }, exec.signal)
            }
            return invoke('run_account_diagnosis', {
              target_type: requireField(args.target_type, 'target_type', args.action),
              target_id: requireField(args.target_id, 'target_id', args.action),
              report: args.report,
            }, exec.signal)
        }
      },
    }),

    // 3. Unified 4-source context retrieval (A + B + C + D)
    defineTool({
      name: 'sunbird_search_context',
      description: 'Search all four Sunbird creator context sources in one call: A) idea inbox, B) benchmark videos & analyses, C) own videos/materials/recent editing issues, and D) personal style & experience rules. Call this before proposing topics or writing scripts.',
      parameters: {
        query: { type: 'string', description: 'Topic, keyword, or creation question.' },
        idea_id: { type: 'string', description: 'Optional idea id to center retrieval around.' },
        benchmark_video_ids: {
          type: 'array',
          items: { type: 'integer' },
          description: 'Optional benchmark video ids to pull into context.',
        },
        limit_per_source: { type: 'integer', description: 'Max items returned per source (1-20, default 5).' },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => invoke('search_creation_context', {
        query: args.query,
        idea_id: args.idea_id,
        benchmark_video_ids: args.benchmark_video_ids,
        limit_per_source: args.limit_per_source,
      }, exec.signal),
    }),

    // 4. Idea inbox (A) & personal creator profile/rules (D)
    defineTool({
      name: 'sunbird_idea_and_profile',
      description: 'Capture or browse creator ideas (A), and read or update personal style, positioning, shooting, and editing-pitfall rules (D).',
      parameters: {
        action: {
          type: 'string',
          enum: ['capture_idea', 'list_ideas', 'get_profile', 'upsert_rule'] as const,
          required: true,
          description: 'Operation: capture_idea, list_ideas, get_profile, or upsert_rule.',
        },
        raw_input: { type: 'string', description: 'Creator raw thought or inspiration (required for capture_idea).' },
        title: { type: 'string', description: 'Idea title or rule title (required for upsert_rule).' },
        user_claim: { type: 'string', description: 'Core creator claim preserved verbatim (for capture_idea).' },
        source_type: {
          type: 'string',
          enum: ['note', 'link', 'video', 'benchmark_video', 'idea_radar'] as const,
          description: 'Idea source type (for capture_idea).',
        },
        source_ref: { type: 'string', description: 'Source URL or reference id (for capture_idea).' },
        attachments: { type: 'array', items: OBJECT_ITEM, description: 'Optional attachments (for capture_idea).' },
        status: {
          type: 'string',
          enum: ['inbox', 'selected', 'archived'] as const,
          description: 'Idea status filter (for list_ideas).',
        },
        limit: { type: 'integer', description: 'Max ideas to list (for list_ideas).' },
        category: {
          type: 'string',
          enum: ['positioning', 'voice_style', 'opening_rule', 'structure_rule', 'shooting_rule', 'editing_pitfall', 'taboo'] as const,
          description: 'Rule category (optional for get_profile; required for upsert_rule).',
        },
        include_experimental: { type: 'boolean', description: 'Include experimental rules (for get_profile).' },
        id: { type: 'string', description: 'Existing rule id to update (optional for upsert_rule).' },
        rule_text: { type: 'string', description: 'Concrete rule text (required for upsert_rule).' },
        examples: { type: 'array', items: OBJECT_ITEM, description: 'Optional rule examples (for upsert_rule).' },
        scope: { type: 'string', description: 'Rule scope, defaults to global (for upsert_rule).' },
        confidence: {
          type: 'string',
          enum: ['confirmed', 'experimental'] as const,
          description: 'Rule confidence level (for upsert_rule).',
        },
        active: { type: 'boolean', description: 'Whether the rule is active (for upsert_rule).' },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => {
        switch (args.action) {
          case 'capture_idea':
            return invoke('capture_idea', {
              raw_input: requireField(args.raw_input, 'raw_input', args.action),
              title: args.title,
              user_claim: args.user_claim,
              source_type: args.source_type,
              source_ref: args.source_ref,
              attachments: args.attachments,
            }, exec.signal)
          case 'list_ideas':
            return invoke('list_ideas', {
              status: args.status,
              limit: args.limit,
            }, exec.signal)
          case 'get_profile':
            return invoke('get_creator_profile', {
              category: args.category,
              include_experimental: args.include_experimental,
            }, exec.signal)
          case 'upsert_rule':
            return invoke('upsert_creator_rule', {
              id: args.id,
              category: requireField(args.category, 'category', args.action),
              title: requireField(args.title, 'title', args.action),
              rule_text: requireField(args.rule_text, 'rule_text', args.action),
              examples: args.examples,
              scope: args.scope,
              confidence: args.confidence,
              active: args.active,
            }, exec.signal)
        }
      },
    }),

    // 5. Creation project lifecycle (F -> K)
    defineTool({
      name: 'sunbird_project',
      description: 'Create, list, or inspect talking-head creation projects tracked by a single stable project_id from topic selection through post-publish review.',
      parameters: {
        action: {
          type: 'string',
          enum: ['create', 'list', 'get'] as const,
          required: true,
          description: 'Project action: create, list, or get.',
        },
        project_id: { type: 'string', description: 'Project id (required for get; optional custom slug for create).' },
        title: { type: 'string', description: 'Project title (required for create).' },
        audience_problem: { type: 'string', description: 'Single audience problem solved by this video (for create).' },
        user_claim: { type: 'string', description: 'Creator core judgment preserved verbatim (for create).' },
        selected_angle: { type: 'string', description: 'Chosen narrative angle (for create).' },
        hypothesis: { type: 'string', description: 'Single hypothesis to test in this video (for create).' },
        idea_id: { type: 'string', description: 'Optional linked idea id (for create).' },
        stage: {
          type: 'string',
          enum: ['topic', 'evidence', 'script', 'plan', 'producing', 'published', 'reviewed', 'dropped'] as const,
          description: 'Optional stage filter (for list).',
        },
        limit: { type: 'integer', description: 'Max projects to return (for list).' },
        include_history: { type: 'boolean', description: 'Include full artifact version history (for get).' },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => {
        switch (args.action) {
          case 'create':
            return invoke('create_creation_project', {
              title: requireField(args.title, 'title', args.action),
              audience_problem: args.audience_problem,
              user_claim: args.user_claim,
              selected_angle: args.selected_angle,
              hypothesis: args.hypothesis,
              idea_id: args.idea_id,
              project_id: args.project_id,
            }, exec.signal)
          case 'list':
            return invoke('list_creation_projects', {
              stage: args.stage,
              limit: args.limit,
            }, exec.signal)
          case 'get':
            return invoke('get_creation_project', {
              project_id: requireField(args.project_id, 'project_id', args.action),
              include_history: args.include_history,
            }, exec.signal)
        }
      },
    }),

    // 6. Evidence & fact binding (G)
    defineTool({
      name: 'sunbird_add_evidence',
      description: 'Bind a real-world case, local material, own/benchmark video clip, or external fact to a creation project with verification status and missing-asset fallback (G).',
      parameters: {
        project_id: { type: 'string', required: true, description: 'Creation project id.' },
        source_type: {
          type: 'string',
          enum: ['own_experience', 'own_material', 'own_video', 'benchmark_video', 'benchmark_transcript', 'external_fact'] as const,
          required: true,
          description: 'Evidence source category.',
        },
        claim_supported: { type: 'string', required: true, description: 'Specific claim supported by this evidence.' },
        author_or_origin: { type: 'string', description: 'Author, publication, or source origin.' },
        source_ref_id: { type: 'string', description: 'Referenced video/material/document id or URL.' },
        excerpt: { type: 'string', description: 'Relevant quote, data point, or observation.' },
        timecode: { type: 'string', description: 'Optional timestamp or segment timecode.' },
        asset_path: { type: 'string', description: 'Optional local media/screenshot path.' },
        verification_status: {
          type: 'string',
          enum: ['verified', 'unverified', 'missing'] as const,
          description: 'Verification status (default unverified).',
        },
        fallback_action: { type: 'string', description: 'Fallback visual or script adjustment if asset/fact is missing.' },
        used_in_segment_id: { type: 'string', description: 'Optional script segment id.' },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => invoke('add_project_evidence', {
        project_id: args.project_id,
        source_type: args.source_type,
        claim_supported: args.claim_supported,
        author_or_origin: args.author_or_origin,
        source_ref_id: args.source_ref_id,
        excerpt: args.excerpt,
        timecode: args.timecode,
        asset_path: args.asset_path,
        verification_status: args.verification_status,
        fallback_action: args.fallback_action,
        used_in_segment_id: args.used_in_segment_id,
      }, exec.signal),
    }),

    // 7. Versioned script (H) & shoot/edit plan (I)
    defineTool({
      name: 'sunbird_save_draft',
      description: 'Save a versioned talking-head script (kind=script, teleprompter-ready full_text) or shoot-and-edit plan (kind=shoot_edit_plan) for a creation project.',
      parameters: {
        kind: {
          type: 'string',
          enum: ['script', 'shoot_edit_plan'] as const,
          required: true,
          description: 'Artifact kind: script (H) or shoot_edit_plan (I).',
        },
        project_id: { type: 'string', required: true, description: 'Creation project id.' },
        full_text: { type: 'string', description: 'Clean teleprompter-ready spoken script text (required for kind=script).' },
        segments: { type: 'array', items: OBJECT_ITEM, description: 'Structured segments with beats and visuals (for kind=script).' },
        plan: {
          type: 'object',
          additionalProperties: true,
          description: 'Structured shoot/edit plan with scene groups, visual fallbacks, cover spec, and pitfall checks (required for kind=shoot_edit_plan).',
        },
        base_version: { type: 'integer', description: 'Optional optimistic lock base version.' },
        applied_rule_ids: { type: 'array', items: { type: 'string' }, description: 'Creator rule ids applied in this draft.' },
        applied_evidence_ids: { type: 'array', items: { type: 'string' }, description: 'Evidence ids cited in this draft.' },
        missing_facts: { type: 'array', items: { type: 'string' }, description: 'Unverified facts explicitly flagged (for kind=script).' },
        estimated_total_sec: { type: 'integer', description: 'Estimated spoken duration in seconds (for kind=script).' },
        change_note: { type: 'string', description: 'Short summary of changes in this version.' },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => {
        if (args.kind === 'script') {
          return invoke('save_script_version', {
            project_id: args.project_id,
            full_text: requireField(args.full_text, 'full_text', args.kind),
            segments: args.segments,
            base_version: args.base_version,
            applied_rule_ids: args.applied_rule_ids,
            applied_evidence_ids: args.applied_evidence_ids,
            missing_facts: args.missing_facts,
            estimated_total_sec: args.estimated_total_sec,
            change_note: args.change_note,
          }, exec.signal)
        }
        return invoke('save_shoot_edit_plan', {
          project_id: args.project_id,
          plan: requireField(args.plan, 'plan', args.kind),
          base_version: args.base_version,
          applied_rule_ids: args.applied_rule_ids,
          applied_evidence_ids: args.applied_evidence_ids,
          change_note: args.change_note,
        }, exec.signal)
      },
    }),

    // 8. OpenFilm Studio & talking-head editing pipeline (I -> J -> K)
    defineTool({
      name: 'sunbird_openfilm',
      description: 'Run the talking-head video editing pipeline and OpenFilm Studio bridge (I -> J -> K): one-click rough cut (denoise + -14 LUFS + silence cut + Whisper subtitles + Vibe-Motion overlays -> film.html), visual/loudness QA (inspect_edit), standalone transcription (transcribe_video), handoff export, Studio launch, render & sync MP4, and delivery history.',
      parameters: {
        action: {
          type: 'string',
          enum: [
            'rough_cut',
            'inspect_edit',
            'transcribe_video',
            'export_handoff',
            'list_recent',
            'init_project',
            'open_project',
            'render_and_sync',
            'get_deliveries',
          ] as const,
          required: true,
          description: 'OpenFilm editing or delivery action.',
        },
        project_id: { type: 'string', description: 'Creation project id.' },
        source_video: { type: 'string', description: 'Raw talking-head recording path (required for rough_cut and transcribe_video).' },
        title: { type: 'string', description: 'Optional film title (for rough_cut).' },
        denoise: { type: 'boolean', description: 'Apply HPF + declick + RNNoise/FFT denoise + loudnorm (default true, for rough_cut).' },
        target_lufs: { type: 'number', description: 'Target loudness in LUFS (default -14, for rough_cut).' },
        remove_silence: { type: 'boolean', description: 'Auto-cut dead air with non-destructive #t=in,out trims (default true, for rough_cut).' },
        silence_db: { type: 'number', description: 'Silence threshold in dB (default -32, for rough_cut).' },
        min_silence_sec: { type: 'number', description: 'Min silence gap duration in seconds to trim (default 0.45, for rough_cut).' },
        pad_sec: { type: 'number', description: 'Padding in seconds kept around speech edges (default 0.10, for rough_cut).' },
        transcribe: { type: 'boolean', description: 'Run local faster-whisper transcription for VTT/SRT subtitles (default true, for rough_cut).' },
        whisper_model: { type: 'string', description: 'Optional Whisper model size override (e.g. base, small).' },
        jump_cut_zoom: { type: 'boolean', description: 'Alternate subtle 1.07x framing on jump cuts to boost retention (default true, for rough_cut).' },
        burn_captions_track: { type: 'boolean', description: 'Add an editable pages/captions.html subtitle overlay track to film.html (default true, for rough_cut).' },
        motion_overlays: {
          type: 'array',
          items: OBJECT_ITEM,
          description: 'Optional Vibe-Motion assets to export and overlay on Track 1: [{ asset_id, at, duration, left, top, width, height }].',
        },
        render: { type: 'boolean', description: 'Immediately run openfilm render and sync MP4 after rough_cut (requires project_id).' },
        target: { type: 'string', description: 'Optional timestamp (e.g. 4.5) or range (0-10) for inspect_edit.' },
        full: { type: 'boolean', description: 'Inspect every rendered frame for flash/freeze/black defects (for inspect_edit).' },
        loudness: { type: 'number', description: 'Check mix loudness against target LUFS, e.g. -14 (for inspect_edit).' },
        output_srt: { type: 'string', description: 'Optional SRT output path (for transcribe_video).' },
        output_vtt: { type: 'string', description: 'Optional WebVTT output path (for transcribe_video).' },
        output_dir: { type: 'string', description: 'Optional handoff output directory (for export_handoff).' },
        limit: { type: 'integer', description: 'Max recent OpenFilm projects to list (for list_recent).' },
        film_dir: { type: 'string', description: 'Local OpenFilm project directory path.' },
        open_studio: { type: 'boolean', description: 'Launch OpenFilm Studio right after init_project or rough_cut.' },
        open_browser: { type: 'boolean', description: 'Open browser window when launching Studio (for open_project).' },
        video_path: { type: 'string', description: 'Output or existing MP4 file path (for render_and_sync).' },
        version_id: { type: 'string', description: 'Optional delivery version id (for render_and_sync).' },
        version_label: { type: 'string', description: 'Optional delivery label (for render_and_sync).' },
        cover_path: { type: 'string', description: 'Optional cover image path (for render_and_sync).' },
        subtitle_path: { type: 'string', description: 'Optional subtitle file path (for render_and_sync).' },
        render_args: { type: 'array', items: { type: 'string' }, description: 'Extra CLI arguments passed to openfilm render.' },
        issues: { type: 'array', items: OBJECT_ITEM, description: 'Editing issues to record with this delivery.' },
        skip_render: { type: 'boolean', description: 'Skip calling openfilm render and only sync an existing MP4.' },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => {
        switch (args.action) {
          case 'rough_cut':
            return invoke('openfilm_rough_cut_project', {
              source_video: requireField(args.source_video, 'source_video', args.action),
              project_id: args.project_id,
              film_dir: args.film_dir,
              title: args.title,
              denoise: args.denoise,
              target_lufs: args.target_lufs,
              remove_silence: args.remove_silence,
              silence_db: args.silence_db,
              min_silence_sec: args.min_silence_sec,
              pad_sec: args.pad_sec,
              transcribe: args.transcribe,
              whisper_model: args.whisper_model,
              jump_cut_zoom: args.jump_cut_zoom,
              burn_captions_track: args.burn_captions_track,
              motion_overlays: args.motion_overlays,
              render: args.render,
              open_studio: args.open_studio,
            }, exec.signal)
          case 'inspect_edit':
            return invoke('openfilm_inspect_project', {
              project_id: args.project_id,
              film_dir: args.film_dir,
              target: args.target,
              full: args.full,
              loudness: args.loudness,
            }, exec.signal)
          case 'transcribe_video':
            return invoke('openfilm_transcribe_video', {
              source_video: requireField(args.source_video, 'source_video', args.action),
              output_srt: args.output_srt,
              output_vtt: args.output_vtt,
              whisper_model: args.whisper_model,
            }, exec.signal)
          case 'export_handoff':
            return invoke('export_production_handoff', {
              project_id: requireField(args.project_id, 'project_id', args.action),
              output_dir: args.output_dir,
            }, exec.signal)
          case 'list_recent':
            return invoke('openfilm_list_recent', { limit: args.limit }, exec.signal)
          case 'init_project':
            return invoke('openfilm_init_project', {
              project_id: requireField(args.project_id, 'project_id', args.action),
              film_dir: args.film_dir,
              open_studio: args.open_studio,
            }, exec.signal)
          case 'open_project':
            return invoke('openfilm_open_project', {
              project_id: args.project_id,
              film_dir: args.film_dir,
              open_browser: args.open_browser,
            }, exec.signal)
          case 'render_and_sync':
            return invoke('openfilm_render_and_sync', {
              project_id: requireField(args.project_id, 'project_id', args.action),
              film_dir: args.film_dir,
              video_path: args.video_path,
              version_id: args.version_id,
              version_label: args.version_label,
              cover_path: args.cover_path,
              subtitle_path: args.subtitle_path,
              render_args: args.render_args,
              issues: args.issues,
              skip_render: args.skip_render,
            }, exec.signal)
          case 'get_deliveries':
            return invoke('get_project_deliveries', {
              project_id: requireField(args.project_id, 'project_id', args.action),
            }, exec.signal)
        }
      },
    }),

    // 9. Vibe-Motion animated asset library
    defineTool({
      name: 'sunbird_motion_library',
      description: 'Browse, create, and export reusable Vibe-Motion animated assets (8 built-in templates or custom window.film HTML) directly into an OpenFilm project pages/ folder.',
      parameters: {
        action: {
          type: 'string',
          enum: ['list', 'create', 'export_page'] as const,
          required: true,
          description: 'Motion asset action: list, create, or export_page.',
        },
        category: {
          type: 'string',
          enum: ['all', 'ruler', 'spotlight', 'fisheye', 'terminal', 'vinyl', 'finance', 'chat', 'particles', 'custom'] as const,
          description: 'Asset category filter (for list) or asset category (for create).',
        },
        query: { type: 'string', description: 'Keyword search (for list).' },
        include_templates: { type: 'boolean', description: 'Include template catalog metadata (for list).' },
        limit: { type: 'integer', description: 'Max assets to list.' },
        name: { type: 'string', description: 'Display name of the new motion asset (required for create).' },
        template_id: {
          type: 'string',
          enum: ['ruler-progress', 'light-spotlight', 'fisheye-focus', 'claude-typer', 'vinyl-player', 'candlestick-kline', 'wechat-chat', 'chladni-cosmic', 'custom'] as const,
          description: 'Vibe-Motion template id or custom (required for create).',
        },
        description: { type: 'string', description: 'Short usage description (for create).' },
        tags: { type: 'array', items: { type: 'string' }, description: 'Searchable tags (for create).' },
        width: { type: 'integer', description: 'Canvas width in px (for create).' },
        height: { type: 'integer', description: 'Canvas height in px (for create).' },
        duration: { type: 'number', description: 'Animation duration in seconds (for create).' },
        transparent_bg: { type: 'boolean', description: 'Render with transparent background for overlay compositing.' },
        params: { type: 'object', additionalProperties: true, description: 'Template parameter overrides (for create).' },
        custom_html: { type: 'string', description: 'Custom window.film HTML source when template_id=custom.' },
        asset_id: { type: 'string', description: 'Motion asset id to export (required for export_page).' },
        film_dir: { type: 'string', description: 'Target OpenFilm directory (for export_page).' },
        project_id: { type: 'string', description: 'Creation project id bound to an OpenFilm directory (for export_page).' },
        filename: { type: 'string', description: 'Optional page filename slug without .html (for export_page).' },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => {
        switch (args.action) {
          case 'list':
            return invoke('motion_list_assets', {
              category: args.category,
              query: args.query,
              include_templates: args.include_templates,
              limit: args.limit,
            }, exec.signal)
          case 'create':
            return invoke('motion_create_asset', {
              name: requireField(args.name, 'name', args.action),
              template_id: requireField(args.template_id, 'template_id', args.action),
              category: args.category === 'all' ? undefined : args.category,
              description: args.description,
              tags: args.tags,
              width: args.width,
              height: args.height,
              duration: args.duration,
              transparent_bg: args.transparent_bg,
              params: args.params,
              custom_html: args.custom_html,
            }, exec.signal)
          case 'export_page':
            return invoke('motion_export_openfilm_page', {
              asset_id: requireField(args.asset_id, 'asset_id', args.action),
              film_dir: args.film_dir,
              project_id: args.project_id,
              filename: args.filename,
            }, exec.signal)
        }
      },
    }),

    // 10. Post-publish feedback & human-approved rule evolution (K -> L -> D)
    defineTool({
      name: 'sunbird_feedback_loop',
      description: 'Close the post-publish learning loop (K -> L -> D): bind published work metrics, record three-line review feedback, propose pending rule updates, apply user-approved rule decisions, or run published-work performance review.',
      parameters: {
        action: {
          type: 'string',
          enum: ['bind_published', 'record_feedback', 'propose_rules', 'apply_rules', 'review_content'] as const,
          required: true,
          description: 'Feedback loop action.',
        },
        project_id: { type: 'string', description: 'Creation project id (required for bind_published and record_feedback).' },
        publish_status: {
          type: 'string',
          enum: ['unpublished', 'published_no_metrics', 'published'] as const,
          description: 'Honest publish status (required for bind_published).',
        },
        own_video_id: { type: 'string', description: 'Published own video id (for bind_published).' },
        unpublish_reason: { type: 'string', description: 'Reason when publish_status=unpublished.' },
        manual_metrics: { type: 'object', additionalProperties: true, description: 'Real manually entered metrics (for bind_published).' },
        keep_next: { type: 'string', description: 'What worked and should be kept next time (for record_feedback).' },
        change_next: { type: 'string', description: 'What to change next time (for record_feedback).' },
        experiment_next: { type: 'string', description: 'Single experiment to try in the next video (for record_feedback).' },
        audience_comments: { type: 'array', items: OBJECT_ITEM, description: 'Representative audience comments (for record_feedback).' },
        auto_attach_editing_issues: { type: 'boolean', description: 'Automatically attach synced editing issues (for record_feedback).' },
        feedback_id: { type: 'string', description: 'Feedback id (required for propose_rules and apply_rules).' },
        proposals: { type: 'array', items: OBJECT_ITEM, description: 'Pending creator-rule update proposals (required for propose_rules).' },
        decisions: {
          type: 'array',
          items: {
            type: 'object',
            properties: {
              proposal_id: { type: 'string', required: true },
              decision: { type: 'string', enum: ['approved', 'rejected'] as const, required: true },
            },
            additionalProperties: false,
          },
          description: 'User-confirmed approval/rejection decisions (required for apply_rules).',
        },
        work_id: { type: 'integer', description: 'Optional published work id (for review_content).' },
        limit: { type: 'integer', description: 'Max works to analyze (for review_content).' },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => {
        switch (args.action) {
          case 'bind_published':
            return invoke('bind_published_work', {
              project_id: requireField(args.project_id, 'project_id', args.action),
              publish_status: requireField(args.publish_status, 'publish_status', args.action),
              own_video_id: args.own_video_id,
              unpublish_reason: args.unpublish_reason,
              manual_metrics: args.manual_metrics,
            }, exec.signal)
          case 'record_feedback':
            return invoke('record_project_feedback', {
              project_id: requireField(args.project_id, 'project_id', args.action),
              keep_next: args.keep_next,
              change_next: args.change_next,
              experiment_next: args.experiment_next,
              audience_comments: args.audience_comments,
              auto_attach_editing_issues: args.auto_attach_editing_issues,
            }, exec.signal)
          case 'propose_rules':
            return invoke('propose_rule_updates', {
              feedback_id: requireField(args.feedback_id, 'feedback_id', args.action),
              proposals: requireField(args.proposals, 'proposals', args.action),
            }, exec.signal)
          case 'apply_rules':
            return invoke('apply_rule_updates', {
              feedback_id: requireField(args.feedback_id, 'feedback_id', args.action),
              decisions: requireField(args.decisions, 'decisions', args.action),
            }, exec.signal)
          case 'review_content':
            return invoke('review_published_content', {
              work_id: args.work_id,
              limit: args.limit,
            }, exec.signal)
        }
      },
    }),
  ]

  // 11. Optional external publishing tool (off by default)
  if (options.enablePublishing === true) {
    tools.push(defineTool({
      name: 'sunbird_publish_video',
      description: 'Publish video files through configured Sunbird platform accounts. This changes external third-party state and must only run after explicit user confirmation.',
      parameters: {
        platform_type: {
          type: 'integer',
          required: true,
          description: 'Platform code (1=Xiaohongshu, 2=WeChat Channels, 3=Douyin, 4=Kuaishou, 5=Bilibili).',
        },
        file_list: { type: 'array', items: { type: 'string' }, required: true, description: 'Local video file paths.' },
        account_list: { type: 'array', items: { type: 'string' }, required: true, description: 'Configured account identifiers.' },
        title: { type: 'string', required: true, description: 'Video publish title.' },
        tags: { type: 'array', items: { type: 'string' }, description: 'Topic tags.' },
        thumbnail_path: { type: 'string', description: 'Optional cover image path.' },
      },
      output: { schema: OUTPUT, render },
      execute: (args, exec) => invoke('publish_video', {
        platform_type: args.platform_type,
        file_list: args.file_list,
        account_list: args.account_list,
        title: args.title,
        tags: args.tags,
        thumbnail_path: args.thumbnail_path,
      }, exec.signal),
    }))
  }

  return tools
}
