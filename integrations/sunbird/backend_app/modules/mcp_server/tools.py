TOOL_DEFINITIONS = [
    # ---- Legacy Sunbird Benchmark / Radar / Publish tools (preserved) ----
    {
        "name": "collect_douyin_account",
        "description": "采集抖音对标账号资料和前 N 条作品。",
        "input_schema": {
            "type": "object",
            "required": ["homepage_url"],
            "properties": {
                "homepage_url": {"type": "string"},
                "max_videos": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
            },
        },
    },
    {
        "name": "list_benchmark_videos",
        "description": "分页查询对标作品池。",
        "input_schema": {
            "type": "object",
            "required": ["account_id"],
            "properties": {
                "account_id": {"type": "integer"},
                "page": {"type": "integer", "minimum": 1, "default": 1},
                "page_size": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
            },
        },
    },
    {
        "name": "analyze_benchmark_video",
        "description": "对单条对标作品做简单爆款拆解。",
        "input_schema": {
            "type": "object",
            "required": ["video_id"],
            "properties": {
                "video_id": {"type": "integer"},
                "force": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "run_idea_radar",
        "description": "根据筛选条件生成观点雷达。",
        "input_schema": {
            "type": "object",
            "required": ["video_id"],
            "properties": {
                "video_id": {"type": "integer"},
                "target_direction": {"type": "string", "default": "AI 生产系统研究员"},
                "force": {"type": "boolean", "default": False},
                "force_transcription": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "generate_my_script",
        "description": "根据身份定位和观点雷达生成完整口播文案（旧版兼容）。",
        "input_schema": {
            "type": "object",
            "required": ["identity_profile", "radar_result"],
            "properties": {
                "identity_profile": {"type": "object"},
                "radar_result": {"type": "object"},
                "benchmark_analysis": {"type": "object"},
            },
        },
    },
    {
        "name": "review_published_content",
        "description": "对已发布作品数据做 AI 复盘。",
        "input_schema": {
            "type": "object",
            "properties": {
                "work_id": {"type": "integer"},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
            },
        },
    },
    {
        "name": "publish_video",
        "description": "调用发布链路发布作品。",
        "input_schema": {
            "type": "object",
            "required": ["platform_type", "file_list", "account_list", "title"],
            "properties": {
                "platform_type": {"type": "integer"},
                "file_list": {"type": "array", "items": {"type": "string"}},
                "account_list": {"type": "array", "items": {"type": "string"}},
                "title": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "thumbnail_path": {"type": "string"},
            },
        },
    },
    # ---- Creator Closed-Loop (A -> L) MCP tools ----
    {
        "name": "capture_idea",
        "description": "记录一条创作者想法、观点、参考链接或素材到想法池（A）。",
        "input_schema": {
            "type": "object",
            "required": ["raw_input"],
            "properties": {
                "raw_input": {"type": "string", "description": "用户原话或灵感内容"},
                "title": {"type": "string"},
                "user_claim": {"type": "string", "description": "用户明确给出的核心判断"},
                "source_type": {
                    "type": "string",
                    "enum": ["note", "link", "video", "benchmark_video", "idea_radar"],
                    "default": "note",
                },
                "source_ref": {"type": "string"},
                "attachments": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    {
        "name": "list_ideas",
        "description": "查看想法池中的历史灵感（A）。",
        "input_schema": {
            "type": "object",
            "properties": {
                "status": {"type": "string", "enum": ["inbox", "selected", "archived"]},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
            },
        },
    },
    {
        "name": "get_creator_profile",
        "description": "读取当前生效的个人风格、表达规范、拍摄习惯与剪辑避坑经验（D）。",
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "enum": [
                        "positioning",
                        "voice_style",
                        "opening_rule",
                        "structure_rule",
                        "shooting_rule",
                        "editing_pitfall",
                        "taboo",
                    ],
                },
                "include_experimental": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "upsert_creator_rule",
        "description": "新建、更新或停用一条个人风格与创作经验规则（D）。",
        "input_schema": {
            "type": "object",
            "required": ["category", "title", "rule_text"],
            "properties": {
                "id": {"type": "string"},
                "category": {
                    "type": "string",
                    "enum": [
                        "positioning",
                        "voice_style",
                        "opening_rule",
                        "structure_rule",
                        "shooting_rule",
                        "editing_pitfall",
                        "taboo",
                    ],
                },
                "title": {"type": "string"},
                "rule_text": {"type": "string"},
                "examples": {"type": "array", "items": {"type": "object"}},
                "scope": {"type": "string", "default": "global"},
                "confidence": {"type": "string", "enum": ["confirmed", "experimental"], "default": "confirmed"},
                "active": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "search_creation_context",
        "description": "一次性聚合检索四类输入：A 想法池 + B 对标爆款与拆解 + C 本人历史作品/素材/近期剪辑问题 + D 个人风格经验库。",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "关键词、主题或创作问题"},
                "idea_id": {"type": "string"},
                "benchmark_video_ids": {"type": "array", "items": {"type": "integer"}},
                "limit_per_source": {"type": "integer", "minimum": 1, "maximum": 20, "default": 5},
            },
        },
    },
    {
        "name": "create_creation_project",
        "description": "确定下一条选题并立项，生成贯穿稿件/拍剪/复盘的稳定 project_id（F）。",
        "input_schema": {
            "type": "object",
            "required": ["title"],
            "properties": {
                "title": {"type": "string"},
                "audience_problem": {"type": "string", "description": "本条视频只解决的一个观众问题"},
                "user_claim": {"type": "string", "description": "原样保留的用户核心判断"},
                "selected_angle": {"type": "string"},
                "hypothesis": {"type": "string", "description": "本条只验证的一件事"},
                "idea_id": {"type": "string"},
                "project_id": {"type": "string", "description": "可选自定义 ID（小写字母/数字/-/_）"},
            },
        },
    },
    {
        "name": "list_creation_projects",
        "description": "列出创作项目及所处阶段（F–K）。",
        "input_schema": {
            "type": "object",
            "properties": {
                "stage": {
                    "type": "string",
                    "enum": ["topic", "evidence", "script", "plan", "producing", "published", "reviewed", "dropped"],
                },
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
            },
        },
    },
    {
        "name": "get_creation_project",
        "description": "获取单个创作项目的全量状态：选题、证据、当前口播稿、拍剪方案、外部成片与复盘。",
        "input_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": {"type": "string"},
                "include_history": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "add_project_evidence",
        "description": "为项目绑定真实案例、本地素材、对标片段或外部核验事实，并标注核验状态与缺失兜底（G）。",
        "input_schema": {
            "type": "object",
            "required": ["project_id", "source_type", "claim_supported"],
            "properties": {
                "project_id": {"type": "string"},
                "source_type": {
                    "type": "string",
                    "enum": [
                        "own_experience",
                        "own_material",
                        "own_video",
                        "benchmark_video",
                        "benchmark_transcript",
                        "external_fact",
                    ],
                },
                "claim_supported": {"type": "string"},
                "author_or_origin": {"type": "string"},
                "source_ref_id": {"type": "string"},
                "excerpt": {"type": "string"},
                "timecode": {"type": "string"},
                "asset_path": {"type": "string"},
                "verification_status": {
                    "type": "string",
                    "enum": ["verified", "unverified", "missing"],
                    "default": "unverified",
                },
                "fallback_action": {"type": "string"},
                "used_in_segment_id": {"type": "string"},
            },
        },
    },
    {
        "name": "save_script_version",
        "description": "保存符合个人风格的口播稿新版本（H）。full_text 为可直接照读的纯正文，支持 base_version 乐观锁。",
        "input_schema": {
            "type": "object",
            "required": ["project_id", "full_text"],
            "properties": {
                "project_id": {"type": "string"},
                "full_text": {"type": "string"},
                "segments": {"type": "array", "items": {"type": "object"}},
                "base_version": {"type": "integer"},
                "applied_rule_ids": {"type": "array", "items": {"type": "string"}},
                "applied_evidence_ids": {"type": "array", "items": {"type": "string"}},
                "missing_facts": {"type": "array", "items": {"type": "string"}},
                "estimated_total_sec": {"type": "integer"},
                "change_note": {"type": "string"},
            },
        },
    },
    {
        "name": "save_shoot_edit_plan",
        "description": "保存拍摄与剪辑方案（I）：按场景合并的拍摄分组、逐段画面与兜底、封面规范与避坑检查。",
        "input_schema": {
            "type": "object",
            "required": ["project_id", "plan"],
            "properties": {
                "project_id": {"type": "string"},
                "plan": {"type": "object"},
                "base_version": {"type": "integer"},
                "applied_rule_ids": {"type": "array", "items": {"type": "string"}},
                "applied_evidence_ids": {"type": "array", "items": {"type": "string"}},
                "change_note": {"type": "string"},
            },
        },
    },
    {
        "name": "export_production_handoff",
        "description": "导出 I -> J 外部拍摄与剪辑交接包（teleprompter.txt、shoot-list.md、editing-brief.json）。",
        "input_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": {"type": "string"},
                "output_dir": {"type": "string"},
            },
        },
    },
    {
        "name": "get_project_deliveries",
        "description": "读取外部剪辑通过 sync_codex_video.py 同步回来的成片版本与剪辑问题（J）。",
        "input_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": {"type": "string"},
            },
        },
    },
    {
        "name": "bind_published_work",
        "description": "绑定发布后的真实作品数据或记录未发布原因（K，严格区分未发布/缺数据/真实数据）。",
        "input_schema": {
            "type": "object",
            "required": ["project_id", "publish_status"],
            "properties": {
                "project_id": {"type": "string"},
                "publish_status": {"type": "string", "enum": ["unpublished", "published_no_metrics", "published"]},
                "own_video_id": {"type": "string"},
                "unpublish_reason": {"type": "string"},
                "manual_metrics": {"type": "object"},
            },
        },
    },
    {
        "name": "record_project_feedback",
        "description": "记录发布后的评论反馈、剪辑问题归档与复盘三行结论（下次保留/下次改掉/下一条只试）（K）。",
        "input_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": {"type": "string"},
                "keep_next": {"type": "string"},
                "change_next": {"type": "string"},
                "experiment_next": {"type": "string"},
                "audience_comments": {"type": "array", "items": {"type": "object"}},
                "auto_attach_editing_issues": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "propose_rule_updates",
        "description": "基于复盘提出个人风格/经验库的更新提案（L，默认 pending，经用户确认后才生效）。",
        "input_schema": {
            "type": "object",
            "required": ["feedback_id", "proposals"],
            "properties": {
                "feedback_id": {"type": "string"},
                "proposals": {"type": "array", "items": {"type": "object"}},
            },
        },
    },
    {
        "name": "apply_rule_updates",
        "description": "审批通过或拒绝经验更新提案，将已批准的经验正式写回个人风格与经验库（L -> D）。",
        "input_schema": {
            "type": "object",
            "required": ["feedback_id", "decisions"],
            "properties": {
                "feedback_id": {"type": "string"},
                "decisions": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "required": ["proposal_id", "decision"],
                        "properties": {
                            "proposal_id": {"type": "string"},
                            "decision": {"type": "string", "enum": ["approved", "rejected"]},
                        },
                    },
                },
            },
        },
    },
    # ---- OpenFilm CLI / Studio bridge tools (I -> J -> K) ----
    {
        "name": "openfilm_list_recent",
        "description": "列出本机 OpenFilm Studio 最近打开的剪辑工程及当前运行状态。",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20},
            },
        },
    },
    {
        "name": "openfilm_init_project",
        "description": "将创作项目导出拍剪交接包并初始化/绑定本机 OpenFilm 工程目录（可选直接打开 OpenFilm Studio）。",
        "input_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": {"type": "string"},
                "film_dir": {"type": "string", "description": "可选：指定已有或新建的 OpenFilm 工程目录路径"},
                "open_studio": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "openfilm_open_project",
        "description": "启动或切换本机 OpenFilm Studio 打开指定工程（支持传 project_id 或 film_dir），返回 Studio 地址。",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "film_dir": {"type": "string"},
                "open_browser": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "openfilm_render_and_sync",
        "description": "调用本机 openfilm render 渲染 MP4 成片，并自动登记同步到 Sunbird「剪辑成片」(/video-projects)。",
        "input_schema": {
            "type": "object",
            "required": ["project_id"],
            "properties": {
                "project_id": {"type": "string"},
                "film_dir": {"type": "string"},
                "video_path": {"type": "string", "description": "可选：渲染输出路径或已有 MP4 路径"},
                "version_id": {"type": "string"},
                "version_label": {"type": "string"},
                "cover_path": {"type": "string"},
                "subtitle_path": {"type": "string"},
                "render_args": {"type": "array", "items": {"type": "string"}},
                "issues": {"type": "array", "items": {"type": "object"}},
                "skip_render": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "openfilm_rough_cut_project",
        "description": "一键口播粗剪与 OpenFilm 工程组装：自动降噪（RNNoise/FFT）+ -14 LUFS 响度标准化 + 自动去气口静音剪辑（非破坏性 #t=in,out）+ faster-whisper 自动字幕打轴（VTT/SRT + 可编辑字幕叠层）+ 自动叠加 Vibe-Motion 动画页面生成 film.html。",
        "input_schema": {
            "type": "object",
            "required": ["source_video"],
            "properties": {
                "source_video": {"type": "string", "description": "原始口播录制视频路径（MP4/MOV）"},
                "project_id": {"type": "string", "description": "可选：关联的 Sunbird 创作项目 ID"},
                "film_dir": {"type": "string", "description": "可选：输出 OpenFilm 工程目录"},
                "title": {"type": "string"},
                "denoise": {"type": "boolean", "default": True},
                "target_lufs": {"type": "number", "default": -14.0},
                "remove_silence": {"type": "boolean", "default": True},
                "silence_db": {"type": "number", "default": -32.0},
                "min_silence_sec": {"type": "number", "default": 0.45},
                "pad_sec": {"type": "number", "default": 0.10},
                "transcribe": {"type": "boolean", "default": True},
                "whisper_model": {"type": "string"},
                "jump_cut_zoom": {"type": "boolean", "default": True},
                "burn_captions_track": {"type": "boolean", "default": True},
                "motion_overlays": {"type": "array", "items": {"type": "object"}},
                "render": {"type": "boolean", "default": False},
                "open_studio": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "openfilm_inspect_project",
        "description": "调用 openfilm look 对剪辑工程做画面抽帧检查与响度质检（支持时间点/区间、--full 全帧检测与 --loudness=-14 检测）。",
        "input_schema": {
            "type": "object",
            "properties": {
                "project_id": {"type": "string"},
                "film_dir": {"type": "string"},
                "target": {"type": "string", "description": "可选：时间点（如 4.5）或区间（如 0-10）"},
                "full": {"type": "boolean", "default": False},
                "loudness": {"type": "number", "description": "可选：目标响度 LUFS（如 -14）"},
            },
        },
    },
    {
        "name": "openfilm_transcribe_video",
        "description": "使用本地 faster-whisper 对视频或音频执行语音转写并可选导出 SRT/VTT 字幕文件。",
        "input_schema": {
            "type": "object",
            "required": ["source_video"],
            "properties": {
                "source_video": {"type": "string"},
                "output_srt": {"type": "string"},
                "output_vtt": {"type": "string"},
                "whisper_model": {"type": "string"},
            },
        },
    },
    # ---- Vibe-Motion Animated Asset Library tools ----
    {
        "name": "motion_list_assets",
        "description": "查看太阳鸟动画素材库（1:1 复刻 Vibe-Motion 的 8 套参数化动效模板与已沉淀动画资产），可按分类或关键词检索。",
        "input_schema": {
            "type": "object",
            "properties": {
                "category": {
                    "type": "string",
                    "enum": ["all", "ruler", "spotlight", "fisheye", "terminal", "vinyl", "finance", "chat", "particles", "custom"],
                },
                "query": {"type": "string"},
                "include_templates": {"type": "boolean", "default": True},
                "limit": {"type": "integer", "minimum": 1, "maximum": 200, "default": 50},
            },
        },
    },
    {
        "name": "motion_create_asset",
        "description": "在动画素材库中创建一条可复用的 OpenFilm 动画资产（支持 8 种 1:1 复刻 Vibe-Motion 模板或自定义 window.film HTML）。",
        "input_schema": {
            "type": "object",
            "required": ["name", "template_id"],
            "properties": {
                "name": {"type": "string"},
                "template_id": {
                    "type": "string",
                    "enum": [
                        "ruler-progress",
                        "light-spotlight",
                        "fisheye-focus",
                        "claude-typer",
                        "vinyl-player",
                        "candlestick-kline",
                        "wechat-chat",
                        "chladni-cosmic",
                        "custom",
                    ],
                },
                "category": {
                    "type": "string",
                    "enum": ["ruler", "spotlight", "fisheye", "terminal", "vinyl", "finance", "chat", "particles", "custom"],
                },
                "description": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "width": {"type": "integer", "default": 1280},
                "height": {"type": "integer", "default": 720},
                "duration": {"type": "number", "default": 5.0},
                "transparent_bg": {"type": "boolean", "default": False},
                "params": {"type": "object"},
                "custom_html": {"type": "string"},
            },
        },
    },
    {
        "name": "motion_export_openfilm_page",
        "description": "将动画素材库中的指定资产直接导出为 OpenFilm 工程的 pages/<slug>.html 页面，并自动累计复用次数。",
        "input_schema": {
            "type": "object",
            "required": ["asset_id"],
            "properties": {
                "asset_id": {"type": "string"},
                "film_dir": {"type": "string", "description": "目标 OpenFilm 工程目录"},
                "project_id": {"type": "string", "description": "可选：已绑定 OpenFilm 工程的创作项目 ID"},
                "filename": {"type": "string", "description": "可选：导出的页面文件名（无需扩展名）"},
            },
        },
    },
    # ---- Account Diagnosis tools ----
    {
        "name": "list_diagnosis_accounts",
        "description": "列出可用于账号诊断的自有抖音账号、绑定关系、对标账号以及最近诊断报告摘要。",
        "input_schema": {
            "type": "object",
            "properties": {
                "target_type": {
                    "type": "string",
                    "enum": ["all", "own", "benchmark"],
                    "default": "all",
                },
                "include_reports": {"type": "boolean", "default": True},
                "report_limit": {"type": "integer", "minimum": 1, "maximum": 50, "default": 10},
            },
        },
    },
    {
        "name": "get_account_diagnosis_facts",
        "description": "获取指定自有账号或对标账号的结构化诊断事实（视频指标、发布节奏、互动分布、爆款样本等），供 Agent 分析或生成报告。",
        "input_schema": {
            "type": "object",
            "required": ["target_type", "target_id"],
            "properties": {
                "target_type": {"type": "string", "enum": ["own", "benchmark"]},
                "target_id": {
                    "type": "integer",
                    "description": "own 传 user_info.id，benchmark 传对标账号 id",
                },
            },
        },
    },
    {
        "name": "run_account_diagnosis",
        "description": "执行账号诊断并将报告持久化到 Sunbird 账号诊断历史（支持直接调用 DSH 推理、由 Agent 提交结构化报告入库，或按 report_id 读取已有报告）。",
        "input_schema": {
            "type": "object",
            "properties": {
                "target_type": {"type": "string", "enum": ["own", "benchmark"]},
                "target_id": {
                    "type": "integer",
                    "description": "own 传 user_info.id，benchmark 传对标账号 id",
                },
                "report_id": {
                    "type": "integer",
                    "description": "可选：传入已有报告 ID 则直接读取该历史诊断报告",
                },
                "report": {
                    "type": "object",
                    "description": "可选：若 Agent 已基于 facts 生成结构化报告，可直接持久化入库",
                },
            },
        },
    },
]


def describe_tools():
    return [dict(tool) for tool in TOOL_DEFINITIONS]


def _require_service(services, name):
    fn = services.get(name)
    if fn is None:
        raise NotImplementedError(f"当前运行模式未启用 MCP 工具：{name}")
    return fn


def create_tool_handlers(services):
    return {
        # Legacy tools
        "collect_douyin_account": lambda args: _require_service(services, "collect_douyin_account")(
            args["homepage_url"], max_videos=args.get("max_videos", 20)
        ),
        "list_benchmark_videos": lambda args: _require_service(services, "list_benchmark_videos")(
            args["account_id"], page=args.get("page", 1), page_size=args.get("page_size", 20)
        ),
        "analyze_benchmark_video": lambda args: _require_service(services, "analyze_benchmark_video")(
            args["video_id"], force=bool(args.get("force"))
        ),
        "run_idea_radar": lambda args: _require_service(services, "run_idea_radar")(
            args["video_id"],
            target_direction=args.get("target_direction") or "AI 生产系统研究员",
            force=bool(args.get("force")),
            force_transcription=bool(args.get("force_transcription")),
        ),
        "generate_my_script": lambda args: _require_service(services, "generate_my_script")(
            args["identity_profile"],
            args["radar_result"],
            args.get("benchmark_analysis") or {},
        ),
        "review_published_content": lambda args: _require_service(services, "review_published_content")(
            work_id=args.get("work_id"),
            limit=args.get("limit", 50),
        ),
        "publish_video": lambda args: _require_service(services, "publish_video")(
            platform_type=args["platform_type"],
            file_list=args["file_list"],
            account_list=args["account_list"],
            title=args["title"],
            tags=args.get("tags") or [],
            thumbnail_path=args.get("thumbnail_path"),
        ),
        # Creator closed-loop tools (A -> L)
        "capture_idea": lambda args: _require_service(services, "capture_idea")(
            raw_input=args["raw_input"],
            title=args.get("title", ""),
            user_claim=args.get("user_claim", ""),
            source_type=args.get("source_type", "note"),
            source_ref=args.get("source_ref", ""),
            attachments=args.get("attachments"),
        ),
        "list_ideas": lambda args: _require_service(services, "list_ideas")(
            status=args.get("status"),
            limit=args.get("limit", 50),
        ),
        "get_creator_profile": lambda args: _require_service(services, "get_creator_profile")(
            category=args.get("category"),
            include_experimental=bool(args.get("include_experimental", True)),
        ),
        "upsert_creator_rule": lambda args: _require_service(services, "upsert_creator_rule")(
            category=args["category"],
            title=args["title"],
            rule_text=args["rule_text"],
            rule_id=args.get("id"),
            examples=args.get("examples"),
            scope=args.get("scope", "global"),
            confidence=args.get("confidence", "confirmed"),
            active=bool(args.get("active", True)),
        ),
        "search_creation_context": lambda args: _require_service(services, "search_creation_context")(
            query=args.get("query", ""),
            idea_id=args.get("idea_id"),
            benchmark_video_ids=args.get("benchmark_video_ids"),
            limit_per_source=args.get("limit_per_source", 5),
        ),
        "create_creation_project": lambda args: _require_service(services, "create_creation_project")(
            title=args["title"],
            audience_problem=args.get("audience_problem", ""),
            user_claim=args.get("user_claim", ""),
            selected_angle=args.get("selected_angle", ""),
            hypothesis=args.get("hypothesis", ""),
            idea_id=args.get("idea_id", ""),
            project_id=args.get("project_id"),
        ),
        "list_creation_projects": lambda args: _require_service(services, "list_creation_projects")(
            stage=args.get("stage"),
            limit=args.get("limit", 50),
        ),
        "get_creation_project": lambda args: _require_service(services, "get_creation_project")(
            project_id=args["project_id"],
            include_history=bool(args.get("include_history", False)),
        ),
        "add_project_evidence": lambda args: _require_service(services, "add_project_evidence")(
            project_id=args["project_id"],
            source_type=args["source_type"],
            claim_supported=args["claim_supported"],
            author_or_origin=args.get("author_or_origin", ""),
            source_ref_id=args.get("source_ref_id", ""),
            excerpt=args.get("excerpt", ""),
            timecode=args.get("timecode", ""),
            asset_path=args.get("asset_path", ""),
            verification_status=args.get("verification_status", "unverified"),
            fallback_action=args.get("fallback_action", ""),
            used_in_segment_id=args.get("used_in_segment_id", ""),
        ),
        "save_script_version": lambda args: _require_service(services, "save_script_version")(
            project_id=args["project_id"],
            full_text=args["full_text"],
            segments=args.get("segments") or [],
            base_version=args.get("base_version"),
            applied_rule_ids=args.get("applied_rule_ids"),
            applied_evidence_ids=args.get("applied_evidence_ids"),
            missing_facts=args.get("missing_facts") or [],
            estimated_total_sec=args.get("estimated_total_sec"),
            change_note=args.get("change_note", ""),
        ),
        "save_shoot_edit_plan": lambda args: _require_service(services, "save_shoot_edit_plan")(
            project_id=args["project_id"],
            plan=args["plan"],
            base_version=args.get("base_version"),
            applied_rule_ids=args.get("applied_rule_ids"),
            applied_evidence_ids=args.get("applied_evidence_ids"),
            change_note=args.get("change_note", ""),
        ),
        "export_production_handoff": lambda args: _require_service(services, "export_production_handoff")(
            project_id=args["project_id"],
            output_dir=args.get("output_dir"),
        ),
        "get_project_deliveries": lambda args: _require_service(services, "get_project_deliveries")(
            project_id=args["project_id"],
        ),
        "bind_published_work": lambda args: _require_service(services, "bind_published_work")(
            project_id=args["project_id"],
            publish_status=args["publish_status"],
            own_video_id=args.get("own_video_id"),
            unpublish_reason=args.get("unpublish_reason", ""),
            manual_metrics=args.get("manual_metrics"),
        ),
        "record_project_feedback": lambda args: _require_service(services, "record_project_feedback")(
            project_id=args["project_id"],
            keep_next=args.get("keep_next", ""),
            change_next=args.get("change_next", ""),
            experiment_next=args.get("experiment_next", ""),
            audience_comments=args.get("audience_comments"),
            auto_attach_editing_issues=bool(args.get("auto_attach_editing_issues", True)),
        ),
        "propose_rule_updates": lambda args: _require_service(services, "propose_rule_updates")(
            feedback_id=args["feedback_id"],
            proposals=args["proposals"],
        ),
        "apply_rule_updates": lambda args: _require_service(services, "apply_rule_updates")(
            feedback_id=args["feedback_id"],
            decisions=args["decisions"],
        ),
        # OpenFilm CLI / Studio bridge tools
        "openfilm_list_recent": lambda args: _require_service(services, "openfilm_list_recent")(
            limit=args.get("limit", 20),
        ),
        "openfilm_init_project": lambda args: _require_service(services, "openfilm_init_project")(
            project_id=args["project_id"],
            film_dir=args.get("film_dir"),
            open_studio=bool(args.get("open_studio", False)),
        ),
        "openfilm_open_project": lambda args: _require_service(services, "openfilm_open_project")(
            project_id=args.get("project_id"),
            film_dir=args.get("film_dir"),
            open_browser=bool(args.get("open_browser", True)),
        ),
        "openfilm_render_and_sync": lambda args: _require_service(services, "openfilm_render_and_sync")(
            project_id=args["project_id"],
            film_dir=args.get("film_dir"),
            video_path=args.get("video_path"),
            version_id=args.get("version_id"),
            version_label=args.get("version_label"),
            cover_path=args.get("cover_path"),
            subtitle_path=args.get("subtitle_path"),
            render_args=args.get("render_args"),
            issues=args.get("issues"),
            skip_render=bool(args.get("skip_render", False)),
        ),
        "openfilm_rough_cut_project": lambda args: _require_service(services, "openfilm_rough_cut_project")(
            source_video=args["source_video"],
            project_id=args.get("project_id"),
            film_dir=args.get("film_dir"),
            title=args.get("title", ""),
            denoise=bool(args.get("denoise", True)),
            target_lufs=float(args.get("target_lufs", -14.0)),
            remove_silence=bool(args.get("remove_silence", True)),
            silence_db=float(args.get("silence_db", -32.0)),
            min_silence_sec=float(args.get("min_silence_sec", 0.45)),
            pad_sec=float(args.get("pad_sec", 0.10)),
            transcribe=bool(args.get("transcribe", True)),
            whisper_model=args.get("whisper_model"),
            jump_cut_zoom=bool(args.get("jump_cut_zoom", True)),
            burn_captions_track=bool(args.get("burn_captions_track", True)),
            motion_overlays=args.get("motion_overlays"),
            render=bool(args.get("render", False)),
            open_studio=bool(args.get("open_studio", False)),
        ),
        "openfilm_inspect_project": lambda args: _require_service(services, "openfilm_inspect_project")(
            project_id=args.get("project_id"),
            film_dir=args.get("film_dir"),
            target=args.get("target"),
            full=bool(args.get("full", False)),
            loudness=args.get("loudness"),
        ),
        "openfilm_transcribe_video": lambda args: _require_service(services, "openfilm_transcribe_video")(
            source_video=args["source_video"],
            output_srt=args.get("output_srt"),
            output_vtt=args.get("output_vtt"),
            whisper_model=args.get("whisper_model"),
        ),
        # Vibe-Motion Animated Asset Library tools
        "motion_list_assets": lambda args: _require_service(services, "motion_list_assets")(
            category=args.get("category"),
            query=args.get("query", ""),
            include_templates=bool(args.get("include_templates", True)),
            limit=args.get("limit", 50),
        ),
        "motion_create_asset": lambda args: _require_service(services, "motion_create_asset")(
            name=args["name"],
            template_id=args["template_id"],
            category=args.get("category"),
            description=args.get("description", ""),
            tags=args.get("tags"),
            width=args.get("width"),
            height=args.get("height"),
            duration=args.get("duration"),
            transparent_bg=bool(args.get("transparent_bg", True)),
            params=args.get("params"),
            custom_html=args.get("custom_html", ""),
        ),
        "motion_export_openfilm_page": lambda args: _require_service(services, "motion_export_openfilm_page")(
            asset_id=args["asset_id"],
            film_dir=args.get("film_dir"),
            project_id=args.get("project_id"),
            filename=args.get("filename"),
        ),
        # Account Diagnosis tools
        "list_diagnosis_accounts": lambda args: _require_service(services, "list_diagnosis_accounts")(
            target_type=args.get("target_type", "all"),
            include_reports=bool(args.get("include_reports", True)),
            report_limit=args.get("report_limit", 10),
        ),
        "get_account_diagnosis_facts": lambda args: _require_service(services, "get_account_diagnosis_facts")(
            target_type=args["target_type"],
            target_id=args["target_id"],
        ),
        "run_account_diagnosis": lambda args: _require_service(services, "run_account_diagnosis")(
            target_type=args.get("target_type"),
            target_id=args.get("target_id"),
            report_id=args.get("report_id"),
            report=args.get("report"),
        ),
    }
