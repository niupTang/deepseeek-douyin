# 个人口播任务执行流程（`KOUBO_PIPELINE.md`）

> 所有口播创作任务严格按 Phase 0 → Phase 6 推进，每个阶段切换必须立即同步 `state/CURRENT_TASK.json`。

## 阶段状态机

```text
phase_0_init
  -> phase_1_topic        (Skill 01: 检索上下文 + 确定选题立项)
  -> phase_2_evidence     (Skill 01: 绑定真实案例与核验状态 -> evidence.json)
  -> phase_3_script       (Skill 02: 生成提词器正文 + 分段脚本 -> teleprompter.txt, script.md)
  -> phase_4_plan         (Skill 02: 生成拍剪与 Vibe-Motion 方案 -> shoot-edit-plan.md)
  -> phase_5_qa_and_retry (QA: 运行 scripts/validate_deliverable.py; FAIL -> 退回 phase_3/4 重写，最多 2 轮)
  -> phase_6_deliver_log  (验收 PASS -> 更新 state/CURRENT_TASK.json、TASK_BOARD.md、写入 logs/<run-id>.md)
  -> [可选后续] phase_7_edit_and_review (拍完原片后触发 Skill 03: OpenFilm 粗剪 + 发布复盘 + 提案更新长期记忆)
```

## 逐阶段操作清单

### Phase 0 · 启动与上下文加载
1. 读取 `AGENTS.md` → `roles/koubo-producer.md` → `profile/USER_PROFILE.md` → `memory/LONG_TERM_MEMORY.md` → `state/CURRENT_TASK.json`。
2. 如存在未完成的活跃任务且用户未要求开新题，优先汇报当前断点并询问是否续跑；若开新题，分配 `task_id`（格式 `YYYYMMDD-<slug>`）并重置 `retry_count = 0`。

### Phase 1 · 四源检索与选题立项（加载 `skills/01-topic-and-evidence.md`）
1. 读取 `knowledge/HOOK_FORMULAS.md`、`knowledge/REAL_CASES.md`；如太阳鸟在线，调用 `sunbird_search_context`。
2. 明确 `title`、`audience_problem`、`user_claim`、`hypothesis`，创建 `deliverables/<task-id>/` 并更新 `state/CURRENT_TASK.json`。

### Phase 2 · 证据核验（加载 `skills/01-topic-and-evidence.md`）
1. 产出 `deliverables/<task-id>/evidence.json`（至少 2 条有效证据，标注 `verified` / `unverified` / `missing` 与 `fallback_action`）。

### Phase 3–4 · 口播稿与拍剪/动效方案（加载 `skills/02-script-and-shoot-plan.md`）
1. 产出 `teleprompter.txt`、`script.md`、`shoot-edit-plan.md`。
2. 必须显式标注命中的长期记忆 ID（如 `MEM-001` ~ `MEM-005`）和 Vibe-Motion 模板 ID。

### Phase 5 · 自动化验收与失败重试（加载 `qa/ACCEPTANCE_RUBRIC.md`）
1. 执行：
   ```sh
   python3 scripts/validate_deliverable.py deliverables/<task-id> --write-report
   ```
2. **若 `PASS`**：进入 Phase 6。
3. **若 `FAIL`**：
   - 将本轮失败详情追加到执行日志 `logs/<run-id>.md`；
   - `retry_count += 1`，更新 `state/CURRENT_TASK.json`；
   - 若 `retry_count <= max_retries (2)`：只针对 `errors` 清单定向修改对应文件后重跑验收；
   - 若 `retry_count > max_retries`：停止自动循环，将状态置为 `needs_human_review`，向用户透明报告卡点与已尝试的修复。

### Phase 6 · 交付归档与日志落盘
1. 确认 `deliverables/<task-id>/qa-report.json` 为 `PASS`。
2. 将最终执行日志写入 `logs/<run-id>.md`（记录读取文件、引用记忆、每轮验收分数、重试原因与交付路径）。
3. 更新 `state/CURRENT_TASK.json`（`status = "completed"`）与 `state/TASK_BOARD.md`。
4. 如本轮沉淀出新的可复用规律，只写入 `memory/LONG_TERM_MEMORY.md` 的「待审批提案区（Pending）」，等用户确认后生效。
