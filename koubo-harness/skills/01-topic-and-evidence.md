# Skill 01 · 四源检索、选题立项与证据核验

- **触发条件**：进入 `phase_1_topic` 或 `phase_2_evidence`。
- **读取依赖**：`profile/USER_PROFILE.md`、`memory/LONG_TERM_MEMORY.md`、`knowledge/REAL_CASES.md`、`knowledge/HOOK_FORMULAS.md`。
- **联动工具**：`sunbird_search_context`、`sunbird_benchmark`、`sunbird_project`、`sunbird_add_evidence`。
- **产出文件**：更新 `state/CURRENT_TASK.json` + 写出 `deliverables/<task-id>/evidence.json`。

## 执行步骤

1. **先检索再选题**：
   - 读取本地长期记忆与 `knowledge/REAL_CASES.md`。
   - 若太阳鸟服务在线，调用 `sunbird_search_context(query=<主题关键词>)` 拉取想法池、对标爆款、历史作品与近期剪辑问题。
2. **垂类聚焦校验**：
   - 检查选题是否落在 `USER_PROFILE.md` 定义的两大主线（AI 实操对比/工具落地、反常识 AI 行业/编程判断）；若偏离主线，必须显式提醒用户确认。
3. **单一立项与保真观点**：
   - 明确 4 个字段并写入 `state/CURRENT_TASK.json`（同时可调 `sunbird_project(action="create")` 拿 `sunbird_project_id`）：
     - `audience_problem`：本条视频只解决的一个观众痛点
     - `user_claim`：原样保留的创作者核心判断
     - `hypothesis`：本条只验证的一个实验假设（例如「45–60 秒快节奏 + 3D 进度尺是否把完播从 2% 拉到 8%+」）
4. **证据核验表（`evidence.json`）**：
   - 至少绑定 **2 条**支撑核心论点的证据，每条必须包含：`id`、`source_type`、`claim_supported`、`origin`、`excerpt`、`verification_status`（`verified` / `unverified` / `missing`）、`fallback_action`。
   - 严禁把未经核实的估算写成 `verified`。
