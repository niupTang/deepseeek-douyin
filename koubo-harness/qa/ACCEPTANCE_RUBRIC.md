# 口播交付物验收标准与失败重试机制（`ACCEPTANCE_RUBRIC.md`）

> 任何口播任务在向用户交付前，必须通过本标准的**硬门禁校验**与**综合评分校验**，对应自动化脚本：`scripts/validate_deliverable.py`。

## 一、必须齐备的交付文件（Hard Gate 0）

在 `deliverables/<task-id>/` 下必须存在以下 4 个非空文件：
1. `evidence.json`
2. `teleprompter.txt`
3. `script.md`
4. `shoot-edit-plan.md`

## 二、七项硬门禁规则（任一项不通过即 `FAIL`，直接触发重试）

| 编号 | 检查项 | 通过条件 | 对应记忆 / 依据 |
| --- | --- | --- | --- |
| **G1** | 提词器纯净度 | `teleprompter.txt` 不含 Markdown 标记（`#`、`**`、`` ` ``、`- `）、括号舞台说明（`（...）`、`[...]`、`【...】`）或时间码（`00:00`） | `roles/koubo-producer.md`、`TABOOS_AND_PITFALLS.md` |
| **G2** | 时长与字数红线 | `teleprompter.txt` 中文/数字有效字数在 **200–310 字**（约 **45–65 秒**，按 4.5 字/秒折算） | `MEM-001`（治 1.82% 完播断崖） |
| **G3** | 禁词与 AI 味黑名单 | `teleprompter.txt` 不得命中 `大家好`、`欢迎来到`、`今天我们来聊聊`、`随着人工智能的快速发展`、`总而言之`、`综上所述`、`希望对你有帮助`、`我们下期再见` 等黑名单词 | `MEM-002`、`TABOOS_AND_PITFALLS.md` |
| **G4** | 前 3 秒冷开场钩子 | `teleprompter.txt` 第一行（<= 32 字）必须直接抛出数字、反差对比、具体痛点或提问，不得空泛铺垫 | `MEM-002`、`HOOK_FORMULAS.md` |
| **G5** | 结尾互动钩子 | `teleprompter.txt` 最后两行必须包含明确的**收藏引导**（如「先收藏 / 截图保存 / 清单放这」）或**评论站队提问**（含 `?` / `？` 或「评论区告诉我 / 选 A 还是选 B」） | `MEM-005`（治 0.21% 低互动） |
| **G6** | 真实证据约束 | `evidence.json` 合法 JSON，至少 2 条证据，至少 1 条 `verification_status == "verified"`，且每条非 `verified` 证据必须填写非空 `fallback_action` | `AGENTS.md` 红线 #2 |
| **G7** | 拍剪与视觉重置完备性 | `shoot-edit-plan.md` 必须包含：机位/收音前检、至少 1 个 Vibe-Motion 模板 ID（8 套内置模板之一）、视觉重置时间点、缺失素材兜底方案、标题备选与封面文案 | `MEM-003`、`MEM-004` |

## 三、质量评分（满分 100 分，>= 85 分且 7 项硬门禁全过才算 `PASS`）

- 提词器纯净度与短句节奏（20 分）
- 时长与字数精准落点（20 分）
- 开头 3 秒钩子冲击力与零 AI 味（20 分）
- 真实证据完整度（20 分）
- 拍剪可执行性与结尾互动钩子（20 分）

## 四、失败重试与人工降级状态机

1. **第 1 次失败（`retry_count: 0 -> 1`）**：记录本轮全部 `errors` 至 `logs/<run-id>.md` 和 `state/CURRENT_TASK.json`，定向修复失败项后重新执行验收脚本。
2. **第 2 次失败（`retry_count: 1 -> 2`）**：再次定向修订，重点收缩冗余段落或补齐缺失结构后重跑验收。
3. **超过 2 次仍失败（`retry_count > 2`）**：**禁止死循环重试**。立即停止，将 `state/CURRENT_TASK.json` 标为 `status = "needs_human_review"`，向用户展示失败原因、当前草稿与建议人工裁决点。
