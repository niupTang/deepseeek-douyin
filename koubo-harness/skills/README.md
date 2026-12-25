# 可扩展 Skills 目录（`skills/README.md`）

本目录存放按阶段拆分、可插拔扩展的口播创作原子技能。Agent 按 `workflows/KOUBO_PIPELINE.md` 的阶段路由**按需加载**，避免把所有细节堆进单次系统提示词。

## 已注册技能清单

| 技能文件 | 适用阶段 | 核心产出 | 联动的太阳鸟工具 |
| --- | --- | --- | --- |
| `01-topic-and-evidence.md` | Phase 1–2（选题立项 + 证据核验） | 选题卡片、`evidence.json`、立项状态 | `sunbird_search_context`、`sunbird_diagnose_account`、`sunbird_project`、`sunbird_add_evidence` |
| `02-script-and-shoot-plan.md` | Phase 3–4（口播稿 + 拍剪与动效方案） | `teleprompter.txt`、`script.md`、`shoot-edit-plan.md` | `sunbird_save_draft`、`sunbird_motion_library` |
| `03-rough-cut-and-review.md` | Phase 5–6（一键粗剪 + 质检 + 复盘进化） | OpenFilm `film.html`、MP4/SRT、复盘提案 | `sunbird_openfilm`、`sunbird_feedback_loop` |

## 新增自定义 Skill 规范

未来扩展新场景（例如「直播切片」「小红书图文」「长视频拆条」）时，只需按以下步骤新增，无需改动主架构：
1. 在 `skills/` 下新建 `<序号>-<kebab-name>.md`，顶部写明 **触发条件 / 输入依赖 / 输出产物 / 验收条件**。
2. 在本表新增一行注册索引。
3. 如涉及新交付物字段，在 `qa/ACCEPTANCE_RUBRIC.md` 与 `scripts/validate_deliverable.py` 中补充对应检查项。
