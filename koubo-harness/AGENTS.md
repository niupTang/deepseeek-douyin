# Personal AI Harness · 个人口播创作系统总控入口（`AGENTS.md`）

> 本文件是 `koubo-harness/` 的**唯一统一运行入口**。任何进入本目录的 Agent（DeepSeek Harness / Codex / Claude / 人工协作者）在执行任务前必须先完整阅读本文件，并严格遵守下方的文件职责、读写时机、依赖顺序、验收门禁与更新条件。

## 1. 系统定位与双层联动

本 Harness 以**个人口播短视频创作**为第一应用场景，与同仓的 **DeepSeek Harness × 太阳鸟抖音插件**（`sunbird_*` 11 个工具 + 37 个后端 MCP 工具）协同工作：

- **文件系统层（本目录 `koubo-harness/`）**：人可直接阅读、手改、Git 版本追踪的「角色 / 画像 / 长期记忆 / 短期状态 / 知识库 / SOP / 验收标准 / 日志与成果」。
- **工具执行层（太阳鸟插件）**：负责动态数据与重型执行——检索抖音对标与 128+ 历史作品（`sunbird_search_context`）、账号诊断（`sunbird_diagnose_account`）、Vibe-Motion 动画导出（`sunbird_motion_library`）、OpenFilm 一键粗剪与质检（`sunbird_openfilm`）以及复盘同步（`sunbird_feedback_loop`）。

---

## 2. 文件职责、读写时机、依赖关系与更新条件矩阵

| 模块 | 文件路径 | 核心职责 | 读取时机 | 写入时机 | 上游依赖 | 更新条件 |
| --- | --- | --- | --- | --- | --- | --- |
| **统一入口** | `AGENTS.md` | 总控协议、路由表、硬性红线 | 每次会话/任务启动第 0 步（必读） | 仅架构或规则变更时人工/确认后更新 | 无（根节点） | 新增模块、工具或更改主流程时 |
| **角色定义** | `roles/koubo-producer.md` | Agent 身份、专业视角、语气边界与禁止行为 | 每次任务启动第 1 步 | 仅角色职责调整时更新 | `AGENTS.md` | 创作者要求调整制片人风格或职责边界时 |
| **用户画像** | `profile/USER_PROFILE.md` | 创作者账号定位、核心受众、流量基线、表达风格与个人禁忌 | 每次选题/写稿/拍剪前必读 | 账号诊断重大变化或用户明确修正定位后 | 太阳鸟账号诊断数据 | 经用户确认后才允许修改定位/禁忌 |
| **长期记忆** | `memory/LONG_TERM_MEMORY.md` | 跨任务沉淀的已验证爆款规律、低播教训、剪辑避坑与待审批经验提案 | 每次任务启动第 2 步（检索先于生成） | 任务复盘完成且**经用户明确审批**后写回 | `profile/USER_PROFILE.md`、`logs/`、太阳鸟复盘数据 | 必须满足「真实数据验证 + 用户确认」双条件 |
| **短期状态** | `state/CURRENT_TASK.json` | 当前进行中任务的唯一实时状态机（阶段、重试次数、产物路径、验收分数） | 任务启动/断点续跑/每进入下一阶段前 | **每个阶段切换、每次验收/重试后立即更新** | `workflows/KOUBO_PIPELINE.md` | 任务创建、阶段推进、失败重试、验收通过或中止时 |
| **任务看板** | `state/TASK_BOARD.md` | 人类一眼可读的当前/历史任务进度表 | 会话开始或汇报进度时 | 任务启动与结束时同步 | `state/CURRENT_TASK.json` | 随 `CURRENT_TASK.json` 状态变化同步刷新 |
| **技能目录** | `skills/*.md` | 可按需扩展的原子执行能力手册（选题证据 / 写稿拍剪 / 粗剪复盘） | 路由到对应阶段时按需加载（Lazy Load） | 新增业务能力或沉淀更优打法时 | `AGENTS.md`、`roles/` | 遵循 `skills/README.md` 注册规范新增或迭代 |
| **知识库** | `knowledge/*.md` | 静态可复用素材库（钩子公式、创作者真实案例、禁用词与剪辑避坑） | 写稿前查案例与钩子、验收前查禁用词 | 新增已核验案例或避坑条目时追加 | `profile/`、`memory/` | 新增案例必须标注来源与核验状态（禁编造） |
| **执行流程** | `workflows/KOUBO_PIPELINE.md` | 端到端 Phase 0 → Phase 6 标准作业状态机 | 每次启动新任务时按流程推进 | 流程优化时更新 | `AGENTS.md`、`skills/` | 流程步骤增删或与工具联动方式变更时 |
| **验收与重试** | `qa/ACCEPTANCE_RUBRIC.md` + `scripts/validate_deliverable.py` | 量化验收标准（硬门禁 + 评分项）及最多 2 轮自动重写与降级规则 | 生成初稿后、交付用户前**强制执行** | 验收阈值随账号数据演进调整时 | `profile/`、`knowledge/TABOOS_AND_PITFALLS.md` | 每次交付前必跑脚本；阈值调整需用户确认 |
| **执行日志** | `logs/<run-id>.md` | 单次任务的完整审计流水（读取上下文、命中规则、每轮验收得分、重试记录） | 复盘、排查失败原因或跨次对比时 | 任务每轮执行与结束时追加（**只增不改历史**） | `state/CURRENT_TASK.json`、验收脚本输出 | 每次运行至少生成 1 条完整日志 |
| **成果目录** | `deliverables/<task-id>/` | 可直接拍摄/提词/剪辑/发布的最终交付物（`teleprompter.txt`、`script.md`、`shoot-edit-plan.md`、`evidence.json`、`qa-report.json`） | 用户审阅、OpenFilm 剪辑或后续复盘时 | 仅当验收通过（或触发人工介入降级标注）时产出最终版 | `skills/`、`qa/` | 每次任务独立建子目录，不覆盖历史任务成果 |

---

## 3. 文件依赖拓扑图

```mermaid
flowchart TD
    A[AGENTS.md 统一入口] --> R[roles/koubo-producer.md 角色]
    A --> W[workflows/KOUBO_PIPELINE.md 流程]
    R --> P[profile/USER_PROFILE.md 用户画像]
    P --> M[memory/LONG_TERM_MEMORY.md 长期记忆]
    P --> K[knowledge/* 知识库]
    W --> S[skills/* 可扩展技能]
    M --> ST[state/CURRENT_TASK.json 短期状态]
    K --> S
    S --> D[deliverables/task-id/* 成果]
    D --> QA[qa/ACCEPTANCE_RUBRIC.md + validate_deliverable.py]
    QA -- FAIL 且 retry < 2 --> S
    QA -- PASS --> L[logs/run-id.md 执行日志]
    L -- 复盘 + 人工确认 --> M
```

---

## 4. 五条不可违背的运行红线

1. **先读状态与记忆，再动笔**：任何任务必须先读 `roles/koubo-producer.md`、`profile/USER_PROFILE.md`、`memory/LONG_TERM_MEMORY.md`、`state/CURRENT_TASK.json`；如连着太阳鸟工作台，同步调用 `sunbird_search_context`。
2. **证据先行，严禁编造**：不得虚构任何播放量、营收、论文比例或未发生的案例；所有未核实数字必须写入 `evidence.json` 并标记 `unverified` 或 `missing`。
3. **提词器纯净交付**：`teleprompter.txt` 必须是能直接放进提词器照读的纯口播中文正文（严禁出现 `#` 标题、`**` 加粗、括号镜头提示或舞台说明）。
4. **验收不过禁止直接交付**：产出成果后必须运行 `python3 scripts/validate_deliverable.py <deliverables/task-id>`；若返回 `FAIL`，按失败项自动定向重写（最多 **2 轮**），超限必须停止并标注 `NEEDS_HUMAN_REVIEW` 交由用户决策。
5. **长期记忆写回须人工确认**：单次任务只能将新发现写入 `memory/LONG_TERM_MEMORY.md` 的「待审批提案区（Pending）」，只有用户明确确认后才升级为「已生效规则（Active）」。
