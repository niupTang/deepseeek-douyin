# Sunbird workbench adapter

This plugin connects DeepSeek Harness to Sunbird OS (`integrations/sunbird`) to form a complete talking-head (口播) video creation and account-diagnosis agent base.

## Registered tool surface

The adapter exposes **10 high-cohesion model tools** by default (plus optional `sunbird_publish_video` when `enablePublishing: true`), routing cleanly to all Sunbird MCP capabilities:

1. `sunbird_benchmark` — collect Douyin benchmark accounts, list benchmark videos, analyze viral breakdowns, and run idea radar.
2. `sunbird_diagnose_account` — list diagnosable own/benchmark accounts, inspect structured account performance facts, and run or persist account diagnosis reports.
3. `sunbird_search_context` — retrieve all four creator inputs in one call (A idea inbox, B benchmark videos, C own videos/materials/editing issues, D personal style rules).
4. `sunbird_idea_and_profile` — capture/list ideas and read/update personal style and editing-pitfall rules.
5. `sunbird_project` — create, list, and inspect creation projects tracked by one stable `project_id`.
6. `sunbird_add_evidence` — bind verified/unverified/missing cases, materials, clips, or facts with fallback actions.
7. `sunbird_save_draft` — persist versioned teleprompter-ready scripts (`kind=script`) and shoot/edit plans (`kind=shoot_edit_plan`).
8. `sunbird_openfilm` — export handoff bundles, list/init/open OpenFilm Studio projects, render & sync final MP4 deliveries, and inspect delivery history.
9. `sunbird_motion_library` — browse, create, and export reusable Vibe-Motion animated assets directly into OpenFilm `pages/`.
10. `sunbird_feedback_loop` — bind published work metrics, record three-line review feedback, propose rule updates, apply user-confirmed rules, and review published content.
11. `sunbird_publish_video` *(only when `enablePublishing: true`)* — publish video files through configured platform accounts after explicit user confirmation.

The adapter also registers the bundled `sunbird-koubo-agent` SOP skill into `ctx.skills` (with `BUNDLED_SKILL_RANK`, so local user/project overrides take precedence).

```yaml
- id: sunbird-workbench
  name: '@deepseek-ai/dsh-sunbird-workbench'
  config:
    baseUrl: http://127.0.0.1:5409
    timeoutMs: 320000
    enablePublishing: false
    manageRuntime: true
```

## Authentication and commercial licensing

- When `manageRuntime: true`, the adapter automatically bridges its per-process inference token (`SUNBIRD_DSH_TOKEN`) to `SunbirdClient` via `X-Sunbird-Host-Token` for `/mcp` calls.
- Sunbird's backend **always** enforces cloud license and 7-day offline grace validation (`license_registry.status()["valid"]`) even on host-bridge `/mcp` calls, returning HTTP `403` when the license is inactive or expired.
- For an independently managed Sunbird backend, set `authToken` (bearer token from Sunbird login) or `hostToken` in a private profile patch and never commit secrets.

Publishing is absent by default because it changes third-party state. Set `enablePublishing: true` only when the profile's ordinary tool permission policy requires user confirmation.

## Integrated Super-agent runtime

The Web application profile opts into the vendored runtime under `integrations/sunbird`. Prepare it once, then use the combined start command:

```sh
pnpm install
pnpm run setup:super-agent
pnpm run dev:super-agent -- --no-open
```

Sunbird's mutable database, account state, and license state are stored under `~/.sunbird-super-agent` rather than in the repository.

## Known limitations and deferred work

Sunbird owns Douyin authentication, local data, and platform automation. The upstream MCP endpoint returns unconstrained JSON, so tools expose results as formatted JSON text.
