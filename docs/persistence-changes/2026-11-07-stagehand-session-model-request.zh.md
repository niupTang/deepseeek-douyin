---
description: "记录持久化类型更改及其兼容性确认。"
kind: persistence-change
---

# 2026-11-07-stagehand-session-model-request

[English](2026-11-07-stagehand-session-model-request.md) | 中文

## 概述

新增仅用于日志的事件，在每次 Stagehand 回调请求到达 Session 模型前记录其完整内容。

## 目录

- [声明](#declaration)
- [兼容性](#compatibility)
- [验证](#verification)
- [开发备注](#dev-note)

<a id="declaration"></a>
## 声明

```yaml persistence-change
schemaVersion: 1
id: 2026-11-07-stagehand-session-model-request
baseline: false
changes:
  - root: "event:browser-use/stagehand-model-request"
    previous: null
    after: "ad7a639e7d550e4cd316c69cc04095a25f7382ae7a8b0b1dd32b199fd58e3b5a"
    decision: same-version
```

<a id="compatibility"></a>
## 兼容性

已有 Session 代次仍然有效，因为该事件使用新的判别值。旧版读取器会拒绝未知必需事件，不会将其误解为其他事件；当前读取器同时接受包含或不包含 Stagehand 回调请求的历史记录。

<a id="verification"></a>
## 验证

pnpm exec vitest run packages/experimental/browser-use-stagehand-native/tests：74 个测试通过。

<a id="dev-note"></a>
## 开发备注

无。
