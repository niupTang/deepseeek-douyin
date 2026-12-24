# Sunbird Douyin Agent（基于 DeepSeek Harness + 抖音插件）

[English](README.md) | 中文

**Sunbird Douyin Agent** 是基于 [DeepSeek Harness](https://github.com/deepseek-ai/deepseek-harness)（`dsh`）与 **太阳鸟抖音插件**（`@deepseek-ai/dsh-sunbird-workbench` + `integrations/sunbird`）构建的口播视频创作与抖音账号运营智能体底座。

它不再把 AI 当成孤立的聊天框，而是将 DeepSeek Harness 的原生插件化 Agent 运行时与太阳鸟本地抖音工作台深度打通，让创作者在一次对话里跑通 **想法输入 → 对标采集拆解 → 账号诊断 → 证据核验 → 提词器口播稿 → 拍剪方案 → Vibe-Motion 动画与 OpenFilm 剪辑 → 发布后复盘 → 个人风格库进化** 的完整闭环。

## 核心架构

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

### 抖音插件在 DeepSeek Harness 上扩展的核心能力

- **高内聚口播 Agent 工具面（`@deepseek-ai/dsh-sunbird-workbench`）**：默认向模型注册 10 个口播创作与运营核心工具（开启 `enablePublishing: true` 时为 11 个），底层完整路由至太阳鸟 37 个 MCP 工具（同时支持 HTTP `/mcp` 与 stdio）。
- **内置 `sunbird-koubo-agent` SOP 技能**：自动注册到宿主 `ctx.skills` 目录（同时同步在 `.agents/skills/sunbird-koubo-agent/SKILL.md`），固化五条铁律：先检索再建议、单 `project_id` 贯穿全周期、先证据核验绝不编造、提词器可用口播稿与 OpenFilm 交付、经验库必须经人工确认才写回。
- **原生复用 DeepSeek Harness 模型推理**：太阳鸟后端的结构化分析任务（账号诊断、爆款拆解、观点雷达）通过本地令牌桥接通道（`SUNBIRD_DSH_URL` / `SUNBIRD_DSH_TOKEN`）直接调用 DeepSeek Harness 当前选中的模型，无需重复配置模型密钥。
- **太阳鸟抖音工作台 UI（`integrations/sunbird`）**：
  - **对标内容库与工作台内播原作品**：采集抖音对标账号与作品、分页浏览与爆款拆解，并支持缓存与 `HTTP 206` 分片流式直接在工作台内播放原视频。
  - **账号诊断**：确定性汇总播放、2 秒跳出、5 秒完播、完整完播、均播时长与互动指标，对自有账号与对标账号生成四层结构化诊断报告并持久化入库。
  - **双源数据中心**：统一整合抖音同步作品与多平台发布记录，提供 KPI 看板、粉丝数校准、行内编辑与 CSV 导出。
  - **Vibe-Motion 动画素材库**：1:1 复刻 8 套参数化动效模板（`ruler-progress`、`light-spotlight`、`fisheye-focus`、`claude-typer`、`vinyl-player`、`candlestick-kline`、`wechat-chat`、`chladni-cosmic`）及自定义 `window.film` HTML，可一键导出至 OpenFilm 工程 `pages/` 目录。
  - **内置一键口播粗剪与 OpenFilm Studio 联动**：`rough_cut` 一步完成无损视频拷贝、高通 + 去爆音 + RNNoise/FFT 降噪、`-14 LUFS` 响度标准化、非破坏性 `#t=in,out` 自动去气口、本地 `faster-whisper` 字幕打轴（VTT/SRT + 可编辑 `pages/captions.html`）、跳剪微推镜与 Vibe-Motion 动画叠层，并支持 `openfilm look` 画面/响度质检、Studio 精修与 MP4 成片同步。
  - **多平台发布中心**：支持抖音、视频号、小红书、B 站、快手、百家号多账号管理与自定义横/竖封面发布流程。

## 页面预览

### 对标雷达与创作者情报库

<img src="integrations/sunbird/media/show/benchmark-intelligence.png" alt="对标雷达与创作者情报库" width="900" />

### 账号流量诊断

<img src="integrations/sunbird/media/show/account-diagnosis.png" alt="账号流量诊断" width="900" />

### Vibe-Motion 动画素材库

<img src="integrations/sunbird/media/show/motion-library.png" alt="Vibe-Motion 动画素材库" width="900" />

### 双源数据中心

<img src="integrations/sunbird/media/show/data-center.png" alt="双源数据中心" width="900" />

### 多平台发布中心

<img src="integrations/sunbird/media/show/publish-center.png" alt="多平台发布中心" width="900" />

## 快速开始

### 环境要求

- Node.js `>= 24.9.0`（或 Node 22+ 搭配 `pnpm`）
- Python `>= 3.11`
- 可选：本机安装 [OpenFilm](https://github.com/newopenapi/openfilm) CLI 以支持自动化渲染

### 从源码安装并运行

```sh
git clone https://github.com/niupTang/deepseeek-douyin.git
cd deepseeek-douyin
pnpm install
pnpm run setup:super-agent
pnpm run dev:super-agent -- --no-open
```

`pnpm run setup:super-agent` 会自动在 `integrations/sunbird/.venv` 创建 Python 虚拟环境、安装前端依赖、下载 Playwright Chromium，并在 `integrations/sunbird/.openfilm-cli` 自动安装 OpenFilm CLI。

`pnpm run dev:super-agent` 会在同一生命周期内拉起 DeepSeek Harness Web 服务（`http://127.0.0.1:3080`）、太阳鸟后端（`http://127.0.0.1:5409`）与太阳鸟前端（`http://127.0.0.1:5173`）。所有本地可变数据（SQLite 数据库、账号登录态与视频缓存）统一存放在 `~/.sunbird-super-agent`，不会污染代码仓库。

### 构建与打包桌面端

```sh
pnpm run build:desktop
pnpm run package:desktop:mac:arm64:unsigned
```

## Agent 工具面一览

| 工具名 | 能力说明 |
| --- | --- |
| `sunbird_search_context` | 一次性聚合检索四类输入（A 想法池、B 对标爆款、C 历史作品/素材/剪辑问题、D 个人风格规则） |
| `sunbird_diagnose_account` | 列出自有/对标账号、提取结构化表现事实、执行并持久化账号诊断报告 |
| `sunbird_benchmark` | 采集抖音对标账号、分页查看作品、执行爆款拆解与观点雷达 |
| `sunbird_idea_and_profile` | 记录/浏览灵感池，维护个人定位、口吻、拍摄规范与剪辑避坑规则 |
| `sunbird_project` | 创建、列表查询与查看单 `project_id` 贯穿的口播创作项目 |
| `sunbird_add_evidence` | 绑定真实案例、本地素材、视频片段或外部事实，标注核验状态与兜底方案 |
| `sunbird_save_draft` | 保存带版本管理的提词器口播稿（`script`）与拍剪方案（`shoot_edit_plan`） |
| `sunbird_motion_library` | 检索、创建并导出 Vibe-Motion 动画素材到 OpenFilm `pages/` 目录 |
| `sunbird_openfilm` | 一键口播粗剪（降噪、去气口、Whisper 字幕、Vibe-Motion 动画组装 `film.html`）、`openfilm look` 质检、拉起 Studio 与渲染同步成片 |
| `sunbird_feedback_loop` | 绑定发布数据、记录三行复盘、提交规则提案并在用户确认后写回风格库 |
| `sunbird_publish_video` | *（默认关闭）* 经用户明确确认后，通过已配置平台账号发布视频 |

## 仓库目录结构

| 目录 | 说明 |
| --- | --- |
| `packages/experimental/sunbird-workbench/` | DeepSeek Harness 抖音插件（11 个工具 + DSH 推理桥接 + 内置 SOP Skill） |
| `packages/client/ui-sunbird-workbench/` | Harness Web/Desktop 内嵌太阳鸟工作台面板 |
| `integrations/sunbird/` | 太阳鸟抖音后端（34 个 MCP 工具）、Vue3 工作台前端与 Playwright 发布器 |
| `.agents/skills/sunbird-koubo-agent/` | 口播创作闭环与账号诊断 SOP Skill |
| `apps/` | DeepSeek Harness CLI、Web 与 Electron 桌面端壳子 |
| `scripts/setup-super-agent.ts` | 一键初始化太阳鸟 Python / Playwright / 前端运行时 |

## 作者与交流

本项目由 **太阳鸟** 构建与维护 — GitHub：[@niupTang](https://github.com/niupTang)。

如果你对 AI 口播智能体、DeepSeek Harness 插件开发、抖音内容工作流或 OpenFilm 自动化剪辑感兴趣，欢迎关注太阳鸟公众号或添加个人微信交流：

<table>
  <tr>
    <td align="center">
      <img src="integrations/sunbird/media/mp.jpg" width="200" alt="太阳鸟公众号" />
      <br />
      <strong>太阳鸟公众号</strong>
      <br />
      获取 AI 自媒体自动化运营实战案例
    </td>
    <td align="center">
      <img src="integrations/sunbird/media/QR.png" width="200" alt="太阳鸟个人微信" />
      <br />
      <strong>太阳鸟个人微信</strong>
      <br />
      交流 AI 内容生产与插件实践
    </td>
  </tr>
</table>

## 安全与参与贡献

- 在启用自动发布或在生产账号上运行 Agent 指令前，请先阅读[安全说明](SAFETY.zh.md)。
- 开发规范与协作方式见[参与贡献](CONTRIBUTING.zh.md)。
- 关于 DeepSeek Harness 商标与品牌使用规范，请遵循[品牌使用指南](BRAND_GUIDELINES.zh.md)。

## 许可证与致谢

- 底层 DeepSeek Harness 框架遵循 [MIT 许可证](LICENSE)，第三方依赖声明见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
- `integrations/sunbird/` 下的太阳鸟抖音集成模块遵循 [integrations/sunbird/LICENSE](integrations/sunbird/LICENSE) 中的许可条款（详见 `integrations/sunbird/README.md`）。
