<template>
  <div class="report-card">
    <!-- 核心结论横幅 -->
    <section v-if="conclusion || report.summary" class="verdict-banner">
      <div class="verdict-top">
        <span class="verdict-label">{{ isBenchmark ? '爆款本质判断' : '核心流量结论' }}</span>
        <span v-if="report.confidence" class="confidence-pill">{{ report.confidence }}</span>
      </div>
      <div v-if="conclusion" class="verdict-headline">{{ conclusion }}</div>
      <p v-if="report.summary" class="verdict-summary">{{ report.summary }}</p>
    </section>

    <!-- 后端确定性指标 KPI 条（来自 facts_json） -->
    <section v-if="kpiCards.length" class="kpi-strip">
      <div v-for="(item, idx) in kpiCards" :key="idx" class="kpi-tile">
        <span class="kpi-label">{{ item.label }}</span>
        <strong class="kpi-value">{{ item.value }}</strong>
        <small v-if="item.sub" class="kpi-sub">{{ item.sub }}</small>
      </div>
    </section>

    <!-- 自有账号：2x2 四层诊断矩阵 -->
    <section v-if="report.diagnosis_layers?.length" class="section-block">
      <div class="section-head">
        <h3>四层流量拆解</h3>
        <span>曝光分发 · 前 2 秒 · 留存完播 · 互动转化</span>
      </div>
      <div class="layers-grid">
        <article
          v-for="(l, i) in report.diagnosis_layers"
          :key="i"
          class="layer-card"
          :data-tone="layerTone(l.judgment)"
        >
          <div class="layer-head">
            <strong>{{ l.layer }}</strong>
            <el-tag size="small" :type="tagType(l.judgment)" effect="light">{{ l.judgment }}</el-tag>
          </div>
          <p class="layer-reason">{{ l.reason }}</p>
        </article>
      </div>
    </section>

    <!-- 双栏核心区：关键指标证据 + 优先级建议/可借鉴点 -->
    <section v-if="report.key_metrics?.length || report.improvement_actions?.length || report.takeaways?.length" class="two-col-grid">
      <div v-if="report.key_metrics?.length" class="insight-card">
        <div class="section-head">
          <h3>关键数据证据</h3>
        </div>
        <ul class="metric-list">
          <li v-for="(m, i) in report.key_metrics" :key="i">{{ m }}</li>
        </ul>
      </div>

      <div v-if="report.improvement_actions?.length" class="insight-card action-card">
        <div class="section-head">
          <h3>优先级改进动作</h3>
        </div>
        <ol class="action-list">
          <li v-for="(a, i) in report.improvement_actions" :key="i">
            <span class="step-num">{{ i + 1 }}</span>
            <span>{{ a }}</span>
          </li>
        </ol>
      </div>

      <div v-else-if="report.takeaways?.length" class="insight-card action-card">
        <div class="section-head">
          <h3>可借鉴机制（与避坑）</h3>
        </div>
        <ul class="takeaway-list">
          <li v-for="(t, i) in report.takeaways" :key="i">{{ t }}</li>
        </ul>
      </div>
    </section>

    <!-- 对标账号：逐条作品分类表（带筛选，避免 20 张长卡片堆叠） -->
    <section v-if="report.per_video_classification?.length" class="section-block">
      <div class="section-head">
        <h3>逐条作品判断（{{ filteredVideos.length }}/{{ report.per_video_classification.length }}）</h3>
        <div class="class-filters">
          <button
            v-for="f in classFilters"
            :key="f.value"
            type="button"
            class="mini-chip"
            :class="{ active: videoClassFilter === f.value }"
            @click="videoClassFilter = f.value"
          >
            {{ f.label }}
          </button>
        </div>
      </div>
      <el-table :data="filteredVideos" size="small" stripe class="video-table" max-height="380">
        <el-table-column prop="title" label="作品标题" min-width="220" show-overflow-tooltip />
        <el-table-column label="判定" width="140">
          <template #default="{ row }">
            <el-tag size="small" :type="classTag(row.classification)" effect="light">
              {{ row.classification }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="reason" label="判断依据" min-width="260" />
      </el-table>
    </section>

    <!-- 自有账号：低播放作品清单 -->
    <section v-if="report.low_performing_videos?.length" class="section-block">
      <div class="section-head">
        <h3>低播放作品清单</h3>
        <span>低于本号中位数 50%</span>
      </div>
      <div class="low-video-list">
        <div v-for="(v, i) in report.low_performing_videos" :key="i" class="low-video-row">
          <span class="low-idx">{{ String(i + 1).padStart(2, '0') }}</span>
          <span>{{ v }}</span>
        </div>
      </div>
    </section>

    <!-- 非结构化兜底 -->
    <el-collapse v-if="!isStructured">
      <el-collapse-item title="查看原始 JSON">
        <pre>{{ pretty }}</pre>
      </el-collapse-item>
    </el-collapse>
  </div>
</template>

<script setup>
import { computed, ref } from 'vue'

const props = defineProps({
  report: { type: Object, default: () => ({}) },
  facts: { type: Object, default: () => null }
})

const videoClassFilter = ref('all')

const report = computed(() => props.report || {})
const isBenchmark = computed(() => Boolean(report.value.viral_conclusion || props.facts?.engagement))
const isStructured = computed(() =>
  Boolean(report.value.summary || report.value.diagnosis_layers || report.value.per_video_classification)
)
const conclusion = computed(() => report.value.viral_conclusion || report.value.traffic_conclusion || '')
const pretty = computed(() => JSON.stringify(report.value, null, 2))

const formatNum = (v) => {
  if (v === null || v === undefined || v === '') return '—'
  const n = Number(v)
  if (!Number.isFinite(n)) return '—'
  if (n >= 10000) return `${(n / 10000).toFixed(1)}万`
  return Math.round(n).toLocaleString()
}

const formatPct = (v) => {
  if (v === null || v === undefined || v === '') return '—'
  const n = Number(v)
  if (!Number.isFinite(n)) return '—'
  const pct = n <= 1 ? n * 100 : n
  return `${pct.toFixed(1)}%`
}

const kpiCards = computed(() => {
  const f = props.facts
  if (!f) return []
  if (f.engagement) {
    const videos = f.videos || []
    const maxDev = videos.reduce((m, v) => Math.max(m, Number(v.deviation_x || 0)), 0)
    return [
      { label: '粉丝基数', value: formatNum(f.account?.followers), sub: `采样 ${f.account?.video_count || 0} 条作品` },
      { label: '点赞中位数', value: formatNum(f.engagement.like_median), sub: `均值 ${formatNum(f.engagement.like_mean)}` },
      { label: '最高点赞', value: formatNum(f.engagement.like_max), sub: maxDev ? `最高偏离 ${maxDev}x` : '' },
      {
        label: '爆款 / 半爆数',
        value: `${videos.filter((v) => Number(v.deviation_x || 0) >= 2).length} 条`,
        sub: '偏离中位数 ≥ 2x'
      }
    ]
  }
  if (f.own_videos) {
    const s = f.own_videos.signals || {}
    return [
      { label: '账号粉丝', value: formatNum(f.account?.follower_count), sub: `自有作品 ${f.own_videos.count || 0} 条` },
      { label: '播放中位数', value: formatNum(s.play_median), sub: s.play_max ? `最高 ${formatNum(s.play_max)}` : '' },
      { label: '2 秒跳出中位数', value: formatPct(s.two_sec_bounce_median), sub: s.has_two_sec ? '越低越稳' : '待补采' },
      { label: '完播率中位数', value: formatPct(s.completion_median), sub: s.low_play_count ? `低播 ${s.low_play_count} 条` : '无低播预警' }
    ]
  }
  return []
})

const classFilters = [
  { label: '全部', value: 'all' },
  { label: '爆款', value: 'viral' },
  { label: '半爆', value: 'semi' },
  { label: '正常', value: 'normal' },
  { label: '偏低', value: 'low' }
]

const filteredVideos = computed(() => {
  const list = report.value.per_video_classification || []
  if (videoClassFilter.value === 'all') return list
  return list.filter((v) => {
    const c = String(v.classification || '')
    if (videoClassFilter.value === 'viral') return c.includes('爆款') && !c.includes('半爆')
    if (videoClassFilter.value === 'semi') return c.includes('半爆') || c.includes('突出')
    if (videoClassFilter.value === 'normal') return c.includes('正常')
    if (videoClassFilter.value === 'low') return c.includes('低') || c.includes('不足')
    return true
  })
})

const layerTone = (j) => {
  const t = String(j || '')
  if (t.includes('无明显问题') || t.includes('正常') || t.includes('较好')) return 'ok'
  if (t.includes('数据不足') || t.includes('待') || t.includes('无法判断')) return 'muted'
  if (t.includes('疑似')) return 'warn'
  return 'danger'
}

const tagType = (j) => ({
  ok: 'success',
  muted: 'info',
  warn: 'warning',
  danger: 'danger'
}[layerTone(j)] || 'info')

const classTag = (c) => {
  const t = String(c || '')
  if (t.includes('半爆') || t.includes('突出')) return 'warning'
  if (t.includes('爆款')) return 'danger'
  if (t.includes('低') || t.includes('不足')) return 'info'
  return 'success'
}
</script>

<style lang="scss" scoped>
.report-card {
  display: flex;
  flex-direction: column;
  gap: 20px;
  color: #171a21;
}

.verdict-banner {
  background: linear-gradient(135deg, #fff7f6 0%, #f8fbff 100%);
  border: 1px solid #f4d8d5;
  border-left: 4px solid #ff5a4f;
  border-radius: 12px;
  padding: 16px 18px;
}

.verdict-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
  flex-wrap: wrap;
}

.verdict-label {
  font-size: 12px;
  font-weight: 700;
  color: #e53e3e;
  letter-spacing: 0.04em;
}

.confidence-pill {
  font-size: 11px;
  color: #475569;
  background: rgba(255, 255, 255, 0.88);
  border: 1px solid #e2e8f0;
  padding: 2px 10px;
  border-radius: 999px;
}

.verdict-headline {
  font-size: 17px;
  font-weight: 700;
  line-height: 1.5;
  color: #14171f;
}

.verdict-summary {
  margin: 8px 0 0;
  font-size: 13px;
  line-height: 1.7;
  color: #4b5563;
}

/* KPI 条 */
.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
}

.kpi-tile {
  background: #f8fafd;
  border: 1px solid #e6ecf5;
  border-radius: 10px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.kpi-label {
  font-size: 12px;
  color: #64748b;
}

.kpi-value {
  font-size: 22px;
  font-weight: 700;
  color: #14171f;
  font-variant-numeric: tabular-nums;
}

.kpi-sub {
  font-size: 11px;
  color: #94a3b8;
}

.section-block {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;

  h3 {
    margin: 0;
    font-size: 15px;
    font-weight: 700;
    color: #14171f;
  }

  > span {
    font-size: 12px;
    color: #94a3b8;
  }
}

/* 2x2 四层诊断矩阵 */
.layers-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 12px;
}

.layer-card {
  padding: 14px 16px;
  border-radius: 10px;
  border: 1px solid #e6ecf5;
  background: #fbfcfe;

  &[data-tone='danger'] {
    border-left: 3px solid #ef4444;
    background: #fffafa;
  }
  &[data-tone='warn'] {
    border-left: 3px solid #f59e0b;
    background: #fffdf7;
  }
  &[data-tone='ok'] {
    border-left: 3px solid #10b981;
    background: #f7fefb;
  }
  &[data-tone='muted'] {
    border-left: 3px solid #94a3b8;
  }
}

.layer-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;

  strong {
    font-size: 14px;
    color: #171a21;
  }
}

.layer-reason {
  margin: 0;
  font-size: 13px;
  line-height: 1.65;
  color: #4b5563;
}

/* 双栏洞察区 */
.two-col-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 14px;
}

.insight-card {
  border: 1px solid #e6ecf5;
  border-radius: 12px;
  padding: 16px;
  background: #fbfcfe;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.action-card {
  background: #fffaf9;
  border-color: #f6dfdc;
}

.metric-list,
.takeaway-list {
  margin: 0;
  padding-left: 18px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  font-size: 13px;
  line-height: 1.65;
  color: #374151;
}

.action-list {
  margin: 0;
  padding: 0;
  list-style: none;
  display: flex;
  flex-direction: column;
  gap: 10px;

  li {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    font-size: 13px;
    line-height: 1.65;
    color: #374151;
  }
}

.step-num {
  width: 20px;
  height: 20px;
  border-radius: 999px;
  background: #ff5a4f;
  color: #fff;
  font-size: 11px;
  font-weight: 700;
  display: inline-grid;
  place-items: center;
  flex-shrink: 0;
  margin-top: 2px;
}

/* 逐条作品筛选与表 */
.class-filters {
  display: flex;
  gap: 4px;
}

.mini-chip {
  border: 1px solid #e2e8f0;
  background: #fff;
  color: #64748b;
  font-size: 12px;
  padding: 3px 9px;
  border-radius: 999px;
  cursor: pointer;

  &.active {
    background: #ff5a4f;
    border-color: #ff5a4f;
    color: #fff;
    font-weight: 600;
  }
}

.video-table {
  border-radius: 10px;
  overflow: hidden;
  border: 1px solid #e6ecf5;
}

.low-video-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.low-video-row {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 8px;
  background: #f8fafc;
  border: 1px solid #e6ecf5;
  font-size: 13px;
  line-height: 1.6;
  color: #374151;
}

.low-idx {
  font-size: 11px;
  font-weight: 700;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
  margin-top: 2px;
}

pre {
  white-space: pre-wrap;
  word-break: break-all;
  font-size: 12px;
  color: #4b5563;
}

@media (max-width: 900px) {
  .kpi-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .layers-grid,
  .two-col-grid {
    grid-template-columns: 1fr;
  }
}
</style>
