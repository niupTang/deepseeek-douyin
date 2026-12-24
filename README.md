# Sunbird Douyin Agent (Built on DeepSeek Harness + Douyin Plugin)

English | [中文](README.zh.md)

**Sunbird Douyin Agent** is a talking-head (口播) video creation and Douyin operations agent base built on [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness) (`dsh`) and the **Sunbird Douyin Plugin** (`@deepseek-ai/dsh-sunbird-workbench` + `integrations/sunbird`).

Instead of treating AI as a detached chat box, it combines DeepSeek Harness's plugin-native agent runtime with Sunbird's local Douyin workbench so creators can drive the entire **Idea → Benchmark → Account Diagnosis → Evidence → Script → Shoot/Edit Plan → Vibe-Motion & OpenFilm → Publish & Post-Publish Review → Personal Style Evolution** loop in one conversation.

## Core Architecture

```mermaid
flowchart LR
    A[Ideas & Benchmarks] --> E[DeepSeek Harness Agent]
    B[Own Videos & Materials] --> E
    C[Personal Style & Rules] --> E
    E --> D[sunbird_* 11 Tools + sunbird-koubo-agent SOP]
    D --> F[Sunbird Douyin Backend /mcp 37 Tools]
    F --> G[Account Diagnosis & Data Center]
    F --> H[Vibe-Motion 8 Templates + OpenFilm Studio]
    F --> I[Douyin & Multi-Platform Publish Center]
    G --> C
```

### What the Douyin Plugin Adds on Top of DeepSeek Harness

- **High-Cohesion Talking-Head Agent Tools (`@deepseek-ai/dsh-sunbird-workbench`)**: Exposes 10 core conversation tools by default (11 when `enablePublishing: true`), routing cleanly to 37 Sunbird MCP tools across HTTP `/mcp` and stdio.
- **Bundled `sunbird-koubo-agent` SOP Skill**: Automatically registered into the host `ctx.skills` catalog (and mirrored under `.agents/skills/sunbird-koubo-agent/SKILL.md`), enforcing five creator disciplines: search-first context retrieval, single `project_id` tracking, strict evidence verification without fabrication, teleprompter-ready scripts + OpenFilm delivery, and human-approved rule evolution.
- **Native DeepSeek Harness Inference Bridge**: Sunbird's backend delegates structured LLM tasks (account diagnosis, benchmark breakdown, idea radar) directly to the active model selected in DeepSeek Harness via a local token-authenticated bridge (`SUNBIRD_DSH_URL` / `SUNBIRD_DSH_TOKEN`), with no duplicate model configuration needed.
- **Sunbird Douyin Workbench UI (`integrations/sunbird`)**:
  - **Benchmark Intelligence & In-Workbench Playback**: Collect Douyin benchmark accounts/videos, paginate and break down viral hooks, and stream cached original Douyin videos directly inside the workbench (`HTTP 206` Range streaming).
  - **Account Diagnosis**: Deterministic metric extraction (2s bounce, 5s retention, completion rate, avg duration, engagement) + structured own & benchmark account diagnosis persisted to history.
  - **Dual-Source Data Center**: Unified view of synced Douyin works and multi-platform publish records with KPI strips, follower calibration, and CSV export.
  - **Vibe-Motion Animated Asset Library**: 8 authentic 1:1 parameterized templates (`ruler-progress`, `light-spotlight`, `fisheye-focus`, `claude-typer`, `vinyl-player`, `candlestick-kline`, `wechat-chat`, `chladni-cosmic`) + custom `window.film` HTML exportable directly to OpenFilm `pages/`.
  - **Built-in Talking-Head Video Editing & OpenFilm Studio**: One-click rough cut (`rough_cut`) performs lossless video copy, HPF + declick + RNNoise/FFT denoising, `-14 LUFS` loudness normalization, automatic silence removal via non-destructive `#t=in,out` trims, local `faster-whisper` VTT/SRT subtitle alignment + editable `pages/captions.html`, jump-cut zoom pacing, Vibe-Motion overlay compositing, `openfilm look` QA (`inspect_edit`), and MP4 rendering synced back to Sunbird.
  - **Multi-Platform Publish Center**: Managed multi-account publishing (Douyin, WeChat Channels, Xiaohongshu, Bilibili, Kuaishou, Baijiahao) with custom cover workflows.

## Interface Preview

### Benchmark Intelligence & Creator Radar

<img src="integrations/sunbird/media/show/benchmark-intelligence.png" alt="Benchmark Intelligence Workbench" width="900" />

### Account Traffic Diagnosis

<img src="integrations/sunbird/media/show/account-diagnosis.png" alt="Account Traffic Diagnosis" width="900" />

### Vibe-Motion Animated Asset Library

<img src="integrations/sunbird/media/show/motion-library.png" alt="Vibe-Motion Animated Asset Library" width="900" />

### Dual-Source Data Center

<img src="integrations/sunbird/media/show/data-center.png" alt="Dual-Source Data Center" width="900" />

### Multi-Platform Publish Center

<img src="integrations/sunbird/media/show/publish-center.png" alt="Multi-Platform Publish Center" width="900" />

## Quick Start

### Prerequisites

- Node.js `>= 24.9.0` (or Node 22+ with `pnpm`)
- Python `>= 3.11`
- Optional: local [OpenFilm](https://github.com/newopenapi/openfilm) CLI for automated video rendering

### Install and Run from Source

```sh
git clone https://github.com/niupTang/deepseeek-douyin.git
cd deepseeek-douyin
pnpm install
pnpm run setup:super-agent
pnpm run dev:super-agent -- --no-open
```

`pnpm run setup:super-agent` prepares the Python virtual environment under `integrations/sunbird/.venv`, installs frontend dependencies, downloads Playwright Chromium, and installs the OpenFilm CLI under `integrations/sunbird/.openfilm-cli`.

`pnpm run dev:super-agent` starts the DeepSeek Harness Web server (`http://127.0.0.1:3080`) together with the managed Sunbird backend (`http://127.0.0.1:5409`) and Sunbird frontend (`http://127.0.0.1:5173`) in one lifecycle. Mutable runtime data (SQLite database, account sessions, and cached videos) is stored outside the repository under `~/.sunbird-super-agent`.

### Build and Package Desktop

```sh
pnpm run build:desktop
pnpm run package:desktop:mac:arm64:unsigned
```

## Agent Tool Surface

| Tool | Purpose |
| --- | --- |
| `sunbird_search_context` | Retrieve all four creator inputs in one call (A ideas, B benchmarks, C own videos/materials/issues, D personal style rules) |
| `sunbird_diagnose_account` | List own/benchmark accounts, inspect structured performance facts, and run/persist account diagnosis reports |
| `sunbird_benchmark` | Collect Douyin benchmark accounts, browse videos, run viral breakdowns, and extract idea radar angles |
| `sunbird_idea_and_profile` | Capture/list ideas and maintain personal style, shooting, and editing-pitfall rules |
| `sunbird_project` | Create, list, and inspect talking-head creation projects tracked by a single `project_id` |
| `sunbird_add_evidence` | Attach verified/unverified/missing cases, materials, clips, or facts with fallback actions |
| `sunbird_save_draft` | Save versioned teleprompter-ready scripts (`script`) and shoot/edit plans (`shoot_edit_plan`) |
| `sunbird_motion_library` | Browse, create, and export Vibe-Motion animated assets directly into OpenFilm `pages/` |
| `sunbird_openfilm` | One-click talking-head rough cut (denoise, silence cut, Whisper subtitles, Vibe-Motion overlays -> `film.html`), `openfilm look` QA, Studio launch, and render & sync MP4 |
| `sunbird_feedback_loop` | Bind published metrics, record 3-line reviews, propose rule updates, and apply user-approved rules |
| `sunbird_publish_video` | *(Disabled by default)* Publish video files via configured platform accounts after explicit confirmation |

## Repository Structure

| Path | Role |
| --- | --- |
| `packages/experimental/sunbird-workbench/` | DeepSeek Harness Douyin plugin (11 tools + DSH inference bridge + bundled SOP skill) |
| `packages/client/ui-sunbird-workbench/` | Embedded Sunbird Workbench panel inside Harness Web/Desktop UI |
| `integrations/sunbird/` | Sunbird Douyin backend (34 MCP tools), Vue3 workbench UI, and Playwright uploaders |
| `.agents/skills/sunbird-koubo-agent/` | Talking-head creator SOP skill (A → L workflow + account diagnosis) |
| `apps/` | DeepSeek Harness CLI, Web, and Electron Desktop shells |
| `scripts/setup-super-agent.ts` | One-command Sunbird Python / Playwright / Frontend runtime setup |

## Author & Contact

Built and maintained by **Sunbird (太阳鸟)** — GitHub: [@niupTang](https://github.com/niupTang).

Interested in AI talking-head agents, DeepSeek Harness plugins, Douyin content workflows, or OpenFilm automation? Follow the WeChat Official Account or add WeChat below:

<table>
  <tr>
    <td align="center">
      <img src="integrations/sunbird/media/mp.jpg" width="200" alt="Sunbird WeChat Official Account" />
      <br />
      <strong>太阳鸟公众号</strong>
      <br />
      AI content automation & creator workflow case studies
    </td>
    <td align="center">
      <img src="integrations/sunbird/media/QR.png" width="200" alt="Sunbird Personal WeChat" />
      <br />
      <strong>太阳鸟个人微信</strong>
      <br />
      Connect for AI video production & plugin exchange
    </td>
  </tr>
</table>

## Safety and Contributing

- Review [SAFETY.md](SAFETY.md) before enabling automated publishing or running agent commands on production accounts.
- See [CONTRIBUTING.md](CONTRIBUTING.md) for development and contribution guidelines.
- Review [BRAND_GUIDELINES.md](BRAND_GUIDELINES.md) regarding DeepSeek Harness trademark usage.

## License and Attribution

- The underlying DeepSeek Harness framework is licensed under the [MIT License](LICENSE), with third-party disclosures in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- The vendored Sunbird integration under `integrations/sunbird/` retains its license terms in [integrations/sunbird/LICENSE](integrations/sunbird/LICENSE) (details in `integrations/sunbird/README.md`).
