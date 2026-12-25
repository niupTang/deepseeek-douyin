# Skill 03 · OpenFilm 一键粗剪、质检与复盘进化

- **触发条件**：创作者拍完原始口播视频后（Phase 5），或视频发布后回传数据（Phase 6）。
- **读取依赖**：`deliverables/<task-id>/shoot-edit-plan.md`、`memory/LONG_TERM_MEMORY.md`、`state/CURRENT_TASK.json`。
- **联动工具**：`sunbird_openfilm`、`sunbird_motion_library`、`sunbird_feedback_loop`。

## Phase 5：一键粗剪与质检

1. **导出动画素材**：按 `shoot-edit-plan.md` 指定的 Vibe-Motion 模板，调用 `sunbird_motion_library(action="create" / "export_page")` 准备动画页。
2. **一键口播粗剪**：调用 `sunbird_openfilm(action="rough_cut", source_video=<原片路径>, project_id=<project_id>, motion_overlays=[...])`：
   - 自动完成无损拷贝、高通 85Hz + 去爆音 + RNNoise/FFT 降噪 + `-14 LUFS` 响度标准化；
   - 自动去气口非破坏性剪辑（`#t=in,out`）+ 跳剪微推镜（`1.07x`）；
   - 本地 `faster-whisper` 生成 `assets/main_clean.vtt`、`subtitles.srt` 与可编辑 `pages/captions.html`；
   - 输出可直接进 OpenFilm Studio 精修的 `film.html`。
3. **渲染前质检**：调用 `sunbird_openfilm(action="inspect_edit", project_id=..., loudness=-14)` 抽帧与核验响度；确认无双人重叠/黑帧/响度异常后，执行 `render_and_sync` 同步回太阳鸟「剪辑成片」。

## Phase 6：发布复盘与长期记忆进化

1. 绑定真实发布结果：`sunbird_feedback_loop(action="bind_published")`（区分 `published` / `published_no_metrics` / `unpublished`，绝不编造数据）。
2. 写下三行复盘（下次保留 / 下次改掉 / 下一条只试一件事）：`record_feedback`。
3. 如验证了新规律，将提案追加到 `memory/LONG_TERM_MEMORY.md` 的「待审批提案区（Pending）」并调 `propose_rules`；**等待用户明确同意后**，再升级为 Active 并调 `apply_rules`。
