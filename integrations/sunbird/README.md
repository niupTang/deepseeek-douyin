# Sunbird 抖音插件与口播工作台（DeepSeek Harness 集成运行时）

`integrations/sunbird` 是 **Sunbird Douyin Agent** 的本地抖音业务引擎与可视化工作台，作为 **DeepSeek Harness** 插件 `@deepseek-ai/dsh-sunbird-workbench` 的托管运行时运行。

它将抖音对标采集、工作台内播原作品、账号四层诊断、双源数据中心、Vibe-Motion 动画素材库、OpenFilm 剪辑成片联动、多平台发布以及完整的 **A → L 口播创作闭环** 封装为 **34 个 MCP 工具** 与现代化 Vue3 工作台，并由 DeepSeek Harness 统一提供模型推理与对话编排。

> 数据只是参考。真正有价值的，是从对标和历史复盘里提炼自己的真实观点与个人风格，再用工作流稳定产成下一条更好的口播作品。

<img src="media/show/content-growth-console.png" alt="Sunbird 抖音插件工作台" width="800" />

## 目录

- [与 DeepSeek Harness 的协作方式](#与-deepseek-harness-的协作方式)
- [核心功能模块](#核心功能模块)
- [34 个 MCP 工具与口播闭环](#34-个-mcp-工具与口播闭环)
- [支持的发布平台](#支持的发布平台)
- [安装与启动](#安装与启动)
- [运行数据目录](#运行数据目录)
- [目录结构](#目录结构)
- [交流与支持](#交流与支持)
- [许可证](#许可证)

## 与 DeepSeek Harness 的协作方式

1. **统一生命周期托管**：在根目录运行 `pnpm run dev:super-agent` 后，DeepSeek Harness 插件 `@deepseek-ai/dsh-sunbird-workbench` 自动启动并托管 `sau_backend.py`（`127.0.0.1:5409`）与 `sau_frontend`（`127.0.0.1:5173`）。
2. **原生复用 DSH 推理通道**：账号诊断、爆款拆解、观点雷达等结构化 LLM 调用通过 `backend_app/agent/dsh.py` 走本地桥接通道（`SUNBIRD_DSH_URL` / `SUNBIRD_DSH_TOKEN`），直接复用 DeepSeek Harness 当前选中的模型，不再需要单独维护模型配置页。
3. **宿主安全桥接**：DeepSeek Harness 通过本地进程令牌 `X-Sunbird-Host-Token` 调用 `/mcp` 与 `/mcp/invoke` 接口，完成工具调度与数据读写。
4. **配套内置 SOP Skill**：`@deepseek-ai/dsh-sunbird-workbench` 自动向宿主注册 `sunbird-koubo-agent` 技能（同步位于仓库 `.agents/skills/sunbird-koubo-agent/SKILL.md`），规范 Agent 执行「先检索 → 单 `project_id` → 证据核验 → 提词器正文 → OpenFilm 交付 → 人工确认进化规则」。

## 页面预览

<img src="media/show/benchmark-intelligence.png" alt="对标雷达" width="800" />
<img src="media/show/account-diagnosis.png" alt="账号流量诊断" width="800" />
<img src="media/show/motion-library.png" alt="Vibe-Motion 动画素材库" width="800" />
<img src="media/show/data-center.png" alt="双源数据中心" width="800" />
<img src="media/show/publish-center.png" alt="多平台发布中心" width="800" />

## 核心功能模块

| 模块 | 能力说明 |
| --- | --- |
| 对标内容库 | 采集抖音对标账号与近期作品、分页检索、爆款结构拆解、观点雷达，以及缓存 + `HTTP 206` 工作台内播原作品 |
| 账号诊断 | 确定性计算播放、2 秒跳出、5 秒完播、完整完播、均播时长与互动指标，对自有/对标账号生成四层诊断报告并入库 |
| 数据中心 | 双源统一视图（抖音同步作品 + 多平台发布记录），含 KPI 看板、Top 排行、粉丝数校准、行内编辑与 CSV 导出 |
| 素材资产 & 动画库 | 本地文件素材管理 + 1:1 复刻 Vibe-Motion 8 套参数化动效模板（含 WebGL 鱼眼、3D 进度尺、Claude 打字机、K 线、微信对话等）与自定义 `window.film` HTML，可一键导出至 OpenFilm |
| 剪辑成片 & OpenFilm | 导出提词器/拍摄清单/剪辑简报交接包，初始化并打开本机 OpenFilm Studio，渲染 MP4 并同步回「剪辑成片」 |
| 发布中心 | 2 栏工作室 + 9:16 手机预览，支持多账号单次/批量/定时发布及抖音横/竖封面规范校验 |
| A → L 创作闭环底座 | 想法池、个人风格经验库、四源聚合检索、单项目生命周期、证据核验、版本化口播稿/拍剪方案与人工确认规则进化 |

工作台的抖音投稿仅发送到抖音，作品地理位置留空。自定义抖音封面通过编辑器的“上传封面”控件选取文件，需要横封面时会先为原图补边生成 4:3 横图再上传原始竖图；封面处理或保存失败会终止本次投稿并保留失败原因。

## 37 个 MCP 工具与口播闭环

后端通过 `backend_app/modules/mcp_server/` 暴露 37 个标准 MCP 工具（支持 HTTP `/mcp`、`/mcp/invoke` 与直连 SQLite 的 `scripts/mcp_stdio_server.py`），在 DeepSeek Harness 中被高内聚封装为 `sunbird_*` 系列工具：

- **四源检索与个人风格**：`search_creation_context`、`capture_idea`、`list_ideas`、`get_creator_profile`、`upsert_creator_rule`
- **对标研究与账号诊断**：`collect_douyin_account`、`list_benchmark_videos`、`analyze_benchmark_video`、`run_idea_radar`、`list_diagnosis_accounts`、`get_account_diagnosis_facts`、`run_account_diagnosis`
- **选题立项与落稿**：`create_creation_project`、`list_creation_projects`、`get_creation_project`、`add_project_evidence`、`save_script_version`、`save_shoot_edit_plan`
- **Vibe-Motion 动画与一键口播剪辑 / OpenFilm 交付**：`motion_list_assets`、`motion_create_asset`、`motion_export_openfilm_page`、`openfilm_rough_cut_project`、`openfilm_inspect_project`、`openfilm_transcribe_video`、`export_production_handoff`、`openfilm_list_recent`、`openfilm_init_project`、`openfilm_open_project`、`openfilm_render_and_sync`、`get_project_deliveries`
- **复盘与发布**：`bind_published_work`、`record_project_feedback`、`propose_rule_updates`、`apply_rule_updates`、`review_published_content`、`publish_video`（及兼容旧版 `generate_my_script`）

## 支持的发布平台

- [x] 抖音
- [x] 视频号
- [x] Bilibili
- [x] 小红书
- [x] 快手
- [x] 百家号
- [x] TikTok

不同平台的自动化稳定性会受登录方式、页面改版及风控策略影响，建议先使用测试账号验证流程。

## 安装与启动

### 方式一：通过 DeepSeek Harness 联合启动（推荐）

在仓库根目录执行：

```sh
git clone https://github.com/niupTang/deepseeek-douyin.git
cd deepseeek-douyin
pnpm install
pnpm run setup:super-agent
pnpm run dev:super-agent -- --no-open
```

### 方式二：单独调试太阳鸟后端 / 前端

```sh
cd integrations/sunbird

# 启动后端（默认 http://127.0.0.1:5409，自动优先使用 ~/.sunbird-super-agent）
.venv/bin/python sau_backend.py

# 启动前端（默认 http://127.0.0.1:5173）
cd sau_frontend && npm run dev
```

运行测试：

```sh
cd integrations/sunbird
.venv/bin/python -m unittest discover -s tests -p "test_*.py"
```

## 运行数据目录

- **数据隔离**：未显式传入 `SAU_BASE_DIR` 且本机存在 `~/.sunbird-super-agent` 时，`conf.py` 默认将数据库、Cookie 与缓存视频读写到 `~/.sunbird-super-agent`，避免与仓库内空库混淆。
- **敏感文件忽略**：本地配置文件 `conf.py`、数据库、Cookie 与运行日志均已加入 `.gitignore`，不会提交到 Git。

## 目录结构

```text
integrations/sunbird/
├── backend_app/
│   ├── agent/               # DSH 本地推理桥接（dsh.py）与结构化执行器
│   ├── licensing/           # 云端授权激活、自动续期与 7 天离线宽限
│   └── modules/             # benchmark / account_diagnosis / creator_loop / materials / mcp_server / auth 等业务模块
├── sau_frontend/src/        # Vue3 + Vite 太阳鸟工作台前端
├── uploader/                # 多平台 Playwright 上传器
├── scripts/                 # MCP stdio 入口、风格初始化与成片同步脚本
├── tests/                   # unittest 测试套件
├── conf.example.py          # 本地配置模板
└── sau_backend.py           # Flask 后端入口与路由装配
```

## 交流与支持

如果你对 AI 口播智能体、DeepSeek Harness 插件开发、对标拆解和短视频工作流感兴趣，欢迎关注太阳鸟公众号或添加个人微信交流。

<table>
  <tr>
    <td align="center">
      <img src="media/mp.jpg" width="200" alt="太阳鸟公众号" />
      <br />
      <strong>太阳鸟公众号</strong>
      <br />
      获取 AI 自媒体自动化运营案例
    </td>
    <td align="center">
      <img src="media/QR.png" width="200" alt="太阳鸟个人微信" />
      <br />
      <strong>太阳鸟个人微信</strong>
      <br />
      交流 AI 内容生产和自动化发布
    </td>
  </tr>
</table>

## 许可证

本模块采用 [NC 非商业许可协议](LICENSE)。非商业用途可学习、研究、修改和分发；任何商业化部署、商业服务、销售或再授权均需事先获得作者书面商业授权。
