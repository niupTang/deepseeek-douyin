---
description: "Records a persistence type transition and its compatibility acknowledgement."
kind: persistence-change
---

# 2026-11-07-stagehand-session-model-request

English | [中文](2026-11-07-stagehand-session-model-request.zh.md)

## Summary

Adds a log-only event containing each Stagehand callback request before it reaches the Session model.

## Table of Contents

- [Declaration](#declaration)
- [Compatibility](#compatibility)
- [Verification](#verification)
- [Dev Note](#dev-note)

<a id="declaration"></a>
## Declaration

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
## Compatibility

Existing Session generations remain valid because the event discriminator is new. Older readers reject unknown required events instead of interpreting them as another event, while current readers accept histories with or without Stagehand callback requests.

<a id="verification"></a>
## Verification

pnpm exec vitest run packages/experimental/browser-use-stagehand-native/tests: 74 tests passed.

<a id="dev-note"></a>
## Dev Note

None.
