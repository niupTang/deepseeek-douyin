# Skill 02 · 提词器口播稿与拍剪/Vibe-Motion 方案

- **触发条件**：进入 `phase_3_script` 或 `phase_4_plan`（或验收失败后触发重写）。
- **读取依赖**：`roles/koubo-producer.md`、`profile/USER_PROFILE.md`、`knowledge/HOOK_FORMULAS.md`、`knowledge/TABOOS_AND_PITFALLS.md`、`deliverables/<task-id>/evidence.json`。
- **联动工具**：`sunbird_save_draft`、`sunbird_motion_library`。
- **产出文件**：
  - `deliverables/<task-id>/teleprompter.txt`（纯口播提词器正文）
  - `deliverables/<task-id>/script.md`（分段脚本 + 标题备选 + 引用证据与记忆编号）
  - `deliverables/<task-id>/shoot-edit-plan.md`（按机位合并的拍摄清单 + 每 12–15 秒视觉重置 + Vibe-Motion 模板与兜底）

## 硬性撰写规范

1. **时长与字数红线（`MEM-001`）**：
   - `teleprompter.txt` 中文有效字数严格控制在 **200–310 字**（按 4.5 字/秒折合 **45–65 秒**）。
2. **黄金四段结构**：
   - **0–3s 冷开场钩子（`MEM-002`）**：第一句直接给反常识数字、实测反差或强痛点，不用寒暄。
   - **3–18s 痛点展开与核心判断**：一句说清为什么大多数人踩坑，亮出 `user_claim`。
   - **18–48s 1 个真实实测 / 案例实证**：只展开 1 个已核验案例（引用 `evidence.json`），给具体步骤或前后对比。
   - **48–60s 结论收束 + 互动钩子（`MEM-005`）**：必须二选一明确收尾——要么「定格 3 条清单卡 + 收藏引导」，要么「1 个二选一争议提问引导评论」。
3. **提词器纯净度**：
   - `teleprompter.txt` 只放照读正文，按气口自然换行，**绝不包含** `#`、`**`、`[画面]`、`（停顿）` 等非口播字符。
4. **拍剪与 Vibe-Motion 视觉重置（`MEM-003` / `MEM-004`）**：
   - `shoot-edit-plan.md` 必须覆盖：机位与收音前检（3 秒环境底噪 + 4K 留白构图）、每 12–15 秒的画面切换与 Vibe-Motion 模板指定（如 `light-spotlight` / `ruler-progress` / `fisheye-focus` / `claude-typer` / `wechat-chat`）、缺失素材兜底方案、3 套去抽象化标题备选及封面文案。
