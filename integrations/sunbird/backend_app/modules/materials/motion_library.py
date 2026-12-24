"""Authentic Vibe-Motion parametric OpenFilm animation asset library.

Faithfully replicates core visual techniques from https://github.com/vibe-motion/skills
as 100% self-contained, deterministic OpenFilm `window.film` HTML pages:
  1. ruler-progress   — vibe-motion/ruler-progress-render (3D tilted brutalist color-morphing ruler + 2-phase camera tracking)
  2. light-spotlight  — vibe-motion/light-spotlight-render (SVG feGaussianBlur glow + conical swinging lamp mask)
  3. fisheye-focus    — vibe-motion/fisheye-motion (real WebGL barrel distortion + dual-sinusoidal moire + highlighter sweep)
  4. claude-typer     — vibe-motion/claude-typer (3D tilted camera-sweeping Claude Code CLI prompt & tool execution)
  5. vinyl-player     — vibe-motion/remotion-vinyl-player (tactile spinning grooved vinyl turntable + marquee title + transport)
  6. candlestick-kline — vibe-motion/remotion-candlestick (high-DPI dark trading terminal Canvas OHLC candlestick chart)
  7. wechat-chat      — vibe-motion/wechat-2d-render (pixel-accurate WeChat 2D chat pop-in + streaming replies + auto scroll)
  8. chladni-cosmic   — vibe-motion/3d-chladni-render (3D Chladni acoustic nodal surface glowing particle sculpture)
"""

import html
import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path

from backend_app.common.database import connect

PRESET_SCHEMA_VERSION = 2

VALID_CATEGORIES = {
    "ruler",
    "spotlight",
    "fisheye",
    "terminal",
    "vinyl",
    "finance",
    "chat",
    "particles",
    "data",
    "compare",
    "callout",
    "3d_card",
    "lens",
    "custom",
}

SLUG_RE = re.compile(r"[^a-z0-9_-]+")


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def _new_id():
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d")
    return f"motion_{stamp}_{uuid.uuid4().hex[:8]}"


def _esc(val):
    return html.escape(str(val if val is not None else ""))


def _safe_color(val, default="#ff5a4f"):
    text = str(val or "").strip()
    if re.fullmatch(r"#[0-9a-fA-F]{3,8}", text):
        return text
    return default


def _json_dumps(val):
    return json.dumps(val, ensure_ascii=False)


def _json_loads(raw, fallback):
    if raw is None or raw == "":
        return fallback
    if not isinstance(raw, str):
        return raw
    try:
        return json.loads(raw)
    except Exception:
        return fallback


def _js_str(val):
    return json.dumps(str(val if val is not None else ""), ensure_ascii=False)


# ---------- Authentic Vibe-Motion Template Registry ----------

MOTION_TEMPLATES = [
    {
        "id": "ruler-progress",
        "name": "3D 刻度进度尺",
        "category": "ruler",
        "inspired_by": "vibe-motion/ruler-progress-render",
        "description": "1:1 复刻 ruler-progress-animator：3D 透视倾斜粗描边尺身、蓝→珊瑚→赤红热力渐变、两段推进与相机推拉跟随、clip-path 文字揭示。",
        "default_width": 1280,
        "default_height": 720,
        "default_duration": 5.5,
        "default_transparent": False,
        "fields": [
            {"key": "labelText", "label": "揭示大字", "type": "text", "default": "vibe-motion"},
            {"key": "phaseOneTarget", "label": "一阶段锚点(%)", "type": "number", "default": 66},
            {"key": "phaseThreeTarget", "label": "终值目标(%)", "type": "number", "default": 96},
            {"key": "bgColor", "label": "舞台底色", "type": "color", "default": "#f4f6fb"},
        ],
    },
    {
        "id": "light-spotlight",
        "name": "聚光灯扫字 Reveal",
        "category": "spotlight",
        "inspired_by": "vibe-motion/light-spotlight-render",
        "description": "1:1 复刻 light-spotlight-render：SVG 锥形灯罩遮罩 + 垂直高斯辉光滤镜，钟摆式聚光灯扫过粗体等宽展示文字。",
        "default_width": 1280,
        "default_height": 720,
        "default_duration": 4.8,
        "default_transparent": False,
        "fields": [
            {"key": "labelText", "label": "聚光灯文字", "type": "text", "default": "SUNBIRD"},
            {"key": "subText", "label": "底部小标", "type": "text", "default": "VIBE MOTION · SPOTLIGHT REVEAL"},
            {"key": "swingAngle", "label": "摆动角度(°)", "type": "number", "default": 36},
            {"key": "lampScale", "label": "光束宽度倍率", "type": "number", "default": 5.6},
            {"key": "maskColor", "label": "高光束色", "type": "color", "default": "#fff4d6"},
            {"key": "bgColor", "label": "暗场背景", "type": "color", "default": "#090b10"},
        ],
    },
    {
        "id": "fisheye-focus",
        "name": "WebGL 鱼眼屏摄聚焦",
        "category": "fisheye",
        "inspired_by": "vibe-motion/fisheye-motion",
        "description": "1:1 复刻 FisheyeRenderer.js 真实 WebGL Shader：桶形光学畸变 + 弯曲/固定双频摩尔纹干涉 + 径向暗角 + 随镜弯曲的荧光黄滑入标注。",
        "default_width": 1280,
        "default_height": 720,
        "default_duration": 5.0,
        "default_transparent": False,
        "fields": [
            {"key": "docTitle", "label": "屏摄页面标题", "type": "text", "default": "为什么 90% 的 AI 口播视频没人看完？"},
            {"key": "line1", "label": "正文第一行", "type": "text", "default": "我们在 120 条实测样本里发现，决定 5 秒留存的不是剪辑特效，"},
            {"key": "highlightLine", "label": "荧光聚焦重点句", "type": "text", "default": "而是前 3 秒有没有拿出可核对的真实数据出处。"},
            {"key": "line3", "label": "正文第三行", "type": "text", "default": "当结论自带证据链路时，完播率与点赞中位数平均抬升 3.2 倍。"},
            {"key": "strength", "label": "鱼眼畸变强度", "type": "number", "default": 1.65},
            {"key": "moireIntensity", "label": "摩尔纹强度(0-1)", "type": "number", "default": 0.28},
            {"key": "highlightColor", "label": "荧光标注色", "type": "color", "default": "#ffe200"},
        ],
    },
    {
        "id": "claude-typer",
        "name": "3D 倾角 Claude 打字机",
        "category": "terminal",
        "inspired_by": "vibe-motion/claude-typer",
        "description": "1:1 复刻 claude-typer：带 3D 镜头缓扫倾角（9.2° → -2.2° / 10.5°）的 Claude Code CLI 界面、Prompt 逐字敲入与工具调用回显。",
        "default_width": 1080,
        "default_height": 1080,
        "default_duration": 6.0,
        "default_transparent": True,
        "fields": [
            {"key": "modelName", "label": "模型标识", "type": "text", "default": "Claude Sonnet 4 · Sunbird MCP"},
            {"key": "prompt", "label": "输入提示词", "type": "textarea", "default": "根据近 30 天账号诊断报告，拆解一条 5 秒完播率最高的选题，生成口播稿并导出到 OpenFilm 工程。"},
            {"key": "toolLine", "label": "工具调用状态", "type": "text", "default": "search_creation_context → export_production_handoff (0.8s)"},
            {"key": "resultLine", "label": "执行结果摘要", "type": "text", "default": "已生成 5 段口播意群 + 3 个可核对证据卡，写入 film/pages/"},
            {"key": "accent", "label": "品牌陶土色", "type": "color", "default": "#da7756"},
        ],
    },
    {
        "id": "vinyl-player",
        "name": "拟物黑胶唱片机",
        "category": "vinyl",
        "inspired_by": "vibe-motion/remotion-vinyl-player",
        "description": "1:1 复刻 VinylPlayer.tsx：纹理沟槽黑胶匀速旋转 + 镜面高光 + 唱臂 + 无缝跑马灯曲名 + 播放进度条与控件。",
        "default_width": 1080,
        "default_height": 1080,
        "default_duration": 8.0,
        "default_transparent": False,
        "fields": [
            {"key": "songTitle", "label": "标题 / 播客单集名", "type": "text", "default": "EP.14 用证据做内容：从 0 到 1 搭 AI 创作闭环"},
            {"key": "artistName", "label": "创作者 / 副标题", "type": "text", "default": "Sunbird Radio · 太阳鸟内容实验室"},
            {"key": "coverAccent", "label": "唱片封套主色", "type": "color", "default": "#ff5a4f"},
            {"key": "bgColor", "label": "舞台背景色", "type": "color", "default": "#0b1011"},
        ],
    },
    {
        "id": "candlestick-kline",
        "name": "金融交易终端 K 线图",
        "category": "finance",
        "inspired_by": "vibe-motion/remotion-candlestick",
        "description": "1:1 复刻 remotion-candlestick：深炭交易终端 Canvas 高清逐帧绘制、红空心阳线/绿实心阴线逐根生长、均线流光与实时报价。",
        "default_width": 1280,
        "default_height": 720,
        "default_duration": 6.5,
        "default_transparent": False,
        "fields": [
            {"key": "symbol", "label": "标的名称", "type": "text", "default": "S&P 500 · AI INDEX"},
            {"key": "subtitle", "label": "周期副标", "type": "text", "default": "过去 40 周 · 资金与情绪共振趋势"},
            {"key": "startPrice", "label": "起始点位", "type": "number", "default": 4200},
            {"key": "endPrice", "label": "目标点位", "type": "number", "default": 6180},
            {"key": "callout", "label": "关键拐点标注", "type": "text", "default": "突破前高 +47.1%"},
        ],
    },
    {
        "id": "wechat-chat",
        "name": "微信 2D 对话动效",
        "category": "chat",
        "inspired_by": "vibe-motion/wechat-2d-render",
        "description": "1:1 复刻 sxhzju/wechat-2d：像素级微信聊天界面、#95ec69 绿气泡与白气泡弹簧弹出、对方流式打字回复与自动上滚。",
        "default_width": 720,
        "default_height": 1280,
        "default_duration": 7.5,
        "default_transparent": False,
        "fields": [
            {"key": "partnerName", "label": "对方昵称", "type": "text", "default": "太阳鸟 Agent"},
            {"key": "timestamp", "label": "时间戳", "type": "text", "default": "22:18"},
            {
                "key": "dialogue",
                "label": "对话脚本（每行用 我: 或 对方: 开头）",
                "type": "textarea",
                "default": "我: 帮我看下昨天那条视频为什么 5 秒完播掉了？\n对方: 已比对近 30 天样本：前 3 秒铺垫太长，第 2 秒跳出率比均值高 11%。\n我: 下一条怎么改？\n对方: 开头直接丢出实测数字对比卡，我已帮你把 OpenFilm 页面放进工程了。",
            },
        ],
    },
    {
        "id": "chladni-cosmic",
        "name": "3D 克拉尼声学粒子",
        "category": "particles",
        "inspired_by": "vibe-motion/3d-chladni-render",
        "description": "复刻 3D-Chladni 宇宙网粒子美学：2600 颗 3D 声学驻波节线粒子随谐波模态平滑变形、加色辉光与三维环绕旋转。",
        "default_width": 1080,
        "default_height": 1080,
        "default_duration": 7.0,
        "default_transparent": False,
        "fields": [
            {"key": "title", "label": "顶部标语", "type": "text", "default": "RESONANCE · 声学共振"},
            {"key": "modeN", "label": "谐波模态 N", "type": "number", "default": 3},
            {"key": "modeM", "label": "谐波模态 M", "type": "number", "default": 5},
            {"key": "primaryColor", "label": "主辉光色", "type": "color", "default": "#38bdf8"},
            {"key": "secondaryColor", "label": "次辉光色", "type": "color", "default": "#ff5a4f"},
        ],
    },
]

TEMPLATE_BY_ID = {t["id"]: t for t in MOTION_TEMPLATES}


def _merge_defaults(template_id, params):
    tpl = TEMPLATE_BY_ID.get(template_id)
    merged = {}
    if tpl:
        for field in tpl["fields"]:
            merged[field["key"]] = field["default"]
    if isinstance(params, dict):
        for k, v in params.items():
            if v is not None:
                merged[k] = v
    return merged


# ---------- Shared Preview & OpenFilm Runtime Tail ----------

def _preview_runtime_script(duration):
    return f"""
(function(){{
  var m = /t=([\\d.]+)/.exec(location.hash);
  if (m) {{ frame(parseFloat(m[1])); return; }}
  var dur = {float(duration):.3f};
  var playing = true;
  var startTs = performance.now();
  function loop(now) {{
    if (!playing) return;
    var t = ((now - startTs) / 1000) % dur;
    frame(t);
    requestAnimationFrame(loop);
  }}
  window.addEventListener('message', function(ev) {{
    var d = ev.data || {{}};
    if (d.type === 'motion:seek' && typeof d.t === 'number') {{
      playing = false;
      frame(d.t);
    }} else if (d.type === 'motion:play') {{
      playing = true;
      startTs = performance.now() - (Number(d.t || 0) * 1000);
      requestAnimationFrame(loop);
    }} else if (d.type === 'motion:pause') {{
      playing = false;
    }}
  }});
  requestAnimationFrame(loop);
}})();
"""


def _openfilm_hash_script():
    return "(function(){ var m=/t=([\\d.]+)/.exec(location.hash); if(m) frame(parseFloat(m[1])); })();"


# ---------- 1. Authentic Ruler Progress Render (sxhzju/ruler-progress-animator) ----------

def _render_ruler_progress(params, width, height, duration, transparent, preview_autoplay):
    label_text = str(params.get("labelText") or params.get("label") or "vibe-motion")
    phase1 = max(10.0, min(90.0, float(params.get("phaseOneTarget", params.get("endValue", 66)) or 66)))
    phase3 = max(phase1, min(100.0, float(params.get("phaseThreeTarget", 96) or 96)))
    bg_color = "transparent" if transparent else _safe_color(params.get("bgColor"), "#f4f6fb")
    tail = _preview_runtime_script(duration) if preview_autoplay else _openfilm_hash_script()

    ticks_html = "".join(
        f'<div class="tick {"long" if (v in (0, 25, 50, 75, 100) or idx % 4 == 0) else ""}" style="left:{v}%"></div>'
        for idx, v in enumerate(range(0, 101, 2))
    )
    majors_html = "".join(
        f'<div class="major-lbl" style="left:{v}%">{v}%</div>'
        for v in (0, 25, 50, 75, 100)
    )

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px; overflow: hidden; background: {bg_color};
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "PingFang SC", "Inter", sans-serif;
    -webkit-font-smoothing: antialiased;
  }}
  .camera {{
    position: absolute; inset: 0; display: flex; align-items: center; justify-content: center;
    padding: 8%; transform-origin: 50% 50%; will-change: transform;
  }}
  .stage-w {{ width: 100%; max-width: 920px; padding-bottom: 52px; perspective: 1100px; }}
  .tilt-box {{ position: relative; transform-style: preserve-3d; transform-origin: center center; }}
  .ruler-body {{
    position: relative; height: 92px; border-radius: 24px; padding: 0 40px;
    box-shadow: inset 0 0 0 5px rgba(0,0,0,0.92), 0 0 0 1px rgba(0,0,0,0.12), 0 16px 34px rgba(15,23,42,0.16);
  }}
  .sheen {{
    position: absolute; inset: 0; border-radius: 24px; pointer-events: none; mix-blend-mode: screen;
  }}
  .ticks-layer {{ position: absolute; left: 40px; right: 40px; top: 10px; bottom: 10px; }}
  .tick {{
    position: absolute; bottom: 0; width: 2.5px; height: 15px; border-radius: 99px;
    background: rgba(0,0,0,0.8); transform: translateX(-50%);
  }}
  .tick.long {{ height: 24px; width: 3px; background: rgba(0,0,0,0.92); }}
  .anchor-line {{
    position: absolute; top: 10px; bottom: 10px; width: 4px;
    background: repeating-linear-gradient(180deg, rgba(0,0,0,0.98) 0 7px, rgba(0,0,0,0.2) 7px 12px);
    box-shadow: 0 0 8px rgba(0,0,0,0.55); transform-origin: 50% 100%;
  }}
  .handle-wrap {{
    position: absolute; top: 50%; height: 98px; width: 28px;
    transform: translateY(-50%); z-index: 20;
  }}
  .handle-pill {{
    position: absolute; inset: 0; border-radius: 10px;
    box-shadow: inset 0 0 0 3.5px #000, 0 4px 12px rgba(0,0,0,0.22);
  }}
  .cursor-pct {{
    position: absolute; bottom: calc(100% + 14px); left: 50%;
    white-space: nowrap; font-size: 62px; font-weight: 900; letter-spacing: -0.03em;
    font-variant-numeric: tabular-nums;
    text-shadow: 0 3px 10px rgba(15,23,42,0.22); transform-origin: center bottom;
  }}
  .anchor-pct {{
    position: absolute; bottom: calc(100% + 14px); white-space: nowrap;
    font-size: 58px; font-weight: 900; letter-spacing: -0.03em; color: rgba(0,0,0,0.95);
    text-shadow: 0 2px 8px rgba(15,23,42,0.24); transform-origin: center bottom;
  }}
  .reveal-band {{
    position: absolute; bottom: calc(100% + 14px); left: 0; right: 0; height: 78px; z-index: 10;
    pointer-events: none;
  }}
  .reveal-label {{
    position: absolute; white-space: nowrap; font-size: 58px; font-weight: 900;
    letter-spacing: -0.025em; color: #0b0f19; transform: translateX(-50%);
    text-shadow: 0 2px 8px rgba(15,23,42,0.18);
  }}
  .major-row {{
    position: relative; margin-top: 18px; height: 30px; left: 40px; width: calc(100% - 80px);
    font-size: 22px; font-weight: 700; letter-spacing: -0.015em; color: rgba(15,23,42,0.88);
    font-variant-numeric: tabular-nums;
  }}
  .major-lbl {{ position: absolute; transform: translateX(-50%); white-space: nowrap; }}
</style>
</head>
<body>
  <div class="camera" id="camera">
    <div class="stage-w">
      <div class="tilt-box" id="tiltBox">
        <div class="ruler-body" id="rulerBody">
          <div class="sheen" id="sheen"></div>
          <div class="ticks-layer">
            {ticks_html}
            <div class="anchor-line" id="anchorLine"></div>
            <div class="handle-wrap" id="handleWrap">
              <div class="handle-pill" id="handlePill"></div>
              <div class="cursor-pct" id="cursorPct">0%</div>
            </div>
            <div class="anchor-pct" id="anchorPct">{int(round(phase1))}%</div>
            <div class="reveal-band" id="revealBand">
              <div class="reveal-label" id="revealLabel">{_esc(label_text)}</div>
            </div>
          </div>
        </div>
        <div class="major-row">{majors_html}</div>
      </div>
    </div>
  </div>
<script>
window.film = {{ width: {width}, height: {height}, duration: {float(duration):.3f}, ready: true, frame: frame }};
var dur = {float(duration):.3f};
var p1Target = {phase1:.2f};
var p3Target = {phase3:.2f};
function clamp(v, a, b) {{ return Math.min(b, Math.max(a, v)); }}
function lerp(a, b, t) {{ return a + (b - a) * clamp(t, 0, 1); }}
function smoothstep(t) {{ var x = clamp(t, 0, 1); return x * x * (3 - 2 * x); }}
function easeOutPow(t, p) {{ return 1 - Math.pow(1 - clamp(t, 0, 1), p); }}
function hexToRgb(h) {{
  var n = h.replace('#', '');
  return [parseInt(n.slice(0,2),16), parseInt(n.slice(2,4),16), parseInt(n.slice(4,6),16)];
}}
function mixHex(a, b, r) {{
  var c1 = hexToRgb(a), c2 = hexToRgb(b), t = clamp(r, 0, 1);
  function hx(x) {{ return Math.round(x).toString(16).padStart(2, '0'); }}
  return '#' + hx(c1[0]+(c2[0]-c1[0])*t) + hx(c1[1]+(c2[1]-c1[1])*t) + hx(c1[2]+(c2[2]-c1[2])*t);
}}
function toAnchoredColor(ratio, anchorRatio) {{
  var sr = clamp(ratio, 0, 1), sa = clamp(anchorRatio, 0.05, 0.95);
  if (sr <= sa) return mixHex('#1d4ed8', '#dd6c67', smoothstep(sr / sa));
  var tRaw = clamp((sr - sa) / (1 - sa), 0, 1);
  var t = Math.pow(tRaw, 1.9);
  var boostT = clamp((tRaw - 0.78) / 0.22, 0, 1);
  var warm = mixHex('#ff3b1f', '#ff2a12', smoothstep(boostT));
  return mixHex('#dd6c67', warm, t);
}}

var cameraEl = document.getElementById('camera');
var tiltBox = document.getElementById('tiltBox');
var rulerBody = document.getElementById('rulerBody');
var sheenEl = document.getElementById('sheen');
var anchorLine = document.getElementById('anchorLine');
var anchorPct = document.getElementById('anchorPct');
var handleWrap = document.getElementById('handleWrap');
var handlePill = document.getElementById('handlePill');
var cursorPct = document.getElementById('cursorPct');
var revealBand = document.getElementById('revealBand');
var revealLabel = document.getElementById('revealLabel');

var anchorRatio = p1Target / 100;
anchorLine.style.left = p1Target + '%';
anchorPct.style.left = p1Target + '%';
revealLabel.style.left = (p1Target * 0.5) + '%';

function frame(t) {{
  var prog = clamp(t / dur, 0, 1);
  var p1End = dur * 0.44;
  var p2End = dur * 0.58;
  var p1Prog = t <= p1End ? clamp(t / p1End, 0, 1) : 1;
  var p3Prog = t < p2End ? 0 : clamp((t - p2End) / Math.max(0.01, dur - p2End), 0, 1);
  var p3Move = clamp(p3Prog / 0.66, 0, 1);

  var handleLeft;
  if (t <= p1End) {{
    handleLeft = p1Target * easeOutPow(p1Prog, 2.6);
  }} else if (t <= p2End) {{
    handleLeft = p1Target;
  }} else {{
    handleLeft = p1Target + (p3Target - p1Target) * easeOutPow(p3Move, 3);
  }}

  var handleRatio = clamp(handleLeft / 100, 0, 1);
  var camPull = smoothstep(p1Prog);
  var reengageStart = p1End + (p2End - p1End) * 0.66;
  var reengageEnd = p2End + (dur - p2End) * 0.66;
  var camReengage = t < reengageStart ? 0 : smoothstep(clamp((t - reengageStart) / Math.max(0.01, reengageEnd - reengageStart), 0, 1));
  var camScale = lerp(1.34, 1.0, camPull) * lerp(1.0, 1.16, camReengage);
  var followW = 1 - camPull;
  var camX = (0.5 - handleRatio) * 380 * followW + (0.5 - clamp((handleLeft - 2 * smoothstep(p3Move)) / 100, 0, 1)) * 280 * camReengage;
  cameraEl.style.transform = 'translate3d(' + camX.toFixed(2) + 'px, 0, 0) scale(' + camScale.toFixed(4) + ')';

  var phase = prog * Math.PI * 2;
  var rotY = lerp(20, 0, p1Prog);
  var rotX = Math.cos(phase + Math.PI * 0.1) * 4.25;
  var ty = Math.sin(phase * 2 - Math.PI * 0.25) * 3.5;
  var sc = 1 + Math.cos(phase) * 0.006;
  tiltBox.style.transform = 'translateY(' + ty.toFixed(2) + 'px) rotateX(' + rotX.toFixed(2) + 'deg) rotateY(' + rotY.toFixed(2) + 'deg) scale(' + sc.toFixed(4) + ')';
  tiltBox.style.filter = 'drop-shadow(0 ' + (20 + Math.abs(rotX) * 1.3).toFixed(1) + 'px ' + (24 + Math.abs(rotY) * 1.8).toFixed(1) + 'px rgba(15,23,42,0.22))';

  var col = toAnchoredColor(handleRatio, anchorRatio);
  rulerBody.style.background = 'linear-gradient(180deg, ' + mixHex(col, '#000000', 0.26) + ' 0%, ' + mixHex(col, '#0f172a', 0.10) + ' 100%)';
  handlePill.style.background = 'linear-gradient(180deg, ' + mixHex(col, '#000000', 0.18) + ' 0%, ' + mixHex(col, '#0f172a', 0.14) + ' 100%)';
  sheenEl.style.background = 'linear-gradient(' + (112 + rotY * 2.2).toFixed(1) + 'deg, rgba(255,255,255,0.28) 0%, rgba(255,255,255,0.08) 34%, rgba(255,255,255,0) 60%)';

  handleWrap.style.left = 'calc(' + handleLeft.toFixed(3) + '% - 14px)';
  cursorPct.textContent = Math.round(handleLeft) + '%';
  cursorPct.style.color = col;

  var anchorReveal = smoothstep(clamp(p3Prog / 0.22, 0, 1));
  anchorLine.style.opacity = anchorReveal;
  anchorLine.style.transform = 'translateX(-50%) scaleY(' + lerp(0.3, 1, anchorReveal).toFixed(3) + ')';
  anchorPct.style.opacity = anchorReveal;
  anchorPct.style.transform = 'translateX(-50%) translateY(' + (10 - anchorReveal * 10).toFixed(1) + 'px) scale(' + lerp(0.92, 1, anchorReveal).toFixed(3) + ')';

  var dist = Math.abs(handleLeft - p1Target);
  var overlapW = clamp(1 - dist / 9, 0, 1) * anchorReveal * (1 - smoothstep(p3Move) * 0.15);
  var shiftX = lerp(0, (handleLeft >= p1Target ? 36 : -36), overlapW);
  cursorPct.style.transform = 'translateX(calc(-50% + ' + shiftX.toFixed(1) + 'px)) translateY(' + lerp(0, -6, overlapW).toFixed(1) + 'px)';
  revealBand.style.clipPath = 'inset(0 ' + (100 - handleLeft).toFixed(2) + '% 0 0)';
}}
frame(0);
{tail}
</script>
</body>
</html>"""


# ---------- 2. Authentic Light Spotlight Render (vibe-motion/light-spotlight-render) ----------

def _render_light_spotlight(params, width, height, duration, transparent, preview_autoplay):
    label = _esc(params.get("labelText", "SUNBIRD"))
    sub = _esc(params.get("subText", "VIBE MOTION · SPOTLIGHT REVEAL"))
    swing = max(10.0, min(65.0, float(params.get("swingAngle", 36) or 36)))
    lamp_scale = max(2.0, min(10.0, float(params.get("lampScale", 5.6) or 5.6)))
    mask_color = _safe_color(params.get("maskColor"), "#fff4d6")
    bg_color = "transparent" if transparent else _safe_color(params.get("bgColor"), "#090b10")
    tail = _preview_runtime_script(duration) if preview_autoplay else _openfilm_hash_script()

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px; overflow: hidden; background: {bg_color};
    display: flex; align-items: center; justify-content: center;
    font-family: "JetBrains Mono", "SF Mono", ui-monospace, Menlo, "PingFang SC", monospace;
  }}
  svg {{ width: 100%; height: 100%; display: block; overflow: visible; }}
</style>
</head>
<body>
  <svg id="mainSVG" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 450" preserveAspectRatio="xMidYMid meet">
    <defs>
      <filter id="glow" x="-100%" y="-100%" width="550%" height="550%">
        <feGaussianBlur stdDeviation="0 19" result="coloredBlur"></feGaussianBlur>
        <feOffset dx="0" dy="0" result="offsetblur"></feOffset>
        <feFlood flood-color="{mask_color}" flood-opacity="0.72"></feFlood>
        <feComposite in2="offsetblur" operator="in"></feComposite>
        <feMerge>
          <feMergeNode></feMergeNode>
          <feMergeNode in="SourceGraphic"></feMergeNode>
        </feMerge>
      </filter>
      <linearGradient id="beamGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="{mask_color}" stop-opacity="0.28"/>
        <stop offset="55%" stop-color="{mask_color}" stop-opacity="0.09"/>
        <stop offset="100%" stop-color="{mask_color}" stop-opacity="0"/>
      </linearGradient>
      <mask id="lightMask">
        <g id="lampGroup">
          <path
            d="m383,225.25l-29.1,37.09c-1.06,1.34-.1,3.31,1.61,3.31h88.99c1.71,0,2.67-1.97,1.61-3.31l-29.1-37.09c-8.65-11.03-25.35-11.03-34,0Z"
            fill="#ffffff"
            transform="translate(400 205) scale({lamp_scale:.2f}) translate(-400 -205)"
          ></path>
        </g>
      </mask>
    </defs>

    <!-- Volumetric light beam haze -->
    <g id="beamHaze">
      <path
        d="m383,225.25l-29.1,37.09c-1.06,1.34-.1,3.31,1.61,3.31h88.99c1.71,0,2.67-1.97,1.61-3.31l-29.1-37.09c-8.65-11.03-25.35-11.03-34,0Z"
        fill="url(#beamGrad)"
        transform="translate(400 205) scale({lamp_scale:.2f}) translate(-400 -205)"
      ></path>
      <line x1="400" y1="-40" x2="400" y2="54" stroke="rgba(255,255,255,0.22)" stroke-width="2" />
      <path d="M380 54 L420 54 L434 74 L366 74 Z" fill="#1e2430" stroke="rgba(255,255,255,0.2)" stroke-width="1.5"/>
      <ellipse cx="400" cy="74" rx="28" ry="5" fill="{mask_color}" opacity="0.88" />
    </g>

    <!-- Base unlit typography -->
    <g fill="#1c222e">
      <text x="400" y="255" text-anchor="middle" dominant-baseline="middle"
        font-size="114" font-weight="800" letter-spacing="-4.5">{label}</text>
      <text x="400" y="346" text-anchor="middle" dominant-baseline="middle"
        font-size="16" font-weight="700" letter-spacing="5">{sub}</text>
    </g>

    <!-- Illuminated masked glow typography -->
    <g mask="url(#lightMask)">
      <g filter="url(#glow)" fill="{mask_color}">
        <text x="400" y="255" text-anchor="middle" dominant-baseline="middle"
          font-size="114" font-weight="800" letter-spacing="-4.5">{label}</text>
      </g>
      <g fill="{mask_color}">
        <text x="400" y="255" text-anchor="middle" dominant-baseline="middle"
          font-size="114" font-weight="800" letter-spacing="-4.5">{label}</text>
        <text x="400" y="346" text-anchor="middle" dominant-baseline="middle"
          font-size="16" font-weight="700" letter-spacing="5" opacity="0.92">{sub}</text>
      </g>
    </g>
  </svg>
<script>
window.film = {{ width: {width}, height: {height}, duration: {float(duration):.3f}, ready: true, frame: frame }};
var dur = {float(duration):.3f};
var maxAng = {swing:.2f};
var lampGroup = document.getElementById('lampGroup');
var beamHaze = document.getElementById('beamHaze');
function frame(t) {{
  var angle = -maxAng * Math.cos((t / dur) * Math.PI * 2);
  var tf = 'rotate(' + angle.toFixed(3) + ' 400 58)';
  lampGroup.setAttribute('transform', tf);
  beamHaze.setAttribute('transform', tf);
}}
frame(0);
{tail}
</script>
</body>
</html>"""


# ---------- 3. Authentic WebGL Fisheye Screen-Photo (vibe-motion/fisheye-motion FisheyeRenderer.js) ----------

def _render_fisheye_focus(params, width, height, duration, transparent, preview_autoplay):
    doc_title = str(params.get("docTitle") or params.get("focusLabel") or "为什么 90% 的 AI 口播视频没人看完？")
    line1 = str(params.get("line1") or "我们在 120 条实测样本里发现，决定 5 秒留存的不是剪辑特效，")
    hl_line = str(params.get("highlightLine") or params.get("focusDetail") or "而是前 3 秒有没有拿出可核对的真实数据出处。")
    line3 = str(params.get("line3") or "当结论自带证据链路时，完播率与点赞中位数平均抬升 3.2 倍。")
    strength = max(0.0, min(3.5, float(params.get("strength", 1.65) or 1.65)))
    moire = max(0.0, min(0.7, float(params.get("moireIntensity", 0.28) or 0.28)))
    hl_color = _safe_color(params.get("highlightColor") or params.get("accent"), "#ffe200")
    tail = _preview_runtime_script(duration) if preview_autoplay else _openfilm_hash_script()

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: {width}px; height: {height}px; overflow: hidden; background: #05070c; }}
  canvas {{ width: 100%; height: 100%; display: block; }}
</style>
</head>
<body>
<canvas id="glCanvas" width="{width}" height="{height}"></canvas>
<script>
window.film = {{ width: {width}, height: {height}, duration: {float(duration):.3f}, ready: true, frame: frame }};
var W = {width}, H = {height}, dur = {float(duration):.3f};
var DOC_TITLE = {_js_str(doc_title)};
var LINE1 = {_js_str(line1)};
var HL_LINE = {_js_str(hl_line)};
var LINE3 = {_js_str(line3)};
var STRENGTH = {strength:.3f};
var MOIRE = {moire:.3f};
var HL_HEX = {_js_str(hl_color)};

// 1. Render crisp high-resolution editorial document onto an offscreen canvas texture
var src = document.createElement('canvas');
src.width = W; src.height = H;
var ctx = src.getContext('2d');
ctx.fillStyle = '#f6f5f0';
ctx.fillRect(0, 0, W, H);
// Subtle editorial paper grid
ctx.strokeStyle = 'rgba(15,23,42,0.045)';
ctx.lineWidth = 1;
for (var gx = 0; gx < W; gx += 48) {{ ctx.beginPath(); ctx.moveTo(gx, 0); ctx.lineTo(gx, H); ctx.stroke(); }}
for (var gy = 0; gy < H; gy += 48) {{ ctx.beginPath(); ctx.moveTo(0, gy); ctx.lineTo(W, gy); ctx.stroke(); }}

// Editorial masthead
var padX = Math.round(W * 0.11);
var curY = Math.round(H * 0.15);
ctx.fillStyle = '#64748b';
ctx.font = '700 ' + Math.round(W * 0.017) + 'px -apple-system, "SF Mono", monospace';
ctx.fillText('SUNBIRD RESEARCH REPORT  ·  VOL. 2026-12  ·  EVIDENCE BRIEF', padX, curY);
ctx.fillStyle = '#0f172a';
ctx.fillRect(padX, curY + 14, W - padX * 2, 3);

// Title
curY += Math.round(H * 0.10);
ctx.fillStyle = '#0f172a';
ctx.font = '900 ' + Math.round(W * 0.041) + 'px -apple-system, "PingFang SC", sans-serif';
ctx.fillText(DOC_TITLE, padX, curY, W - padX * 2);

// Body lines
var bodySize = Math.round(W * 0.029);
var lineGap = Math.round(bodySize * 2.05);
ctx.font = '500 ' + bodySize + 'px -apple-system, "PingFang SC", sans-serif';
ctx.fillStyle = '#334155';
curY += Math.round(H * 0.12);
ctx.fillText(LINE1, padX, curY, W - padX * 2);

curY += lineGap;
var hlY = curY;
ctx.font = '800 ' + bodySize + 'px -apple-system, "PingFang SC", sans-serif';
ctx.fillStyle = '#090d16';
ctx.fillText(HL_LINE, padX, hlY, W - padX * 2);
var hlMetrics = ctx.measureText(HL_LINE);
var hlWidth = Math.min(W - padX * 2, hlMetrics.width);

curY += lineGap;
ctx.font = '500 ' + bodySize + 'px -apple-system, "PingFang SC", sans-serif';
ctx.fillStyle = '#334155';
ctx.fillText(LINE3, padX, curY, W - padX * 2);

// Footnote metrics bar
curY += Math.round(H * 0.14);
ctx.fillStyle = '#e2e8f0';
ctx.fillRect(padX, curY, W - padX * 2, 2);
ctx.fillStyle = '#64748b';
ctx.font = '600 ' + Math.round(W * 0.016) + 'px -apple-system, "SF Mono", monospace';
ctx.fillText('SAMPLE N=120   |   5S RETENTION +34.8%   |   SOURCE: DOUYIN CREATOR LAB', padX, curY + 32);

// Compute normalized highlighter rect in source UV (gl y-up)
var rectX = (padX - 14) / W;
var rectW = (hlWidth + 28) / W;
var rectTopDown = (hlY - bodySize * 0.92) / H;
var rectH = (bodySize * 1.28) / H;
var rectYGl = 1.0 - rectTopDown - rectH;
var focusTargetX = Math.min(0.68, rectX + rectW * 0.45);
var focusTargetY = rectYGl + rectH * 0.5;

// 2. Authentic FisheyeRenderer.js WebGL shader
var canvas = document.getElementById('glCanvas');
var gl = canvas.getContext('webgl', {{ premultipliedAlpha: false, preserveDrawingBuffer: true }});
var VERT = 'attribute vec2 aPos; varying vec2 vUv; void main(){{ vUv = aPos * 0.5 + 0.5; gl_Position = vec4(aPos, 0.0, 1.0); }}';
var FRAG = [
  'precision highp float;',
  'varying vec2 vUv;',
  'uniform sampler2D uTex;',
  'uniform float uAspect, uStrength, uZoom, uMoireIntensity, uMoireScale, uMoireAngle;',
  'uniform float uVignette, uVignetteRadius, uVignetteSoft;',
  'uniform vec2 uFocus;',
  'uniform vec4 uRect, uRectColor;',
  'uniform float uRectMask;',
  'void main(){{',
  '  vec2 p = vUv - uFocus;',
  '  p.x *= uAspect;',
  '  float r2 = dot(p, p);',
  '  vec2 pd = p * (1.0 + uStrength * r2) / uZoom;',
  '  pd.x /= uAspect;',
  '  vec2 suv = uFocus + pd;',
  '  vec3 col;',
  '  bool inside = suv.x >= 0.0 && suv.x <= 1.0 && suv.y >= 0.0 && suv.y <= 1.0;',
  '  if (inside) {{ col = texture2D(uTex, suv).rgb; }} else {{',
  '    vec2 cuv = clamp(suv, 0.0, 1.0);',
  '    float over = length(suv - cuv) * 12.0;',
  '    col = texture2D(uTex, cuv).rgb * max(0.0, 1.0 - over);',
  '  }}',
  '  if (inside && suv.x >= uRect.x && suv.x <= uRect.x + uRect.z * uRectMask && suv.y >= uRect.y && suv.y <= uRect.y + uRect.w) {{',
  '    vec3 blended = col * uRectColor.rgb;',
  '    col = mix(col, blended, uRectColor.a);',
  '  }}',
  '  float s = sin(uMoireAngle), c = cos(uMoireAngle);',
  '  float srcCoord = -s * suv.x * uAspect + c * suv.y;',
  '  float scrCoord = -s * vUv.x * uAspect + c * vUv.y;',
  '  float l1 = sin(srcCoord * uMoireScale);',
  '  float l2 = sin(scrCoord * uMoireScale * 1.045 + 1.3);',
  '  float beat = 0.5 + 0.5 * l1 * l2;',
  '  float fine = 0.5 + 0.5 * l1;',
  '  float moire = mix(fine, beat, 0.65);',
  '  col *= 1.0 - uMoireIntensity * moire;',
  '  vec2 q = (vUv - 0.5) * vec2(uAspect, 1.0);',
  '  float fall = smoothstep(uVignetteRadius - uVignetteSoft, uVignetteRadius + uVignetteSoft, length(q));',
  '  col *= 1.0 - uVignette * fall;',
  '  gl_FragColor = vec4(col, 1.0);',
  '}}'
].join('\\n');

function hexRgb(h) {{
  var n = parseInt(h.replace('#',''), 16);
  return [((n>>16)&255)/255, ((n>>8)&255)/255, (n&255)/255];
}}
var hlRgb = hexRgb(HL_HEX);
var prog, u = {{}};
if (gl) {{
  function sh(tp, code) {{
    var s = gl.createShader(tp); gl.shaderSource(s, code); gl.compileShader(s); return s;
  }}
  prog = gl.createProgram();
  gl.attachShader(prog, sh(gl.VERTEX_SHADER, VERT));
  gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FRAG));
  gl.linkProgram(prog);
  gl.useProgram(prog);
  var buf = gl.createBuffer();
  gl.bindBuffer(gl.ARRAY_BUFFER, buf);
  gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 3,-1, -1,3]), gl.STATIC_DRAW);
  var loc = gl.getAttribLocation(prog, 'aPos');
  gl.enableVertexAttribArray(loc);
  gl.vertexAttribPointer(loc, 2, gl.FLOAT, false, 0, 0);
  var tex = gl.createTexture();
  gl.bindTexture(gl.TEXTURE_2D, tex);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, src);
  ['uAspect','uFocus','uStrength','uZoom','uMoireIntensity','uMoireScale','uMoireAngle',
   'uVignette','uVignetteRadius','uVignetteSoft','uRect','uRectColor','uRectMask'].forEach(function(k){{
    u[k] = gl.getUniformLocation(prog, k);
  }});
}}

function clamp(v,a,b){{ return Math.max(a, Math.min(b, v)); }}
function easeInOutCubic(x){{ return x < 0.5 ? 4*x*x*x : 1 - Math.pow(-2*x+2,3)/2; }}
function easeOutQuart(x){{ return 1 - Math.pow(1 - x, 4); }}

function frame(t) {{
  var pFocus = easeInOutCubic(clamp((t - 0.35) / (dur * 0.36), 0, 1));
  var pMask = easeOutQuart(clamp((t - dur * 0.42) / (dur * 0.24), 0, 1));
  var fx = 0.28 + (focusTargetX - 0.28) * pFocus;
  var fy = 0.70 + (focusTargetY - 0.70) * pFocus;
  var zoom = 1.12 + 0.78 * pFocus;
  if (gl) {{
    gl.viewport(0, 0, W, H);
    gl.uniform1f(u.uAspect, W / H);
    gl.uniform2f(u.uFocus, fx, fy);
    gl.uniform1f(u.uStrength, STRENGTH);
    gl.uniform1f(u.uZoom, zoom);
    gl.uniform1f(u.uMoireIntensity, MOIRE);
    gl.uniform1f(u.uMoireScale, 820.0);
    gl.uniform1f(u.uMoireAngle, 0.04);
    gl.uniform1f(u.uVignette, 0.84);
    gl.uniform1f(u.uVignetteRadius, 0.72);
    gl.uniform1f(u.uVignetteSoft, 0.44);
    gl.uniform4f(u.uRect, rectX, rectYGl, rectW, rectH);
    gl.uniform4f(u.uRectColor, hlRgb[0], hlRgb[1], hlRgb[2], 0.94);
    gl.uniform1f(u.uRectMask, pMask);
    gl.drawArrays(gl.TRIANGLES, 0, 3);
  }} else {{
    var c2 = canvas.getContext('2d');
    if (c2) c2.drawImage(src, 0, 0);
  }}
}}
frame(0);
{tail}
</script>
</body>
</html>"""


# ---------- 4. Authentic 3D-Tilted Claude Code Typer (vibe-motion/claude-typer) ----------

def _render_claude_typer(params, width, height, duration, transparent, preview_autoplay):
    model = _esc(params.get("modelName") or params.get("windowTitle") or "Claude Sonnet 4 · Sunbird MCP")
    prompt = str(params.get("prompt") or params.get("command") or "拆解一条高完播口播选题并导出 OpenFilm 工程")
    tool_line = _esc(params.get("toolLine") or "search_creation_context → export_production_handoff (0.8s)")
    result_line = _esc(params.get("resultLine") or params.get("outputLines") or "已生成 5 段口播意群 + 3 个可核对证据卡")
    accent = _safe_color(params.get("accent"), "#da7756")
    bg = "transparent" if transparent else "#0a0c10"
    tail = _preview_runtime_script(duration) if preview_autoplay else _openfilm_hash_script()

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px; overflow: hidden; background: {bg};
    display: flex; align-items: center; justify-content: center;
    font-family: "JetBrains Mono", "SF Mono", Menlo, Monaco, "PingFang SC", monospace;
    -webkit-font-smoothing: antialiased;
    perspective: 1200px;
  }}
  .claude-win {{
    width: 82%; max-width: 880px; border-radius: 22px; overflow: hidden;
    background: #141518;
    border: 1.5px solid rgba(255,255,255,0.13);
    box-shadow: 0 42px 96px rgba(0,0,0,0.62), 0 0 0 1px rgba(255,255,255,0.05) inset;
    transform-style: preserve-3d;
  }}
  .chrome {{
    display: flex; align-items: center; justify-content: space-between;
    padding: 16px 22px; background: #1c1e23; border-bottom: 1px solid rgba(255,255,255,0.08);
  }}
  .dots {{ display: flex; gap: 9px; }}
  .dot {{ width: 13px; height: 13px; border-radius: 50%; }}
  .r {{ background: #ff5f56; }} .y {{ background: #ffbd2e; }} .g {{ background: #27c93f; }}
  .model-pill {{
    font-size: 16px; color: #cbd5e1; background: rgba(255,255,255,0.06);
    padding: 4px 12px; border-radius: 999px; border: 1px solid rgba(255,255,255,0.09);
  }}
  .content {{ padding: 26px 28px 30px; color: #f1f5f9; }}
  .welcome-box {{
    border: 1.5px solid {accent}88; border-radius: 12px; padding: 14px 18px;
    background: {accent}12; margin-bottom: 22px;
    display: flex; align-items: center; gap: 14px;
  }}
  .spark {{ font-size: 28px; color: {accent}; font-weight: 900; }}
  .w-copy strong {{ display: block; font-size: 20px; color: #ffffff; }}
  .w-copy span {{ display: block; font-size: 14px; color: #94a3b8; margin-top: 3px; }}
  .prompt-box {{
    border: 1.5px solid rgba(255,255,255,0.16); border-radius: 14px;
    padding: 18px 20px; background: rgba(255,255,255,0.03); min-height: 128px;
    font-size: 24px; line-height: 1.65; color: #f8fafc;
  }}
  .chevron {{ color: {accent}; font-weight: 900; margin-right: 10px; }}
  .caret {{
    display: inline-block; width: 12px; height: 26px; vertical-align: -4px;
    background: {accent}; margin-left: 3px;
  }}
  .thinking-row {{
    margin-top: 20px; display: flex; align-items: center; gap: 10px;
    font-size: 20px; color: {accent}; font-weight: 700; opacity: 0;
  }}
  .tool-card {{
    margin-top: 14px; padding: 14px 18px; border-radius: 12px;
    background: rgba(52, 211, 153, 0.08); border: 1px solid rgba(52, 211, 153, 0.3);
    opacity: 0;
  }}
  .tool-head {{ font-size: 16px; color: #34d399; font-weight: 700; }}
  .tool-res {{ margin-top: 8px; font-size: 19px; color: #e2e8f0; line-height: 1.5; }}
  .status-bar {{
    margin-top: 22px; padding-top: 14px; border-top: 1px solid rgba(255,255,255,0.08);
    display: flex; justify-content: space-between; font-size: 14px; color: #64748b;
  }}
</style>
</head>
<body>
  <div class="claude-win" id="win">
    <div class="chrome">
      <div class="dots"><span class="dot r"></span><span class="dot y"></span><span class="dot g"></span></div>
      <div class="model-pill">{model}</div>
    </div>
    <div class="content">
      <div class="welcome-box">
        <div class="spark">✻</div>
        <div class="w-copy">
          <strong>Claude Code · Agentic Motion</strong>
          <span>cwd: ~/sunbird/projects · MCP connected</span>
        </div>
      </div>
      <div class="prompt-box">
        <span class="chevron">&gt;</span><span id="typed"></span><span class="caret" id="caret"></span>
      </div>
      <div class="thinking-row" id="thinkRow"><span id="spin">⠋</span><span>Calling Sunbird MCP tools…</span></div>
      <div class="tool-card" id="toolCard">
        <div class="tool-head">● {tool_line}</div>
        <div class="tool-res">✓ {result_line}</div>
      </div>
      <div class="status-bar">
        <span>esc to interrupt · ⇧⇥ auto-accept edits</span>
        <span id="elapsed">0.0s</span>
      </div>
    </div>
  </div>
<script>
window.film = {{ width: {width}, height: {height}, duration: {float(duration):.3f}, ready: true, frame: frame }};
var dur = {float(duration):.3f};
var PROMPT = {_js_str(prompt)};
var CHARS = Array.from(PROMPT);
var SPINS = ['⠋','⠙','⠹','⠸','⠼','⠴','⠦','⠧','⠇','⠏'];
var win = document.getElementById('win');
var typed = document.getElementById('typed');
var caret = document.getElementById('caret');
var thinkRow = document.getElementById('thinkRow');
var spinEl = document.getElementById('spin');
var toolCard = document.getElementById('toolCard');
var elapsed = document.getElementById('elapsed');
function clamp(v,a,b){{ return Math.max(a, Math.min(b, v)); }}
function easeInOutSine(x){{ return -(Math.cos(Math.PI * clamp(x,0,1)) - 1) / 2; }}
function frame(t) {{
  var p = easeInOutSine(t / dur);
  // Exact vibe-motion/claude-typer camera tilt sweep: (9.2, 0) -> (-2.2, 10.5)
  var rx = 9.2 + (-2.2 - 9.2) * p;
  var ry = 0.0 + (10.5 - 0.0) * p;
  var pIn = clamp(t / 0.35, 0, 1);
  win.style.opacity = pIn;
  win.style.transform = 'rotateX(' + rx.toFixed(2) + 'deg) rotateY(' + ry.toFixed(2) + 'deg) scale(' + (0.94 + 0.06 * pIn).toFixed(4) + ')';

  var typeDur = Math.min(dur * 0.48, Math.max(1.2, CHARS.length * 0.055));
  var count = Math.floor(clamp((t - 0.25) / typeDur, 0, 1) * CHARS.length);
  typed.textContent = CHARS.slice(0, count).join('');
  caret.style.opacity = Math.floor(t * 2.6) % 2 === 0 ? 1 : 0.15;

  var thinkStart = 0.3 + typeDur;
  var pThink = clamp((t - thinkStart) / 0.25, 0, 1);
  thinkRow.style.opacity = pThink;
  spinEl.textContent = SPINS[Math.floor(t * 12) % SPINS.length];

  var toolStart = thinkStart + 0.65;
  var pTool = clamp((t - toolStart) / 0.35, 0, 1);
  toolCard.style.opacity = pTool;
  toolCard.style.transform = 'translateY(' + ((1 - pTool) * 14).toFixed(1) + 'px)';
  elapsed.textContent = t.toFixed(1) + 's';
}}
frame(0);
{tail}
</script>
</body>
</html>"""


# ---------- 5. Authentic Vinyl Player (vibe-motion/remotion-vinyl-player VinylPlayer.tsx) ----------

def _render_vinyl_player(params, width, height, duration, transparent, preview_autoplay):
    song = _esc(params.get("songTitle", "EP.14 用证据做内容：从 0 到 1 搭 AI 创作闭环"))
    artist = _esc(params.get("artistName", "Sunbird Radio · 太阳鸟内容实验室"))
    cover_accent = _safe_color(params.get("coverAccent"), "#ff5a4f")
    bg_color = "transparent" if transparent else _safe_color(params.get("bgColor"), "#0b1011")
    scale_factor = min(width, height) / 620.0
    tail = _preview_runtime_script(duration) if preview_autoplay else _openfilm_hash_script()

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px; overflow: hidden; background: {bg_color};
    display: flex; align-items: center; justify-content: center;
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", sans-serif;
    -webkit-font-smoothing: antialiased;
  }}
  .player {{
    position: relative; width: 368px; border-radius: 34px; padding: 38px 30px 30px;
    background: radial-gradient(circle at 20% 0%, rgba(255,255,255,0.06), transparent 45%), #121212;
    box-shadow: 0 32px 64px -12px rgba(0,0,0,0.85), inset 0 1px 1px rgba(255,255,255,0.09);
    display: flex; flex-direction: column; align-items: center;
    transform: scale({scale_factor:.3f});
  }}
  .disc-wrap {{
    position: relative; width: 276px; height: 276px; margin-bottom: 34px;
    border-radius: 50%; box-shadow: 0 22px 44px rgba(0,0,0,0.72);
  }}
  .disc {{
    position: relative; width: 100%; height: 100%; border-radius: 50%;
    background:
      conic-gradient(from 40deg, rgba(255,255,255,0.14) 0deg, transparent 42deg, transparent 175deg, rgba(255,255,255,0.12) 215deg, transparent 255deg),
      repeating-radial-gradient(#111 0px, #111 2px, #1d1d1f 3px, #1d1d1f 4.2px);
    display: flex; align-items: center; justify-content: center;
    box-shadow: inset 0 0 22px rgba(0,0,0,0.95), 0 0 0 1px rgba(255,255,255,0.08);
  }}
  .label-art {{
    position: relative; width: 112px; height: 112px; border-radius: 50%;
    background:
      radial-gradient(circle at 30% 30%, #ffffff55, transparent 45%),
      conic-gradient(from 0deg, {cover_accent}, #f59e0b, #1e293b, {cover_accent});
    box-shadow: 0 0 0 4px #18181b, 0 0 14px rgba(0,0,0,0.9);
    display: flex; align-items: center; justify-content: center;
  }}
  .label-ring {{
    width: 78px; height: 78px; border-radius: 50%;
    border: 1.5px dashed rgba(255,255,255,0.55);
    display: flex; align-items: center; justify-content: center;
  }}
  .spindle {{
    width: 14px; height: 14px; border-radius: 50%; background: #121212;
    box-shadow: inset 0 2px 4px rgba(0,0,0,0.9), 0 0 0 2px rgba(255,255,255,0.25);
  }}
  .tonearm {{
    position: absolute; top: -6px; right: -10px; width: 14px; height: 148px;
    transform-origin: 7px 14px; pointer-events: none;
  }}
  .arm-base {{
    width: 26px; height: 26px; border-radius: 50%; margin-left: -6px;
    background: radial-gradient(circle at 35% 35%, #e2e8f0, #475569);
    box-shadow: 0 4px 10px rgba(0,0,0,0.7);
  }}
  .arm-rod {{
    width: 4px; height: 112px; margin: -4px auto 0; border-radius: 4px;
    background: linear-gradient(90deg, #64748b, #f8fafc, #64748b);
  }}
  .arm-head {{
    width: 12px; height: 20px; margin: -2px auto 0; border-radius: 3px;
    background: #1f2937; border: 1px solid #94a3b8;
  }}
  .info {{ width: 100%; margin-bottom: 22px; overflow: hidden; }}
  .marquee-wrap {{
    width: 100%; overflow: hidden;
    -webkit-mask-image: linear-gradient(to right, transparent, black 6%, black 94%, transparent);
    mask-image: linear-gradient(to right, transparent, black 6%, black 94%, transparent);
  }}
  .marquee-track {{ display: flex; white-space: nowrap; width: max-content; }}
  .song-title {{
    color: #fff; font-size: 21px; font-weight: 700;
    font-family: ui-monospace, "SF Mono", "PingFang SC", monospace;
    letter-spacing: 0.4px; padding-right: 48px;
  }}
  .artist {{ margin-top: 6px; color: #8c8c8f; font-size: 13.5px; }}
  .progress-wrap {{ width: 100%; margin-bottom: 28px; }}
  .track {{ position: relative; width: 100%; height: 4px; border-radius: 2px; background: rgba(255,255,255,0.16); }}
  .fill {{ position: absolute; left: 0; top: 0; height: 100%; border-radius: 2px; background: #fff; }}
  .knob {{
    position: absolute; right: -6px; top: 50%; transform: translateY(-50%);
    width: 12px; height: 12px; border-radius: 50%; background: #fff;
    box-shadow: 0 2px 6px rgba(0,0,0,0.45);
  }}
  .controls {{
    width: 100%; display: flex; justify-content: space-between; align-items: center; padding: 0 8px;
  }}
  .btn {{ color: #888; display: inline-flex; align-items: center; justify-content: center; }}
  .btn.green {{ color: #1db954; }}
  .play-btn {{
    width: 60px; height: 60px; border-radius: 50%; background: #fff; color: #000;
    display: inline-flex; align-items: center; justify-content: center;
    box-shadow: 0 10px 20px rgba(0,0,0,0.35);
  }}
</style>
</head>
<body>
  <div class="player">
    <div class="disc-wrap">
      <div class="disc" id="disc">
        <div class="label-art">
          <div class="label-ring"><div class="spindle"></div></div>
        </div>
      </div>
      <div class="tonearm" id="tonearm">
        <div class="arm-base"></div>
        <div class="arm-rod"></div>
        <div class="arm-head"></div>
      </div>
    </div>

    <div class="info">
      <div class="marquee-wrap">
        <div class="marquee-track" id="marquee">
          <div class="song-title">{song}</div>
          <div class="song-title">{song}</div>
        </div>
      </div>
      <div class="artist">{artist}</div>
    </div>

    <div class="progress-wrap">
      <div class="track"><div class="fill" id="fill"><div class="knob"></div></div></div>
    </div>

    <div class="controls">
      <span class="btn green"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 3 21 3 21 8"/><line x1="4" y1="20" x2="21" y2="3"/><polyline points="21 16 21 21 16 21"/><line x1="15" y1="15" x2="21" y2="21"/><line x1="4" y1="4" x2="9" y2="9"/></svg></span>
      <span class="btn"><svg width="23" height="23" viewBox="0 0 24 24" fill="currentColor"><path d="M6 6h2v12H6zm3.5 6l8.5 6V6z"/></svg></span>
      <span class="play-btn"><svg width="26" height="26" viewBox="0 0 24 24" fill="currentColor"><path d="M6 19h4V5H6v14zm8-14v14h4V5h-4z"/></svg></span>
      <span class="btn"><svg width="23" height="23" viewBox="0 0 24 24" fill="currentColor"><path d="M6 18l8.5-6L6 6v12zM16 6v12h2V6h-2z"/></svg></span>
      <span class="btn"><svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><polyline points="17 1 21 5 17 9"/><path d="M3 11V9a4 4 0 0 1 4-4h14"/><polyline points="7 23 3 19 7 15"/><path d="M21 13v2a4 4 0 0 1-4 4H3"/></svg></span>
    </div>
  </div>
<script>
window.film = {{ width: {width}, height: {height}, duration: {float(duration):.3f}, ready: true, frame: frame }};
var dur = {float(duration):.3f};
var disc = document.getElementById('disc');
var tonearm = document.getElementById('tonearm');
var marquee = document.getElementById('marquee');
var fill = document.getElementById('fill');
function frame(t) {{
  var p = Math.max(0, Math.min(1, t / dur));
  var rot = (t / 2.2) * 360;
  disc.style.transform = 'rotate(' + rot.toFixed(2) + 'deg)';
  var armDeg = 22 + p * 11 + Math.sin(t * 2.5) * 0.4;
  tonearm.style.transform = 'rotate(' + armDeg.toFixed(2) + 'deg)';
  var mq = ((t % 6.0) / 6.0) * -50;
  marquee.style.transform = 'translateX(' + mq.toFixed(3) + '%)';
  fill.style.width = (p * 100).toFixed(2) + '%';
}}
frame(0);
{tail}
</script>
</body>
</html>"""


# ---------- 6. Authentic Candlestick K-line Terminal (vibe-motion/remotion-candlestick) ----------

def _render_candlestick_kline(params, width, height, duration, transparent, preview_autoplay):
    symbol = str(params.get("symbol", "S&P 500 · AI INDEX"))
    subtitle = str(params.get("subtitle", "过去 40 周 · 资金与情绪共振趋势"))
    start_p = float(params.get("startPrice", 4200) or 4200)
    end_p = float(params.get("endPrice", 6180) or 6180)
    callout = str(params.get("callout", "突破前高 +47.1%"))
    tail = _preview_runtime_script(duration) if preview_autoplay else _openfilm_hash_script()

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{ width: {width}px; height: {height}px; overflow: hidden; background: {"transparent" if transparent else "#1a1a19"}; }}
  canvas {{ width: 100%; height: 100%; display: block; }}
</style>
</head>
<body>
<canvas id="chart" width="{width}" height="{height}"></canvas>
<script>
window.film = {{ width: {width}, height: {height}, duration: {float(duration):.3f}, ready: true, frame: frame }};
var W = {width}, H = {height}, dur = {float(duration):.3f};
var SYMBOL = {_js_str(symbol)};
var SUBTITLE = {_js_str(subtitle)};
var CALLOUT = {_js_str(callout)};
var START_P = {start_p:.2f}, END_P = {end_p:.2f};
var TRANSPARENT = {"true" if transparent else "false"};

// Deterministic realistic OHLC dataset (48 candles)
var N = 48;
var candles = [];
var seed = 4219;
function rnd() {{ seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }}
var cur = START_P;
for (var i = 0; i < N; i++) {{
  var ratio = i / (N - 1);
  var target = START_P + (END_P - START_P) * Math.pow(ratio, 1.12);
  // Add realistic mid-cycle pullback around i=22..29
  if (i > 18 && i < 31) target -= (END_P - START_P) * 0.16 * Math.sin(((i - 18) / 13) * Math.PI);
  var o = cur;
  var drift = (target - cur) * 0.42 + (rnd() - 0.47) * (END_P - START_P) * 0.085;
  var c = i === N - 1 ? END_P : Math.max(START_P * 0.6, o + drift);
  var span = Math.abs(c - o) + (END_P - START_P) * (0.018 + rnd() * 0.032);
  var h = Math.max(o, c) + span * (0.25 + rnd() * 0.45);
  var l = Math.min(o, c) - span * (0.25 + rnd() * 0.45);
  candles.push({{ o: o, h: h, l: l, c: c }});
  cur = c;
}}
var minP = Infinity, maxP = -Infinity;
candles.forEach(function(k){{ if (k.l < minP) minP = k.l; if (k.h > maxP) maxP = k.h; }});
var padP = (maxP - minP) * 0.12;
minP -= padP; maxP += padP;

var canvas = document.getElementById('chart');
var ctx = canvas.getContext('2d');
function clamp(v,a,b){{ return Math.max(a, Math.min(b, v)); }}
function lerp(a,b,t){{ return a + (b - a) * clamp(t, 0, 1); }}
function easeOutCubic(x){{ return 1 - Math.pow(1 - clamp(x,0,1), 3); }}

function frame(t) {{
  ctx.clearRect(0, 0, W, H);
  if (!TRANSPARENT) {{
    ctx.fillStyle = '#1a1a19';
    ctx.fillRect(0, 0, W, H);
  }}
  var padL = Math.round(W * 0.075), padR = Math.round(W * 0.085);
  var padT = Math.round(H * 0.21), padB = Math.round(H * 0.14);
  var plotW = W - padL - padR, plotH = H - padT - padB;
  function yOf(price) {{ return padT + plotH * (1 - (price - minP) / Math.max(1, maxP - minP)); }}

  // Grid & Y-axis labels
  ctx.strokeStyle = '#2c2c2a';
  ctx.lineWidth = 1;
  ctx.fillStyle = '#898781';
  ctx.font = '600 ' + Math.round(H * 0.022) + 'px "SF Mono", Menlo, monospace';
  ctx.textAlign = 'left';
  for (var g = 0; g <= 4; g++) {{
    var gy = padT + (plotH / 4) * g;
    var pv = maxP - ((maxP - minP) / 4) * g;
    ctx.beginPath(); ctx.moveTo(padL, gy); ctx.lineTo(W - padR, gy); ctx.stroke();
    ctx.fillText(Math.round(pv).toLocaleString(), W - padR + 14, gy + 5);
  }}

  var revealEnd = dur * 0.82;
  var slotW = plotW / N;
  var bodyW = Math.max(4, Math.min(18, slotW * 0.68));
  var maPts = [];
  var latest = candles[0], latestX = padL;

  for (var i = 0; i < N; i++) {{
    var appearT = (i / (N - 1)) * revealEnd;
    var age = t - appearT;
    if (age <= 0) continue;
    var grow = easeOutCubic(age / 0.42);
    var k = candles[i];
    var cx = padL + slotW * (i + 0.5);
    var isUp = k.c >= k.o;
    var yH = yOf(k.h), yL = yOf(k.l), yO = yOf(k.o), yC = yOf(k.c);
    var bodyTop = Math.min(yO, yC);
    var bodyBot = Math.max(yO, yC);
    var dispTop = lerp(yL, bodyTop, grow);
    var dispBot = lerp(yL, bodyBot, grow);
    var dispH = lerp(yL, yH, grow);

    ctx.save();
    ctx.globalAlpha = clamp(age / 0.25, 0, 1);
    ctx.strokeStyle = isUp ? '#e66767' : '#199e70';
    ctx.lineWidth = 2;
    ctx.beginPath(); ctx.moveTo(cx, dispH); ctx.lineTo(cx, yL); ctx.stroke();

    var bh = Math.max(2, dispBot - dispTop);
    if (isUp) {{
      ctx.fillStyle = 'rgba(230,103,103,0.18)';
      ctx.fillRect(cx - bodyW/2, dispTop, bodyW, bh);
      ctx.strokeRect(cx - bodyW/2, dispTop, bodyW, bh);
    }} else {{
      ctx.fillStyle = '#199e70';
      ctx.fillRect(cx - bodyW/2, dispTop, bodyW, bh);
    }}
    ctx.restore();

    // 5-bar moving average
    var sum = 0, cnt = 0;
    for (var j = Math.max(0, i - 4); j <= i; j++) {{ sum += candles[j].c; cnt++; }}
    maPts.push([cx, yOf(sum / cnt)]);
    latest = k; latestX = cx;
  }}

  // Glowing moving average line
  if (maPts.length > 1) {{
    ctx.save();
    ctx.strokeStyle = '#3987e5';
    ctx.lineWidth = 2.6;
    ctx.shadowColor = 'rgba(57,135,229,0.55)';
    ctx.shadowBlur = 14;
    ctx.beginPath();
    maPts.forEach(function(pt, idx){{ if (idx === 0) ctx.moveTo(pt[0], pt[1]); else ctx.lineTo(pt[0], pt[1]); }});
    ctx.stroke();
    ctx.restore();
  }}

  // Live header readout
  ctx.textAlign = 'left';
  ctx.fillStyle = '#ffffff';
  ctx.font = '800 ' + Math.round(H * 0.052) + 'px -apple-system, "SF Pro Display", "PingFang SC", sans-serif';
  ctx.fillText(SYMBOL, padL, Math.round(H * 0.105));
  ctx.fillStyle = '#898781';
  ctx.font = '500 ' + Math.round(H * 0.024) + 'px -apple-system, "PingFang SC", sans-serif';
  ctx.fillText(SUBTITLE, padL, Math.round(H * 0.15));

  var pct = ((latest.c - START_P) / Math.max(1, START_P)) * 100;
  ctx.textAlign = 'right';
  ctx.fillStyle = pct >= 0 ? '#e66767' : '#199e70';
  ctx.font = '800 ' + Math.round(H * 0.054) + 'px "SF Mono", Menlo, monospace';
  ctx.fillText(Math.round(latest.c).toLocaleString(), W - padR, Math.round(H * 0.105));
  ctx.font = '700 ' + Math.round(H * 0.025) + 'px "SF Mono", Menlo, monospace';
  ctx.fillText((pct >= 0 ? '+' : '') + pct.toFixed(1) + '%', W - padR, Math.round(H * 0.15));

  // Peak callout pill near end
  var pCall = easeOutCubic(clamp((t - dur * 0.72) / 0.45, 0, 1));
  if (pCall > 0.01) {{
    ctx.save();
    ctx.globalAlpha = pCall;
    var bx = Math.min(W - padR - 220, Math.max(padL + 20, latestX - 180));
    var by = Math.max(padT + 14, yOf(latest.c) - 62);
    ctx.fillStyle = 'rgba(230,103,103,0.18)';
    ctx.strokeStyle = '#e66767';
    ctx.lineWidth = 1.5;
    ctx.beginPath(); ctx.roundRect(bx, by, 210, 40, 10); ctx.fill(); ctx.stroke();
    ctx.fillStyle = '#fecaca';
    ctx.textAlign = 'center';
    ctx.font = '700 18px -apple-system, "PingFang SC", sans-serif';
    ctx.fillText(CALLOUT, bx + 105, by + 26);
    ctx.restore();
  }}

  // Bottom progress track
  ctx.fillStyle = '#2c2c2a';
  ctx.fillRect(padL, H - Math.round(H * 0.06), plotW, 4);
  ctx.fillStyle = '#e66767';
  ctx.fillRect(padL, H - Math.round(H * 0.06), plotW * clamp(t / dur, 0, 1), 4);
}}
frame(0);
{tail}
</script>
</body>
</html>"""


# ---------- 7. Authentic WeChat 2D Chat (vibe-motion/wechat-2d-render) ----------

def _render_wechat_chat(params, width, height, duration, transparent, preview_autoplay):
    partner = _esc(params.get("partnerName", "太阳鸟 Agent"))
    ts_label = _esc(params.get("timestamp", "22:18"))
    raw_lines = [ln.strip() for ln in str(params.get("dialogue", "")).splitlines() if ln.strip()]
    messages = []
    for idx, ln in enumerate(raw_lines):
        if ln.startswith(("我:", "我：")):
            messages.append({"self": True, "text": ln[2:].strip()})
        elif ln.startswith(("对方:", "对方：")):
            messages.append({"self": False, "text": ln[3:].strip()})
        else:
            messages.append({"self": idx % 2 == 0, "text": ln})
    if not messages:
        messages = [
            {"self": True, "text": "帮我看看昨天那条口播为什么完播掉了？"},
            {"self": False, "text": "前 3 秒铺垫偏长，建议直接上数据对比卡。"},
        ]
    msgs_json = json.dumps(messages, ensure_ascii=False)
    scale_factor = min(width / 390.0, height / 760.0)
    tail = _preview_runtime_script(duration) if preview_autoplay else _openfilm_hash_script()

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: {"transparent" if transparent else "#d8d8d8"};
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Helvetica Neue", sans-serif;
    -webkit-font-smoothing: antialiased;
  }}
  .phone {{
    position: absolute; left: 50%; top: 50%; width: 390px; height: 760px;
    transform: translate(-50%, -50%) scale({scale_factor:.4f});
    transform-origin: center center;
    background: #ededed; border: 1px solid #d4d4d8; border-radius: 28px;
    overflow: hidden; box-shadow: 0 28px 64px rgba(15,23,42,0.22);
    display: flex; flex-direction: column;
  }}
  .wx-header {{
    height: 58px; flex-shrink: 0; background: #ededed;
    border-bottom: 1px solid #dcdcdc; padding: 0 16px;
    display: flex; align-items: center; justify-content: space-between;
    color: #191919; font-size: 17px; font-weight: 600;
  }}
  .wx-body {{
    flex: 1; overflow: hidden; position: relative; padding: 16px 14px;
  }}
  .wx-list {{ display: flex; flex-direction: column; gap: 18px; }}
  .ts {{ text-align: center; font-size: 12.5px; color: #9b9b9b; }}
  .msg-row {{ display: flex; align-items: flex-start; gap: 11px; opacity: 0; }}
  .msg-row.self {{ flex-direction: row-reverse; }}
  .av {{
    width: 40px; height: 40px; border-radius: 6px; flex-shrink: 0;
    display: flex; align-items: center; justify-content: center;
    font-weight: 800; font-size: 15px; color: #fff;
    box-shadow: 0 1px 3px rgba(0,0,0,0.12);
  }}
  .av.me {{ background: linear-gradient(135deg, #0f172a, #334155); }}
  .av.bot {{ background: linear-gradient(135deg, #ff5a4f, #f97316); }}
  .bubble {{
    position: relative; max-width: 248px; padding: 9px 12px; border-radius: 7px;
    font-size: 14.5px; line-height: 1.55; color: #191919;
    box-shadow: 0 1px 2px rgba(0,0,0,0.06); word-break: break-word;
  }}
  .bubble.me {{ background: #95ec69; }}
  .bubble.bot {{ background: #ffffff; }}
  .bubble::before {{
    content: ''; position: absolute; top: 13px; width: 8px; height: 8px; transform: rotate(45deg);
  }}
  .bubble.me::before {{ right: -4px; background: #95ec69; }}
  .bubble.bot::before {{ left: -4px; background: #ffffff; }}
  .wx-composer {{
    height: 62px; flex-shrink: 0; background: #f7f7f7; border-top: 1px solid #e5e5e5;
    padding: 0 12px; display: flex; align-items: center; gap: 10px;
  }}
  .wx-input {{ flex: 1; height: 38px; border-radius: 6px; background: #ffffff; border: 1px solid rgba(0,0,0,0.06); }}
  .wx-ico {{ width: 26px; height: 26px; color: #2f2f2f; flex-shrink: 0; }}
</style>
</head>
<body>
  <div class="phone">
    <div class="wx-header">
      <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path stroke-linecap="round" stroke-linejoin="round" d="M15 19l-7-7 7-7"/></svg>
      <span>{partner}</span>
      <svg width="22" height="22" viewBox="0 0 24 24" fill="currentColor"><circle cx="5" cy="12" r="1.7"/><circle cx="12" cy="12" r="1.7"/><circle cx="19" cy="12" r="1.7"/></svg>
    </div>
    <div class="wx-body">
      <div class="wx-list" id="wxList">
        <div class="ts">{ts_label}</div>
      </div>
    </div>
    <div class="wx-composer">
      <svg class="wx-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="9"/><path d="M9 9.5a3.5 3.5 0 0 1 0 5M12 7.5a6.5 6.5 0 0 1 0 9"/></svg>
      <div class="wx-input"></div>
      <svg class="wx-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="9"/><circle cx="9" cy="10" r="1" fill="currentColor"/><circle cx="15" cy="10" r="1" fill="currentColor"/><path d="M8 14c1.2 1.8 6.8 1.8 8 0"/></svg>
      <svg class="wx-ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><circle cx="12" cy="12" r="9"/><path d="M12 8v8M8 12h8"/></svg>
    </div>
  </div>
<script>
window.film = {{ width: {width}, height: {height}, duration: {float(duration):.3f}, ready: true, frame: frame }};
var dur = {float(duration):.3f};
var MSGS = {msgs_json};
var listEl = document.getElementById('wxList');
var nodes = MSGS.map(function(m){{
  var row = document.createElement('div');
  row.className = 'msg-row' + (m.self ? ' self' : '');
  var av = document.createElement('div');
  av.className = 'av ' + (m.self ? 'me' : 'bot');
  av.textContent = m.self ? '我' : '鸟';
  var bub = document.createElement('div');
  bub.className = 'bubble ' + (m.self ? 'me' : 'bot');
  bub.textContent = m.text;
  row.appendChild(av);
  row.appendChild(bub);
  listEl.appendChild(row);
  return {{ row: row, bub: bub, chars: Array.from(m.text), self: m.self }};
}});
function clamp(v,a,b){{ return Math.max(a, Math.min(b, v)); }}
function easeOutBack(x){{ var c1=1.70158, c3=c1+1; return 1 + c3*Math.pow(x-1,3) + c1*Math.pow(x-1,2); }}
var step = (dur - 1.1) / Math.max(1, nodes.length);
function frame(t) {{
  nodes.forEach(function(item, idx){{
    var start = 0.25 + idx * step;
    if (t < start) {{
      item.row.style.opacity = 0;
      item.row.style.display = 'none';
      return;
    }}
    item.row.style.display = 'flex';
    if (item.self) {{
      var p = clamp((t - start) / 0.32, 0, 1);
      var sc = 0.86 + 0.14 * easeOutBack(p);
      item.row.style.opacity = p;
      item.row.style.transformOrigin = 'right center';
      item.row.style.transform = 'scale(' + sc.toFixed(3) + ')';
    }} else {{
      var pIn = clamp((t - start) / 0.24, 0, 1);
      var streamP = clamp((t - start) / Math.min(step * 0.82, Math.max(0.65, item.chars.length * 0.032)), 0, 1);
      var vis = Math.max(1, Math.floor(streamP * item.chars.length));
      item.bub.textContent = item.chars.slice(0, vis).join('');
      item.row.style.opacity = pIn;
      item.row.style.transform = 'translateY(' + ((1 - pIn) * 8).toFixed(1) + 'px)';
    }}
  }});
  var overflow = Math.max(0, listEl.scrollHeight - 580);
  listEl.style.transform = 'translateY(' + (-overflow).toFixed(1) + 'px)';
}}
frame(0);
{tail}
</script>
</body>
</html>"""


# ---------- 8. 3D Chladni Cosmic Particles (vibe-motion/3d-chladni-render) ----------

def _render_chladni_cosmic(params, width, height, duration, transparent, preview_autoplay):
    title = _esc(params.get("title", "RESONANCE · 声学共振"))
    n_mode = max(1, min(9, int(params.get("modeN", 3) or 3)))
    m_mode = max(2, min(10, int(params.get("modeM", 5) or 5)))
    if m_mode == n_mode:
        m_mode = n_mode + 2
    col1 = _safe_color(params.get("primaryColor"), "#38bdf8")
    col2 = _safe_color(params.get("secondaryColor"), "#ff5a4f")
    tail = _preview_runtime_script(duration) if preview_autoplay else _openfilm_hash_script()

    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  html, body {{
    width: {width}px; height: {height}px; overflow: hidden;
    background: {"transparent" if transparent else "#05070e"};
    font-family: "SF Mono", Menlo, "PingFang SC", monospace;
  }}
  canvas {{ width: 100%; height: 100%; display: block; }}
  .hud {{
    position: absolute; left: 42px; right: 42px; bottom: 38px;
    display: flex; justify-content: space-between; align-items: baseline;
    color: rgba(248,250,252,0.86); pointer-events: none;
  }}
  .hud strong {{ font-size: 28px; letter-spacing: 0.12em; font-weight: 800; }}
  .hud span {{ font-size: 18px; color: {col1}; letter-spacing: 0.08em; }}
</style>
</head>
<body>
<canvas id="c" width="{width}" height="{height}"></canvas>
<div class="hud"><strong>{title}</strong><span id="modeHud">CHLADNI ({n_mode}, {m_mode})</span></div>
<script>
window.film = {{ width: {width}, height: {height}, duration: {float(duration):.3f}, ready: true, frame: frame }};
var W = {width}, H = {height}, dur = {float(duration):.3f};
var N1 = {n_mode}, M1 = {m_mode}, N2 = {m_mode}, M2 = {min(10, m_mode + 2)};
var TRANSPARENT = {"true" if transparent else "false"};
function hexRgb(h) {{ var v = parseInt(h.replace('#',''), 16); return [(v>>16)&255, (v>>8)&255, v&255]; }}
var C1 = hexRgb({_js_str(col1)}), C2 = hexRgb({_js_str(col2)});

// Deterministic particle bank settled onto 3D Chladni nodal surfaces for mode A & mode B
var seed = 9187;
function rnd() {{ seed = (seed * 16807) % 2147483647; return (seed - 1) / 2147483646; }}
function chladniVal(x, y, z, n, m) {{
  return Math.cos(n * Math.PI * x) * Math.cos(m * Math.PI * y)
       - Math.cos(m * Math.PI * x) * Math.cos(n * Math.PI * y)
       + 0.45 * Math.cos(n * Math.PI * z) * Math.sin(m * Math.PI * x);
}}
function sampleMode(n, m, count) {{
  var pts = [];
  var tries = 0;
  while (pts.length < count && tries < count * 40) {{
    tries++;
    var x = rnd() * 2 - 1, y = rnd() * 2 - 1, z = rnd() * 2 - 1;
    if (x*x + y*y + z*z > 1.15) continue;
    var v = Math.abs(chladniVal(x, y, z, n, m));
    if (v < 0.095) pts.push([x, y, z, rnd()]);
  }}
  return pts;
}}
var COUNT = 2200;
var ptsA = sampleMode(N1, M1, COUNT);
var ptsB = sampleMode(N2, M2, ptsA.length);
var canvas = document.getElementById('c');
var ctx = canvas.getContext('2d');
var modeHud = document.getElementById('modeHud');
function easeInOut(x) {{ return x < 0.5 ? 2*x*x : 1 - Math.pow(-2*x+2,2)/2; }}

function frame(t) {{
  ctx.clearRect(0, 0, W, H);
  if (!TRANSPARENT) {{
    var bg = ctx.createRadialGradient(W*0.5, H*0.48, 20, W*0.5, H*0.48, Math.max(W,H)*0.65);
    bg.addColorStop(0, '#0f172a');
    bg.addColorStop(1, '#04060c');
    ctx.fillStyle = bg;
    ctx.fillRect(0, 0, W, H);
  }}
  var p = t / dur;
  var morph = easeInOut(0.5 - 0.5 * Math.cos(p * Math.PI * 2));
  var ay = p * Math.PI * 2 * 0.75;
  var ax = 0.48 + Math.sin(p * Math.PI * 2) * 0.22;
  var cy = Math.cos(ay), sy = Math.sin(ay);
  var cx = Math.cos(ax), sx = Math.sin(ax);
  var scale = Math.min(W, H) * 0.42;
  var fov = 2.9;

  ctx.save();
  ctx.globalCompositeOperation = 'lighter';
  for (var i = 0; i < ptsA.length; i++) {{
    var a = ptsA[i], b = ptsB[i % ptsB.length];
    var x = a[0] + (b[0] - a[0]) * morph;
    var y = a[1] + (b[1] - a[1]) * morph;
    var z = a[2] + (b[2] - a[2]) * morph;
    // Rotate Y then X
    var rx = x * cy - z * sy;
    var rz = x * sy + z * cy;
    var ry = y * cx - rz * sx;
    var fz = y * sx + rz * cx;
    var persp = fov / (fov + fz + 1.15);
    var px = W * 0.5 + rx * scale * persp;
    var py = H * 0.48 + ry * scale * persp;
    var mix = Math.max(0, Math.min(1, (fz + 1) * 0.5));
    var r = Math.round(C1[0] + (C2[0] - C1[0]) * mix);
    var g = Math.round(C1[1] + (C2[1] - C1[1]) * mix);
    var bl = Math.round(C1[2] + (C2[2] - C1[2]) * mix);
    var rad = Math.max(1.2, (1.8 + a[3] * 2.4) * persp);
    var alpha = Math.max(0.18, Math.min(0.95, persp * 0.85));
    ctx.fillStyle = 'rgba(' + r + ',' + g + ',' + bl + ',' + alpha.toFixed(2) + ')';
    ctx.beginPath();
    ctx.arc(px, py, rad, 0, Math.PI * 2);
    ctx.fill();
  }}
  ctx.restore();
  modeHud.textContent = 'CHLADNI (' + (N1 + (N2 - N1) * morph).toFixed(1) + ', ' + (M1 + (M2 - M1) * morph).toFixed(1) + ')';
}}
frame(0);
{tail}
</script>
</body>
</html>"""


# Backward-compatible aliases so any old template_id keeps rendering beautifully
RENDERERS = {
    "ruler-progress": _render_ruler_progress,
    "light-spotlight": _render_light_spotlight,
    "fisheye-focus": _render_fisheye_focus,
    "claude-typer": _render_claude_typer,
    "cli-typer": _render_claude_typer,
    "vinyl-player": _render_vinyl_player,
    "candlestick-kline": _render_candlestick_kline,
    "wechat-chat": _render_wechat_chat,
    "chladni-cosmic": _render_chladni_cosmic,
    # Legacy aliases
    "ab-compare": _render_ruler_progress,
    "metric-callout": _render_candlestick_kline,
    "perspective-card": _render_light_spotlight,
}


def render_motion_html(asset, preview_autoplay=False):
    template_id = str(asset.get("template_id") or "custom")
    if template_id == "custom":
        raw = str(asset.get("custom_html") or "").strip()
        if not raw:
            raise ValueError("自定义动画素材缺少 custom_html")
        if preview_autoplay and "window.film" in raw and "motion:seek" not in raw:
            hook = """<script>(function(){
if(!window.film||typeof window.film.frame!=='function') return;
var dur=Number(window.film.duration)||4.5, playing=true, startTs=performance.now();
function loop(now){ if(!playing) return; window.film.frame(((now-startTs)/1000)%dur); requestAnimationFrame(loop); }
window.addEventListener('message',function(ev){ var d=ev.data||{};
if(d.type==='motion:seek'&&typeof d.t==='number'){ playing=false; window.film.frame(d.t); }
else if(d.type==='motion:play'){ playing=true; startTs=performance.now()-(Number(d.t||0)*1000); requestAnimationFrame(loop); }
else if(d.type==='motion:pause'){ playing=false; }
});
requestAnimationFrame(loop);
})();</script>"""
            if "</body>" in raw:
                return raw.replace("</body>", hook + "\n</body>", 1)
            return raw + hook
        return raw
    renderer = RENDERERS.get(template_id)
    if not renderer:
        raise ValueError(f"不支持的动画模板：{template_id}")
    params = _merge_defaults(template_id, asset.get("params") or {})
    width = max(320, min(3840, int(asset.get("width") or 1280)))
    height = max(320, min(3840, int(asset.get("height") or 720)))
    duration = max(0.5, min(60.0, float(asset.get("duration") or 5.0)))
    transparent = bool(asset.get("transparent_bg", False))
    return renderer(params, width, height, duration, transparent, preview_autoplay)


# ---------- SQLite Persistence ----------

def ensure_tables(db_path):
    with connect(Path(db_path)) as conn:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS motion_assets (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                template_id TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'ruler',
                description TEXT NOT NULL DEFAULT '',
                tags_json TEXT NOT NULL DEFAULT '[]',
                width INTEGER NOT NULL DEFAULT 1280,
                height INTEGER NOT NULL DEFAULT 720,
                duration REAL NOT NULL DEFAULT 5.0,
                transparent_bg INTEGER NOT NULL DEFAULT 0,
                params_json TEXT NOT NULL DEFAULT '{}',
                custom_html TEXT NOT NULL DEFAULT '',
                usage_count INTEGER NOT NULL DEFAULT 0,
                last_used_project_id TEXT NOT NULL DEFAULT '',
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        conn.execute(
            "CREATE INDEX IF NOT EXISTS idx_motion_assets_cat ON motion_assets(category, updated_at)"
        )
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS motion_library_meta (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL
            )
            """
        )
        conn.commit()


def _parse_asset(row):
    if not row:
        return None
    item = dict(row)
    item["tags"] = _json_loads(item.pop("tags_json", "[]"), [])
    item["params"] = _json_loads(item.pop("params_json", "{}"), {})
    item["transparent_bg"] = bool(item.get("transparent_bg", 0))
    return item


LEGACY_PRESET_IDS = [
    "preset_ruler_completion",
    "preset_cli_typer",
    "preset_ab_compare",
    "preset_metric_callout",
    "preset_perspective_card",
    "preset_fisheye_focus",
]

STARTER_PRESETS = [
    {
        "id": "preset_vm_ruler_progress",
        "name": "3D 刻度进度尺 · 完播跃升",
        "template_id": "ruler-progress",
        "category": "ruler",
        "description": "1:1 复刻 vibe-motion/ruler-progress-render：3D 倾斜粗描边尺身、蓝→赤红热力渐变与两段推进相机跟随。",
        "tags": ["vibe-motion", "刻度尺", "3D运镜"],
        "params": {
            "labelText": "vibe-motion",
            "phaseOneTarget": 66,
            "phaseThreeTarget": 96,
            "bgColor": "#f4f6fb",
        },
    },
    {
        "id": "preset_vm_light_spotlight",
        "name": "聚光灯扫字 · SUNBIRD",
        "template_id": "light-spotlight",
        "category": "spotlight",
        "description": "1:1 复刻 vibe-motion/light-spotlight-render：SVG 锥形灯罩遮罩 + 垂直高斯辉光，钟摆聚光灯扫亮主标。",
        "tags": ["vibe-motion", "聚光灯", "开场字效"],
        "params": {
            "labelText": "SUNBIRD",
            "subText": "VIBE MOTION · SPOTLIGHT REVEAL",
            "swingAngle": 36,
            "lampScale": 5.6,
            "maskColor": "#fff4d6",
            "bgColor": "#090b10",
        },
    },
    {
        "id": "preset_vm_fisheye_focus",
        "name": "WebGL 鱼眼屏摄 · 荧光标注",
        "template_id": "fisheye-focus",
        "category": "fisheye",
        "description": "1:1 复刻 vibe-motion/fisheye-motion 真实 WebGL Shader：桶形畸变 + 摩尔纹干涉 + 随镜头弯曲的荧光黄高亮。",
        "tags": ["vibe-motion", "WebGL", "鱼眼摩尔纹"],
        "params": {
            "docTitle": "为什么 90% 的 AI 口播视频没人看完？",
            "line1": "我们在 120 条实测样本里发现，决定 5 秒留存的不是剪辑特效，",
            "highlightLine": "而是前 3 秒有没有拿出可核对的真实数据出处。",
            "line3": "当结论自带证据链路时，完播率与点赞中位数平均抬升 3.2 倍。",
            "strength": 1.65,
            "moireIntensity": 0.28,
            "highlightColor": "#ffe200",
        },
    },
    {
        "id": "preset_vm_claude_typer",
        "name": "3D 倾角 Claude Code 打字机",
        "template_id": "claude-typer",
        "category": "terminal",
        "description": "1:1 复刻 vibe-motion/claude-typer：3D 镜头缓扫倾角（9.2°→-2.2°）+ Claude Code 提示词敲入与 MCP 调用回显。",
        "tags": ["vibe-motion", "Claude Code", "3D终端"],
        "params": {
            "modelName": "Claude Sonnet 4 · Sunbird MCP",
            "prompt": "根据近 30 天账号诊断报告，拆解一条 5 秒完播率最高的选题，生成口播稿并导出到 OpenFilm 工程。",
            "toolLine": "search_creation_context → export_production_handoff (0.8s)",
            "resultLine": "已生成 5 段口播意群 + 3 个可核对证据卡，写入 film/pages/",
            "accent": "#da7756",
        },
    },
    {
        "id": "preset_vm_vinyl_player",
        "name": "拟物黑胶唱片机 · 播客金句",
        "template_id": "vinyl-player",
        "category": "vinyl",
        "description": "1:1 复刻 vibe-motion/remotion-vinyl-player：沟槽黑胶旋转 + 镜面高光 + 唱臂 + 无缝跑马灯标题。",
        "tags": ["vibe-motion", "黑胶唱片", "播客拟物"],
        "params": {
            "songTitle": "EP.14 用证据做内容：从 0 到 1 搭 AI 创作闭环",
            "artistName": "Sunbird Radio · 太阳鸟内容实验室",
            "coverAccent": "#ff5a4f",
            "bgColor": "#0b1011",
        },
    },
    {
        "id": "preset_vm_candlestick",
        "name": "金融终端 K 线 · 趋势突破",
        "template_id": "candlestick-kline",
        "category": "finance",
        "description": "1:1 复刻 vibe-motion/remotion-candlestick：Canvas 深炭交易终端逐根生长蜡烛图 + 均线流光 + 突破标注。",
        "tags": ["vibe-motion", "K线图", "Canvas"],
        "params": {
            "symbol": "S&P 500 · AI INDEX",
            "subtitle": "过去 48 周 · 资金与情绪共振趋势",
            "startPrice": 4200,
            "endPrice": 6180,
            "callout": "突破前高 +47.1%",
        },
    },
    {
        "id": "preset_vm_wechat_chat",
        "name": "微信 2D 对话 · 弹簧气泡流",
        "template_id": "wechat-chat",
        "category": "chat",
        "description": "1:1 复刻 vibe-motion/wechat-2d-render：像素级微信界面 + 绿/白气泡弹簧弹出 + 流式打字回复。",
        "tags": ["vibe-motion", "微信对话", "2D动效"],
        "params": {
            "partnerName": "太阳鸟 Agent",
            "timestamp": "22:18",
            "dialogue": "我: 帮我看下昨天那条视频为什么 5 秒完播掉了？\n对方: 已比对近 30 天样本：前 3 秒铺垫太长，第 2 秒跳出率比均值高 11%。\n我: 下一条怎么改？\n对方: 开头直接丢出实测数字对比卡，我已帮你把 OpenFilm 页面放进工程了。",
        },
    },
    {
        "id": "preset_vm_chladni_cosmic",
        "name": "3D 克拉尼声学粒子 · 宇宙网",
        "template_id": "chladni-cosmic",
        "category": "particles",
        "description": "复刻 vibe-motion/3d-chladni-render：2200 颗 3D 声学驻波节线粒子随谐波模态平滑变形与加色辉光旋转。",
        "tags": ["vibe-motion", "3D粒子", "声学驻波"],
        "params": {
            "title": "RESONANCE · 声学共振",
            "modeN": 3,
            "modeM": 5,
            "primaryColor": "#38bdf8",
            "secondaryColor": "#ff5a4f",
        },
    },
]


def ensure_starter_presets(db_path):
    ensure_tables(db_path)
    with connect(Path(db_path)) as conn:
        ver_row = conn.execute(
            "SELECT value FROM motion_library_meta WHERE key = 'preset_version'"
        ).fetchone()
        current_ver = int(ver_row["value"]) if ver_row else 0
        if current_ver >= PRESET_SCHEMA_VERSION:
            return

        # Remove superseded v1 starter presets while keeping all user-created `motion_*` assets intact
        placeholders = ",".join("?" for _ in LEGACY_PRESET_IDS)
        conn.execute(
            f"DELETE FROM motion_assets WHERE id IN ({placeholders})",
            tuple(LEGACY_PRESET_IDS),
        )

        now = _now_iso()
        for preset in STARTER_PRESETS:
            tpl = TEMPLATE_BY_ID[preset["template_id"]]
            conn.execute(
                """
                INSERT OR REPLACE INTO motion_assets
                    (id, name, template_id, category, description, tags_json,
                     width, height, duration, transparent_bg, params_json, custom_html,
                     usage_count, last_used_project_id, created_at, updated_at)
                VALUES (
                    ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, '',
                    COALESCE((SELECT usage_count FROM motion_assets WHERE id = ?), 0),
                    COALESCE((SELECT last_used_project_id FROM motion_assets WHERE id = ?), ''),
                    COALESCE((SELECT created_at FROM motion_assets WHERE id = ?), ?),
                    ?
                )
                """,
                (
                    preset["id"],
                    preset["name"],
                    preset["template_id"],
                    preset["category"],
                    preset["description"],
                    _json_dumps(preset["tags"]),
                    tpl["default_width"],
                    tpl["default_height"],
                    tpl["default_duration"],
                    1 if tpl["default_transparent"] else 0,
                    _json_dumps(preset["params"]),
                    preset["id"],
                    preset["id"],
                    preset["id"],
                    now,
                    now,
                ),
            )

        conn.execute(
            "INSERT OR REPLACE INTO motion_library_meta (key, value) VALUES ('preset_version', ?)",
            (str(PRESET_SCHEMA_VERSION),),
        )
        conn.commit()


def list_templates():
    return [dict(t) for t in MOTION_TEMPLATES]


def list_assets(db_path, category=None, query="", limit=100):
    ensure_starter_presets(db_path)
    limit = max(1, min(int(limit or 100), 200))
    clauses, params = [], []
    if category and category != "all":
        if category not in VALID_CATEGORIES:
            raise ValueError(f"category 必须是 {sorted(VALID_CATEGORIES)} 之一")
        clauses.append("category = ?")
        params.append(category)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    with connect(Path(db_path)) as conn:
        rows = conn.execute(
            f"SELECT * FROM motion_assets {where} ORDER BY updated_at DESC, rowid ASC LIMIT ?",
            (*params, limit),
        ).fetchall()
    items = [_parse_asset(r) for r in rows]
    q = str(query or "").strip().lower()
    if q:
        items = [
            it
            for it in items
            if q in it["name"].lower()
            or q in it["description"].lower()
            or q in it["template_id"].lower()
            or any(q in str(t).lower() for t in it["tags"])
        ]
    return items


def get_asset(db_path, asset_id):
    ensure_starter_presets(db_path)
    with connect(Path(db_path)) as conn:
        row = conn.execute("SELECT * FROM motion_assets WHERE id = ?", (asset_id,)).fetchone()
    return _parse_asset(row)


def create_asset(
    db_path,
    name,
    template_id,
    category=None,
    description="",
    tags=None,
    width=None,
    height=None,
    duration=None,
    transparent_bg=None,
    params=None,
    custom_html="",
):
    ensure_starter_presets(db_path)
    name = str(name or "").strip()
    if not name:
        raise ValueError("动画名称 name 不能为空")
    template_id = str(template_id or "").strip()
    if template_id != "custom" and template_id not in RENDERERS:
        raise ValueError(f"不支持的 template_id：{template_id}")
    tpl = TEMPLATE_BY_ID.get(template_id)
    cat = str(category or (tpl["category"] if tpl else "custom")).strip()
    if cat not in VALID_CATEGORIES:
        raise ValueError(f"category 必须是 {sorted(VALID_CATEGORIES)} 之一")
    if template_id == "custom" and not str(custom_html or "").strip():
        raise ValueError("自定义模板必须提供 custom_html")

    resolved_params = _merge_defaults(template_id, params) if tpl else (params if isinstance(params, dict) else {})
    w = max(320, min(3840, int(width or (tpl["default_width"] if tpl else 1280))))
    h = max(320, min(3840, int(height or (tpl["default_height"] if tpl else 720))))
    dur = max(0.5, min(60.0, float(duration or (tpl["default_duration"] if tpl else 5.0))))
    if transparent_bg is None:
        trans = bool(tpl["default_transparent"]) if tpl else True
    else:
        trans = bool(transparent_bg)
    tag_list = [str(t).strip() for t in (tags or []) if str(t).strip()]
    aid = _new_id()
    now = _now_iso()
    with connect(Path(db_path)) as conn:
        conn.execute(
            """
            INSERT INTO motion_assets
                (id, name, template_id, category, description, tags_json,
                 width, height, duration, transparent_bg, params_json, custom_html,
                 usage_count, last_used_project_id, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, '', ?, ?)
            """,
            (
                aid,
                name,
                template_id,
                cat,
                str(description or "").strip(),
                _json_dumps(tag_list),
                w,
                h,
                dur,
                1 if trans else 0,
                _json_dumps(resolved_params),
                str(custom_html or ""),
                now,
                now,
            ),
        )
        conn.commit()
    return get_asset(db_path, aid)


def update_asset(db_path, asset_id, **fields):
    existing = get_asset(db_path, asset_id)
    if not existing:
        raise ValueError(f"动画素材不存在：{asset_id}")
    name = str(fields.get("name") if fields.get("name") is not None else existing["name"]).strip()
    if not name:
        raise ValueError("动画名称 name 不能为空")
    cat = str(fields.get("category") if fields.get("category") is not None else existing["category"]).strip()
    if cat not in VALID_CATEGORIES:
        raise ValueError(f"category 必须是 {sorted(VALID_CATEGORIES)} 之一")
    tags = fields["tags"] if "tags" in fields and isinstance(fields["tags"], list) else existing["tags"]
    params = fields["params"] if "params" in fields and isinstance(fields["params"], dict) else existing["params"]
    width = max(320, min(3840, int(fields.get("width") or existing["width"])))
    height = max(320, min(3840, int(fields.get("height") or existing["height"])))
    duration = max(0.5, min(60.0, float(fields.get("duration") or existing["duration"])))
    transparent = bool(fields["transparent_bg"]) if "transparent_bg" in fields else existing["transparent_bg"]
    desc = str(fields["description"]).strip() if "description" in fields else existing["description"]
    custom_html = str(fields["custom_html"]) if "custom_html" in fields else existing["custom_html"]
    with connect(Path(db_path)) as conn:
        conn.execute(
            """
            UPDATE motion_assets
            SET name = ?, category = ?, description = ?, tags_json = ?,
                width = ?, height = ?, duration = ?, transparent_bg = ?,
                params_json = ?, custom_html = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                name,
                cat,
                desc,
                _json_dumps(tags),
                width,
                height,
                duration,
                1 if transparent else 0,
                _json_dumps(params),
                custom_html,
                _now_iso(),
                asset_id,
            ),
        )
        conn.commit()
    return get_asset(db_path, asset_id)


def delete_asset(db_path, asset_id):
    existing = get_asset(db_path, asset_id)
    if not existing:
        return None
    with connect(Path(db_path)) as conn:
        conn.execute("DELETE FROM motion_assets WHERE id = ?", (asset_id,))
        conn.commit()
    return existing


def export_to_openfilm_project(db_path, asset_id, film_dir=None, project_id=None, filename=None):
    """Export a motion asset directly as an OpenFilm page (<film_dir>/pages/<slug>.html)."""
    asset = get_asset(db_path, asset_id)
    if not asset:
        raise ValueError(f"动画素材不存在：{asset_id}")

    resolved_dir = None
    if film_dir:
        resolved_dir = Path(film_dir).expanduser().resolve()
    elif project_id:
        from backend_app.modules.creator_loop import repository as creator_repo
        proj = creator_repo.get_creation_project_row(db_path, project_id)
        if proj and proj.get("openfilm_dir"):
            resolved_dir = Path(proj["openfilm_dir"]).expanduser().resolve()
    if resolved_dir is None or not resolved_dir.is_dir():
        raise ValueError("请提供有效的 OpenFilm 工程目录 film_dir，或绑定已初始化 OpenFilm 的 project_id")

    raw_slug = str(filename or asset["id"]).strip().lower()
    if raw_slug.endswith(".html"):
        raw_slug = raw_slug[:-5]
    slug = SLUG_RE.sub("_", raw_slug).strip("_") or f"motion_{uuid.uuid4().hex[:6]}"
    pages_dir = resolved_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    target = pages_dir / f"{slug}.html"

    html_content = render_motion_html(asset, preview_autoplay=False)
    target.write_text(html_content, encoding="utf-8")

    with connect(Path(db_path)) as conn:
        conn.execute(
            """
            UPDATE motion_assets
            SET usage_count = usage_count + 1,
                last_used_project_id = ?,
                updated_at = ?
            WHERE id = ?
            """,
            (str(project_id or resolved_dir.name), _now_iso(), asset_id),
        )
        conn.commit()

    updated = get_asset(db_path, asset_id)
    return {
        "asset": updated,
        "film_dir": str(resolved_dir),
        "page_path": str(target),
        "relative_path": f"pages/{slug}.html",
    }
