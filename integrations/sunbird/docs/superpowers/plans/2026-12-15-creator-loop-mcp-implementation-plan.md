# 太阳鸟创作闭环（MCP 底座优先）工程实现方案

**版本**：V1.0 · 2026-12-15
**目标仓库**：`WeChatProjects/DeepSeek/integrations/sunbird`
**核心原则**：Sunbird 作为**数据底座 + 标准 MCP Server + 轻量可视化工作台**；AI 创作推理（`E`）主要由外部 Agent（Codex / DSH / Antigravity 等）通过 MCP 驱动，Web 端共用同一套 SQLite 与服务层；**拍摄与剪辑（`J`）在外部完成**，不在 Sunbird 内做剪辑器。

---

## 1. 架构总览与闭环映射

```mermaid
flowchart TD
    A["A. 你的想法和观点<br/>creator_ideas"] --> E
    B["B. 对标爆款数据<br/>benchmark + idea_radar (已有)"] --> E
    C["C. 你的历史作品与素材<br/>own_content_review + materials + video_projects (已有)"] --> E
    D["D. 个人风格与创作经验<br/>creator_profile_rules"] --> E

    E["E. AI 创作助手<br/>Codex / Agent (主) + Sunbird Web (辅)<br/>通过标准 Sunbird MCP 读写同一底座"]

    E --> F["F. 确定下一条选题<br/>creation_projects"]
    F --> G["G. 寻找真实案例和证据<br/>creation_evidences"]
    G --> H["H. 生成符合你风格的口播稿<br/>creation_artifacts (script)"]
    H --> I["I. 生成拍摄与剪辑方案<br/>creation_artifacts (shoot_edit_plan) + 导出交接包"]
    I --> J["J. 外部拍摄与剪辑<br/>真人拍摄 + Codex/外部剪辑 -> sync_codex_video.py"]
    J --> K["K. 发布后的真实反馈<br/>creation_feedbacks + own_content_review 指标"]
    K --> L["L. 提炼并确认经验更新<br/>propose -> approve"]
    L --> D
```

### 为什么以 MCP 为主、Web 为辅？
1. **AI 推理放调用侧（Codex / Agent），底座只管事实与状态**：不在 Sunbird 后端维护复杂的多轮对话状态机，直接让 Codex 等强模型通过 MCP 调取 `A/B/C/D` 真实数据、分步落盘 `F→G→H→I`、复盘后提交 `L` 规则提案。
2. **双端共用单一数据源（SSOT）**：所有数据统一落在 `db/database.db`（由 `backend_app/modules/creator_loop/` 管理），成片文件沿用 `~/.sunbird-super-agent/codex-video-projects/<project_id>/`，两边用同一个 `project_id` 串起来。
3. **Web 端极简定位**：只负责 **看进度、复制/手机提词、核对证据与拍剪清单、审批 `L→D` 经验更新、看外部同步回来的成片**。

---

## 2. 现有代码复用清单

| 现有模块/文件 | 复用方式 |
|---|---|
| `backend_app/common/database.py` | 复用 `connect(db_path)` 与 SQLite WAL 初始化规范 |
| `backend_app/modules/benchmark/repository.py` | 只读查询 `douyin_benchmark_accounts` / `douyin_benchmark_videos` / `douyin_benchmark_video_analysis` / `douyin_benchmark_video_transcripts` |
| `backend_app/modules/idea_radar/repository.py` | 只读复用 `cleaned_transcript`、`segments`、`radar_json` |
| `backend_app/modules/own_content_review/repository.py` | 只读查询 `douyin_own_videos` 与 `douyin_own_video_metrics`，供 `C` 输入与 `K` 绑定发布指标 |
| `backend_app/modules/materials/repository.py` | 只读查询 `file_records` 本地素材，供 `G` 证据检索 |
| `backend_app/modules/codex_video_projects/store.py` | 按 `project_id` 读取已同步的成片版本、字幕及 `issues`，供 `C`（历史避坑）与 `K`（本条成片审片问题） |
| `backend_app/modules/mcp_server/` | 扩展现有 `tools.py`、`handlers.py`、`routes.py`，补充标准 MCP JSON-RPC 2.0 协议层 |
| `scripts/sync_codex_video.py` | 保持不变，外部剪完后用同一个 `project_id` 同步成片回 `/video-projects` |

---

## 3. 新增后端模块与目录结构

```text
backend_app/modules/
├── creator_loop/                     # 新增：A–L 创作闭环核心领域层
│   ├── __init__.py
│   ├── repository.py                 # 6 张表 DDL、CRUD、乐观锁版本控制
│   ├── context_service.py            # A+B+C+D 聚合检索（给 MCP/Web 提供统一上下文）
│   ├── handoff_service.py            # I -> J 外部拍剪交接包生成（JSON/MD/提词纯文本）
│   ├── feedback_service.py           # K -> L 绑定发布数据、聚合剪辑问题、经验提案审批写回 D
│   └── routes.py                     # HTTP Blueprint（供前端与内部调用）
└── mcp_server/                       # 扩展：标准 MCP 协议 + 创作闭环工具集
    ├── jsonrpc.py                    # 新增：标准 MCP JSON-RPC 2.0 调度（initialize / tools/list / tools/call）
    ├── tools.py                      # 扩展：在原 7 个工具基础上新增 16 个创作闭环工具
    ├── handlers.py                   # 扩展：接线 creator_loop 服务
    └── routes.py                     # 扩展：新增 POST /mcp（Streamable HTTP），兼容旧 /mcp/tools & /mcp/invoke

scripts/
└── mcp_stdio_server.py               # 新增：标准 stdio MCP 入口（供 Codex / DSH / Antigravity 直接挂载）
```

---

## 4. 数据库 Schema 设计（SQLite `db/database.db`）

全部表在 `creator_loop/repository.py` 的 `ensure_tables(db_path)` 中幂等创建，并在 `sau_backend.py` 启动时调用。

### 4.1 `creator_ideas`（A：想法与观点池）
```sql
CREATE TABLE IF NOT EXISTS creator_ideas (
    id TEXT PRIMARY KEY,                          -- 例如 idea_20261215_a1b2c3
    title TEXT NOT NULL DEFAULT '',
    raw_input TEXT NOT NULL,                      -- 用户原话（不可篡改）
    user_claim TEXT NOT NULL DEFAULT '',          -- 提炼但保留用户原意的判断
    source_type TEXT NOT NULL DEFAULT 'note',     -- note | link | video | benchmark_video | idea_radar
    source_ref TEXT NOT NULL DEFAULT '',          -- URL / 本地路径 / video_id
    attachments_json TEXT NOT NULL DEFAULT '[]',  -- [{ "path": "...", "label": "A_图纸", "note": "..." }]
    status TEXT NOT NULL DEFAULT 'inbox',         -- inbox | selected | archived
    created_by TEXT NOT NULL DEFAULT 'mcp',       -- mcp | web
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### 4.2 `creator_profile_rules`（D：个人风格与创作经验库，L 写回目标）
```sql
CREATE TABLE IF NOT EXISTS creator_profile_rules (
    id TEXT PRIMARY KEY,                          -- 例如 rule_opening_no_macro_lecture
    category TEXT NOT NULL,                       -- positioning | voice_style | opening_rule | structure_rule | shooting_rule | editing_pitfall | taboo
    title TEXT NOT NULL,
    rule_text TEXT NOT NULL,                      -- 具体可执行规则
    examples_json TEXT NOT NULL DEFAULT '[]',     -- 正反例 [{ "good": "...", "bad": "..." }]
    scope TEXT NOT NULL DEFAULT 'global',         -- global | topic:<tag>
    confidence TEXT NOT NULL DEFAULT 'confirmed', -- confirmed（长期默认生效）| experimental（待验证假设）
    source_feedback_id TEXT NOT NULL DEFAULT '',  -- 溯源：来自哪次 K/L 复盘
    version INTEGER NOT NULL DEFAULT 1,
    active INTEGER NOT NULL DEFAULT 1,            -- 1 生效 / 0 停用
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### 4.3 `creation_projects`（F→K 统一项目主表，与 `codex_video_projects` 共用 `project_id`）
```sql
CREATE TABLE IF NOT EXISTS creation_projects (
    project_id TEXT PRIMARY KEY,                  -- 小写字母/数字/-/_，与 codex_video_projects.store.IDENTIFIER 一致
    idea_id TEXT NOT NULL DEFAULT '',
    title TEXT NOT NULL,
    audience_problem TEXT NOT NULL DEFAULT '',    -- 一条视频只解决一个观众问题
    user_claim TEXT NOT NULL DEFAULT '',          -- 用户原始判断（原样保留）
    selected_angle TEXT NOT NULL DEFAULT '',      -- AI 选定或用户确认的切入角度
    hypothesis TEXT NOT NULL DEFAULT '',          -- 本条只验证的一件事
    stage TEXT NOT NULL DEFAULT 'topic',          -- topic | evidence | script | plan | producing | published | reviewed | dropped
    drop_reason TEXT NOT NULL DEFAULT '',         -- 未发布原因：观点不成立 | 缺素材 | 表达不满意 | 时机已过 | 其他
    current_script_version INTEGER NOT NULL DEFAULT 0,
    current_plan_version INTEGER NOT NULL DEFAULT 0,
    own_video_id TEXT NOT NULL DEFAULT '',        -- 发布后绑定 douyin_own_videos.id
    created_by TEXT NOT NULL DEFAULT 'mcp',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);
```

### 4.4 `creation_evidences`（G：真实案例与证据）
```sql
CREATE TABLE IF NOT EXISTS creation_evidences (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    source_type TEXT NOT NULL,                    -- own_experience | own_material | own_video | benchmark_video | benchmark_transcript | external_fact
    source_ref_id TEXT NOT NULL DEFAULT '',       -- video_id / file_record id / URL
    author_or_origin TEXT NOT NULL DEFAULT '',    -- 明确标注是“本人”还是“对标作者XX”，严禁混淆
    claim_supported TEXT NOT NULL,                -- 用来撑住哪句判断
    excerpt TEXT NOT NULL DEFAULT '',             -- 原文片段或事实摘要
    timecode TEXT NOT NULL DEFAULT '',            -- 可空
    asset_path TEXT NOT NULL DEFAULT '',          -- 本地实物/录屏路径
    verification_status TEXT NOT NULL DEFAULT 'unverified', -- verified | unverified | missing
    fallback_action TEXT NOT NULL DEFAULT '',     -- 缺证据时的替代拍法（如“回真人口播，不展示模拟金额”）
    used_in_segment_id TEXT NOT NULL DEFAULT '',  -- 关联口播意群段 ID
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES creation_projects(project_id) ON DELETE CASCADE
);
```

### 4.5 `creation_artifacts`（H 口播稿 & I 拍剪方案，不可变版本快照）
```sql
CREATE TABLE IF NOT EXISTS creation_artifacts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id TEXT NOT NULL,
    artifact_type TEXT NOT NULL,                  -- script | shoot_edit_plan
    version_no INTEGER NOT NULL,
    base_version INTEGER NOT NULL DEFAULT 0,      -- 乐观锁基准版本
    is_conflict_branch INTEGER NOT NULL DEFAULT 0,-- 并发冲突时保留为分支而非覆盖
    full_text TEXT NOT NULL DEFAULT '',           -- artifact_type='script' 时为纯口播正文（无时间码/舞台说明）
    structured_json TEXT NOT NULL,                -- 下方定义严格 JSON 结构
    applied_rule_ids_json TEXT NOT NULL DEFAULT '[]',
    applied_evidence_ids_json TEXT NOT NULL DEFAULT '[]',
    change_note TEXT NOT NULL DEFAULT '',
    created_by TEXT NOT NULL DEFAULT 'mcp',
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(project_id, artifact_type, version_no),
    FOREIGN KEY (project_id) REFERENCES creation_projects(project_id) ON DELETE CASCADE
);
```

**`structured_json` 契约**：
- **`artifact_type = "script"`**：
  ```json
  {
    "segments": [
      {
        "id": "seg_01",
        "purpose": "hook",
        "text": "这两个厂房模型，你敢拿哪一个去报价？",
        "locked": false,
        "evidence_ids": ["ev_01"],
        "estimated_sec": 5
      }
    ],
    "estimated_total_sec": 53,
    "missing_facts": ["尚未核验原图纸具体柱子尺寸，第 3 段使用真人提问版本"]
  }
  ```
- **`artifact_type = "shoot_edit_plan"`**：
  ```json
  {
    "shooting_groups": [
      {
        "group": "真人口播（一次录完）",
        "segment_ids": ["seg_01", "seg_02", "seg_03", "seg_04", "seg_05"],
        "status": "todo"
      },
      {
        "group": "模型转动录屏",
        "items": [
          { "label": "A_图纸", "required": true, "asset_path": "" },
          { "label": "B_随机", "required": true, "asset_path": "" }
        ],
        "status": "todo"
      }
    ],
    "segment_shots": [
      {
        "segment_id": "seg_01",
        "visual_mode": "evidence",
        "instruction": "双画面同角度展示 A/B 模型，先不给答案",
        "asset_labels": ["A_图纸", "B_随机"],
        "fallback": "无"
      }
    ],
    "cover_spec": {
      "headline": "这两个模型，你敢用哪个报价？",
      "layout": "人物占半幅，另一半留给 A/B 模型"
    },
    "preflight_checks": [
      { "rule_id": "rule_ab_order", "check": "核对 A_图纸 与 B_随机 顺序未颠倒" },
      { "rule_id": "rule_no_fake_hook", "check": "结尾完整收尾，不加无意义下集预告" }
    ],
    "forbidden_items": ["禁止使用模拟报价数字", "禁止把对标作者经历写成太阳鸟亲历"]
  }
  ```

### 4.6 `creation_feedbacks`（K：真实反馈 & L：经验更新提案）
```sql
CREATE TABLE IF NOT EXISTS creation_feedbacks (
    id TEXT PRIMARY KEY,
    project_id TEXT NOT NULL,
    publish_status TEXT NOT NULL DEFAULT 'unpublished', -- unpublished | published_no_metrics | published
    unpublish_reason TEXT NOT NULL DEFAULT '',
    own_video_id TEXT NOT NULL DEFAULT '',
    metrics_snapshot_json TEXT NOT NULL DEFAULT '{}',   -- { "window": "48h", "play_count": ..., "like_count": ..., "completion_rate": ..., "comment_count": ... }
    audience_comments_json TEXT NOT NULL DEFAULT '[]',  -- [{ "text": "...", "tag": "question|objection|praise" }]
    editing_issues_json TEXT NOT NULL DEFAULT '[]',     -- 从 codex_video_projects 同步的剪辑问题
    keep_next TEXT NOT NULL DEFAULT '',                 -- 复盘三行：下次保留什么
    change_next TEXT NOT NULL DEFAULT '',               -- 复盘三行：下次改掉什么
    experiment_next TEXT NOT NULL DEFAULT '',           -- 复盘三行：下一条只试什么
    proposed_rule_updates_json TEXT NOT NULL DEFAULT '[]', -- [{ "proposal_id": "...", "action": "create|update|disable", "rule": {...}, "reason": "...", "status": "pending|approved|rejected" }]
    created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (project_id) REFERENCES creation_projects(project_id) ON DELETE CASCADE
);
```

---

## 5. MCP 工具目录（核心能力层）

在现有 7 个采集/拆解/发布工具基础上，新增 **16 个原子 MCP 工具**，覆盖整条 `A–L` 闭环。

### 5.1 输入层（A / B / C / D）
| 工具名 | 作用 | 关键入参 | 返回值 |
|---|---|---|---|
| `capture_idea` | 写入一条想法/观点/素材/参考链接（A） | `raw_input`, `title?`, `user_claim?`, `source_type?`, `source_ref?`, `attachments?` | `idea` 对象 |
| `list_ideas` | 读取想法池（A） | `status?` (`inbox\|selected\|archived`), `limit?` | `{ items }` |
| `get_creator_profile` | 读取当前生效的个人风格与创作经验（D） | `category?`, `include_experimental?` | `{ rules, grouped_by_category }` |
| `upsert_creator_rule` | 手工新建/修改/停用单条个人规则（D） | `id?`, `category`, `title`, `rule_text`, `examples?`, `confidence?`, `active?` | `rule` 对象 |
| `search_creation_context` | **核心聚合检索**：一次把 `A+B+C+D` 喂给 AI | `query`, `idea_id?`, `benchmark_video_ids?`, `limit_per_source?` | `{ idea, profile_rules, benchmark_hits, own_videos, local_materials, recent_editing_issues }` |

### 5.2 选题与证据（F / G）
| 工具名 | 作用 | 关键入参 | 返回值 |
|---|---|---|---|
| `create_creation_project` | 确定下一条选题并立项（F） | `title`, `audience_problem`, `user_claim?`, `selected_angle?`, `hypothesis?`, `idea_id?`, `project_id?` | `project`（含稳定 `project_id`） |
| `list_creation_projects` | 列出创作项目及当前阶段 | `stage?`, `limit?` | `{ items }` |
| `get_creation_project` | 获取单个项目的全量状态（含当前稿、拍剪方案、证据、成片、复盘） | `project_id`, `include_history?` | 完整项目视图 |
| `add_project_evidence` | 为项目绑定案例/素材/对标依据并标记核验状态（G） | `project_id`, `source_type`, `claim_supported`, `author_or_origin`, `excerpt?`, `source_ref_id?`, `timecode?`, `asset_path?`, `verification_status`, `fallback_action?` | `evidence` 对象 |

### 5.3 口播稿与拍剪方案（H / I）
| 工具名 | 作用 | 关键入参 | 返回值 |
|---|---|---|---|
| `save_script_version` | 保存符合个人风格的口播稿新版本（H） | `project_id`, `full_text`, `segments`, `base_version?`, `applied_rule_ids?`, `applied_evidence_ids?`, `missing_facts?`, `change_note?` | `{ version_no, conflict, artifact }`（自动校验 `full_text` 无时间码/舞台说明） |
| `save_shoot_edit_plan` | 保存拍摄与剪辑方案（I） | `project_id`, `plan`（匹配 `shoot_edit_plan` schema）, `base_version?`, `change_note?` | `{ version_no, conflict, artifact }` |
| `export_production_handoff` | 导出 `I → J` 外部拍摄与剪辑交接包 | `project_id`, `output_dir?` | 生成并返回 `teleprompter.txt`、`shoot-list.md`、`editing-brief.json` 路径及内容 |

### 5.4 外部拍剪回流、反馈与经验进化（J / K / L → D）
| 工具名 | 作用 | 关键入参 | 返回值 |
|---|---|---|---|
| `get_project_deliveries` | 按 `project_id` 读取外部剪辑同步回来的成片、字幕与剪辑 `issues`（J） | `project_id` | `{ versions, open_issues, resolved_issues }` |
| `bind_published_work` | 绑定发布后的真实作品或标记未发布原因（K） | `project_id`, `publish_status`, `own_video_id?`, `unpublish_reason?`, `manual_metrics?` | 更新后的 `project` 与 `metrics_snapshot` |
| `record_project_feedback` | 记录真实反馈、评论提问与三行复盘（K） | `project_id`, `audience_comments?`, `keep_next`, `change_next`, `experiment_next`, `auto_attach_editing_issues?` | `feedback` 对象 |
| `propose_rule_updates` | 提交经验库更新提案（L，默认 `pending`，不自动篡改长期偏好） | `feedback_id`, `proposals`（`[{ action, rule, reason }]`） | 更新后的 `proposals` 列表 |
| `apply_rule_updates` | 确认并应用经验更新提案，写回 `creator_profile_rules`（L → D） | `feedback_id`, `decisions`（`[{ proposal_id, decision: "approved"|"rejected" }]`） | `{ applied_rules, rejected_ids }` |

> **保留原有 7 个工具兼容**：`collect_douyin_account`、`list_benchmark_videos`、`analyze_benchmark_video`、`run_idea_radar`、`generate_my_script`（保留兼容）、`review_published_content`、`publish_video`。

---

## 6. 标准 MCP 协议接入设计（让 Codex / DSH / Antigravity 原生挂载）

现有 `backend_app/modules/mcp_server/routes.py` 只暴露了私有 REST 端点（`GET /mcp/tools` + `POST /mcp/invoke`），需要补齐标准 **MCP JSON-RPC 2.0**：

1. **协议层 `backend_app/modules/mcp_server/jsonrpc.py`**：
   - 处理 `initialize`（返回 `protocolVersion: "2025-03-26"` 与 `capabilities.tools`）
   - 处理 `notifications/initialized`、`ping`
   - 处理 `tools/list`（将 `TOOL_DEFINITIONS` 中的 `input_schema` 映射为标准 MCP `inputSchema`）
   - 处理 `tools/call`（调用现有 `handlers[name](arguments)`，将结果封装为标准 `content: [{ type: "text", text: json.dumps(...) }]`，错误返回 `isError: true`）
2. **HTTP 传输（Streamable HTTP）**：
   - 在 `routes.py` 新增 `POST /mcp`，直接交给 `jsonrpc.handle_message()`；保留旧 `/mcp/tools` 与 `/mcp/invoke` 不破坏 `sunbird-mcp` CLI。
3. **Stdio 传输（`scripts/mcp_stdio_server.py`）**：
   - 读 stdin 每行 JSON-RPC → 优先转发到本机 `http://127.0.0.1:5409/mcp`（若 Sunbird 后端运行中）；若未启动后端，支持 `--direct-db` 模式直接加载 `creator_loop` + 只读查 `db/database.db`，确保**不开桌面端也能在 Codex 里用完整创作闭环**。
   - Codex 配置示例（`~/.codex/config.toml`）：
     ```toml
     [mcp_servers.sunbird]
     command = "/Users/taiyangniao/WeChatProjects/DeepSeek/integrations/sunbird/.venv/bin/python"
     args = ["/Users/taiyangniao/WeChatProjects/DeepSeek/integrations/sunbird/scripts/mcp_stdio_server.py", "--direct-db"]
     ```

---

## 7. `I → J` 外部拍摄与剪辑交接协议

调用 `export_production_handoff(project_id, output_dir)` 时，在目标目录（默认 `~/.sunbird-super-agent/handoffs/<project_id>/v<N>/`）输出 3 个无歧义文件：

1. **`teleprompter.txt`**：纯口播正文（无时间码、无括号提示，直接复制到手机提词器或扫码打开）。
2. **`shoot-list.md`**：按拍摄场景合并的待拍清单（真人段一次拍完 + 实物/录屏按固定文件名标注，如 `A_图纸` / `B_随机` + 缺素材兜底方案）。
3. **`editing-brief.json`**：面向外部剪辑 Agent（如 `multi-source-short-video-editor` / Codex）的机器可读交付包，包含：
   - `projectId`（与后续 `sync_codex_video.py` 的 `projectId` 严格一致）
   - `scriptVersion`、`planVersion`、`segments[]`（稳定意群段 ID + 文本）
   - `evidences[]`（每个素材路径/来源/核验状态/禁用内容）
   - `segmentShots[]`（每段该看人/看证据/看操作及备选画面）
   - `preflightChecks[]`（从 `D` 经验库带入的历史剪辑避坑检查项）

---

## 8. Sunbird Web 端最小改动（辅助可视化 + 审批）

前端只做**高价值、低维护成本**的 3 处改动，不塞复杂富文本/剪辑器：

1. **新增 API 模块**：`sau_frontend/src/api/creatorLoop.js`（对接 `/creator-loop/*` HTTP 接口，与 MCP 共用后端 service）。
2. **新增页面 `sau_frontend/src/views/CreatorHub.vue`（路由 `/creator-hub`，左侧菜单「创作闭环」）**：
   - **视图 1 · 项目流**：展示 `creation_projects` 列表和阶段进度（选题 → 证据 → 口播稿 → 拍剪方案 → 外部拍剪 → 已复盘）；点开项目后默认展示**纯口播正文 + 「复制全文」「全屏/扫码提词」「导出拍剪包」**；右侧折叠 Tab 可查看证据核验表、拍剪方案和版本历史。
   - **视图 2 · 风格与经验库（D + L）**：顶部高亮 **「待确认的经验提案」**（展示来自哪条视频的复盘与修改理由，一键「采纳写入经验库」或「忽略」）；下方按分类列表展示生效中的个人风格、开头规则、禁忌和剪辑避坑项，支持直接编辑/开关。
3. **老页面 2 处轻联动**：
   - `IdeaRadar.vue`：作品详情加一个「加入想法池」按钮（调用 `capture_idea`）。
   - `VideoProjects.vue`：保持只看外部同步的成片；若该 `project_id` 在 `creation_projects` 存在记录，在顶部加两个跳转按钮「查看对应脚本/方案」和「去复盘并更新经验」。

---

## 9. 分阶段开发与验收计划

### Phase 1：数据底座 + 标准 MCP Server + A/D/F/G/H/I 跑通（预计 3–4 天）
- **交付代码**：
  1. `backend_app/modules/creator_loop/repository.py`（6 张表 + 乐观锁 CRUD）
  2. `backend_app/modules/creator_loop/context_service.py`（A+B+C+D 聚合检索）
  3. `backend_app/modules/creator_loop/handoff_service.py`（`I→J` 3 文件导出）
  4. `backend_app/modules/mcp_server/jsonrpc.py` + 更新 `tools.py` / `handlers.py` / `routes.py`
  5. `scripts/mcp_stdio_server.py`（支持 `--direct-db`）
  6. 初始化导入脚本：把你现有 `~/.dsh/AGENTS.md` 中的口播剪辑约定作为初始种子写入 `creator_profile_rules`
  7. 单元测试：`tests/test_creator_loop_repository.py`、`tests/test_mcp_jsonrpc_creator_loop.py`
- **验收标准**：
  - Codex 挂载 `sunbird` MCP 后，不打开浏览器即可走通：`search_creation_context` → `create_creation_project` → `add_project_evidence` → `save_script_version` → `save_shoot_edit_plan` → `export_production_handoff`。
  - 无对标数据、仅有一句想法时正常降级不报错；并发写同一版本返回 `conflict` 且保留两稿。

### Phase 2：反馈与经验进化闭环 K → L → D（预计 2 天）
- **交付代码**：
  1. `backend_app/modules/creator_loop/feedback_service.py`
  2. 补齐 5 个 MCP 工具：`get_project_deliveries`、`bind_published_work`、`record_project_feedback`、`propose_rule_updates`、`apply_rule_updates`
  3. 端到端闭环测试：`tests/test_creator_loop_feedback_evolution.py`
- **验收标准**：
  - 同一 `project_id` 经 `sync_codex_video.py` 同步成片后，`get_project_deliveries` 能读到版本与剪辑 `issues`。
  - 未发布 / 已发布缺数据 / 真实指标三种状态准确区分。
  - `propose_rule_updates` 生成的规则在调用 `apply_rule_updates` 批准前**不会**出现在 `get_creator_profile` 生效列表中；批准后立即生效并在下一次 `search_creation_context` 中自动带出。

### Phase 3：Sunbird Web 端可视化与手机提词（预计 2–3 天）
- **交付代码**：
  1. `backend_app/modules/creator_loop/routes.py` 并挂载到 `sau_backend.py`
  2. `sau_frontend/src/api/creatorLoop.js`、`sau_frontend/src/views/CreatorHub.vue`
  3. 局域网免登只读提词页（带短期签名 ticket，沿用 `codex_video_projects` 的 `URLSafeTimedSerializer` 机制，手机扫码即看）
  4. `IdeaRadar.vue` 与 `VideoProjects.vue` 轻联动
- **验收标准**：
  - Codex 通过 MCP 写的草稿与提交的经验提案，刷新 Sunbird 网页立刻可见、可扫码手机提词、可一键审批写入经验库。
