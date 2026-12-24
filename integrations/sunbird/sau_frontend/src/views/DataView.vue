<template>
  <div class="data-center">
    <!-- ==================== 顶部页头与数据源切换 ==================== -->
    <header class="center-header-card">
      <div class="header-copy">
        <div class="title-row">
          <h1>数据中心</h1>
          <span class="center-badge">流量明细与资产复盘</span>
        </div>
        <p class="subtitle">
          统一汇总抖音同步作品与多平台发布记录，实时追踪播放分布、完播互动表现及账号粉丝资产
        </p>
      </div>

      <div class="header-right">
        <div class="source-switcher" role="tablist">
          <button
            type="button"
            class="source-pill"
            :class="{ active: activeSource === 'douyin' }"
            @click="activeSource = 'douyin'"
          >
            <span>抖音同步作品</span>
            <span class="pill-count">{{ douyinWorks.length }}</span>
          </button>
          <button
            type="button"
            class="source-pill"
            :class="{ active: activeSource === 'publish' }"
            @click="activeSource = 'publish'"
          >
            <span>多平台发布记录</span>
            <span class="pill-count">{{ records.length }}</span>
          </button>
        </div>

        <div class="header-actions">
          <el-button @click="exportCurrentCsv" :disabled="currentExportRows.length === 0">
            <el-icon><Download /></el-icon>
            <span>导出 CSV</span>
          </el-button>
          <el-button type="primary" class="coral-btn" :loading="loading" @click="fetchAllData">
            <el-icon><Refresh /></el-icon>
            <span>刷新数据</span>
          </el-button>
        </div>
      </div>
    </header>

    <!-- ==================== 4 列核心 KPI 指标条 ==================== -->
    <section class="kpi-strip">
      <article class="kpi-card accent-coral">
        <div class="kpi-top">
          <span class="kpi-label">{{ activeSource === 'douyin' ? '同步作品数' : '累计发布数' }}</span>
          <span class="kpi-tag">{{ activeSource === 'douyin' ? '创作者后台' : '分发记录' }}</span>
        </div>
        <div class="kpi-value">{{ activeKpi.count }}</div>
        <div class="kpi-sub">{{ activeKpi.countSub }}</div>
      </article>

      <article class="kpi-card accent-slate">
        <div class="kpi-top">
          <span class="kpi-label">总播放量</span>
          <span class="kpi-tag">自然流量</span>
        </div>
        <div class="kpi-value">{{ formatNumber(activeKpi.totalViews) }}</div>
        <div class="kpi-sub">条均播放 {{ formatNumber(activeKpi.avgViews) }}</div>
      </article>

      <article class="kpi-card accent-amber">
        <div class="kpi-top">
          <span class="kpi-label">总互动量</span>
          <span class="kpi-tag">赞 · 评 · 转</span>
        </div>
        <div class="kpi-value">{{ formatNumber(activeKpi.totalEngagement) }}</div>
        <div class="kpi-sub">
          赞 {{ formatNumber(activeKpi.totalLikes) }} · 评 {{ formatNumber(activeKpi.totalComments) }} · 转 {{ formatNumber(activeKpi.totalShares) }}
        </div>
      </article>

      <article class="kpi-card accent-emerald">
        <div class="kpi-top">
          <span class="kpi-label">{{ activeSource === 'douyin' ? '平均完播率' : '综合互动率' }}</span>
          <span class="kpi-tag">{{ activeSource === 'douyin' ? '留存质量' : '互动效率' }}</span>
        </div>
        <div class="kpi-value">{{ activeKpi.fourthValue }}</div>
        <div class="kpi-sub">{{ activeKpi.fourthSub }}</div>
      </article>
    </section>

    <!-- ==================== 2 列洞察可视化带 ==================== -->
    <section class="insights-grid">
      <!-- 左侧：Top 作品进度尺 / 平台分布条 -->
      <div class="insight-card">
        <div class="card-title-bar">
          <div>
            <h2>{{ activeSource === 'douyin' ? '播放表现 Top 6 作品' : '各平台流量占比分布' }}</h2>
            <p>{{ activeSource === 'douyin' ? '按当前筛选结果排序，直观识别头部爆款作品' : '按多平台成功发布记录统计播放与条数占比' }}</p>
          </div>
          <span class="mini-note">{{ activeSource === 'douyin' ? '单位：播放量' : '多平台汇总' }}</span>
        </div>

        <!-- 抖音同步作品 Top 6 尺 -->
        <div v-if="activeSource === 'douyin'">
          <div v-if="topDouyinWorks.length > 0" class="bar-rank-list">
            <div v-for="(work, idx) in topDouyinWorks" :key="work.id" class="bar-rank-row">
              <div class="rank-head">
                <span class="rank-index" :class="{ top: idx < 3 }">{{ idx + 1 }}</span>
                <span class="rank-title" :title="work.title">{{ work.title || '未命名作品' }}</span>
                <span class="rank-metric">{{ formatNumber(work.play_count) }} 播</span>
              </div>
              <div class="rank-track">
                <div
                  class="rank-fill"
                  :style="{ width: `${Math.max(4, Math.round((work.play_count / maxTopPlay) * 100))}%` }"
                />
              </div>
            </div>
          </div>
          <el-empty v-else :image-size="60" description="暂无同步作品数据，点击右上角「同步数据」拉取" />
        </div>

        <!-- 多平台发布分布条 -->
        <div v-else>
          <div v-if="platformDistribution.length > 0" class="bar-rank-list">
            <div v-for="item in platformDistribution" :key="item.platformType" class="bar-rank-row">
              <div class="rank-head">
                <span class="platform-dot" :style="{ background: platformColor(item.platformType) }" />
                <span class="rank-title">{{ item.name }}（{{ item.count }} 条）</span>
                <span class="rank-metric">{{ formatNumber(item.views) }} 播 · {{ item.sharePct }}%</span>
              </div>
              <div class="rank-track">
                <div
                  class="rank-fill"
                  :style="{
                    width: `${Math.max(4, item.sharePct)}%`,
                    background: platformColor(item.platformType)
                  }"
                />
              </div>
            </div>
          </div>
          <el-empty v-else :image-size="60" description="暂无多平台发布记录" />
        </div>
      </div>

      <!-- 右侧：账号资产与粉丝概览 -->
      <div class="insight-card">
        <div class="card-title-bar">
          <div>
            <h2>账号资产与粉丝</h2>
            <p>已绑定分发账号与粉丝量快照（支持点击校准）</p>
          </div>
          <span class="mini-note">{{ followerAccounts.length }} 个账号</span>
        </div>

        <div v-if="followerAccounts.length > 0" class="account-asset-list">
          <div v-for="acc in followerAccounts" :key="acc.id || acc.filePath" class="account-asset-row">
            <span class="asset-avatar">{{ (acc.userName || '号').slice(0, 1) }}</span>
            <div class="asset-info">
              <div class="asset-name-row">
                <strong>{{ acc.userName || acc.filePath }}</strong>
                <span v-if="acc.type" class="asset-platform">{{ platformName(acc.type) }}</span>
              </div>
              <span class="asset-sub">{{ acc.filePath }}</span>
            </div>

            <div class="asset-follower-col">
              <template v-if="editingFollowerId === acc.id">
                <el-input-number
                  v-model="editingFollowerValue"
                  :min="0"
                  size="small"
                  controls-position="right"
                  style="width: 110px"
                />
                <el-button size="small" type="primary" class="coral-btn" @click="saveFollowerEdit(acc)">
                  保存
                </el-button>
                <el-button size="small" text @click="editingFollowerId = null">取消</el-button>
              </template>
              <template v-else>
                <span class="follower-num">{{ formatNumber(acc.follower_count) }} <small>粉丝</small></span>
                <button
                  v-if="acc.id"
                  type="button"
                  class="icon-edit-btn"
                  title="校准粉丝数"
                  @click="startFollowerEdit(acc)"
                >
                  <el-icon><EditPen /></el-icon>
                </button>
              </template>
            </div>
          </div>
        </div>
        <el-empty v-else :image-size="60" description="暂无绑定账号记录" />
      </div>
    </section>

    <!-- ==================== 主明细数据表卡片 ==================== -->
    <section class="table-card">
      <!-- ===== View A: 抖音同步作品明细 ===== -->
      <template v-if="activeSource === 'douyin'">
        <div class="table-toolbar">
          <div class="filter-chips">
            <button
              type="button"
              class="filter-chip"
              :class="{ active: selectedDouyinAccount === 'all' }"
              @click="selectedDouyinAccount = 'all'"
            >
              全部账号 ({{ douyinWorks.length }})
            </button>
            <button
              v-for="accName in douyinAccountOptions"
              :key="accName"
              type="button"
              class="filter-chip"
              :class="{ active: selectedDouyinAccount === accName }"
              @click="selectedDouyinAccount = accName"
            >
              {{ accName }}
            </button>
          </div>

          <div class="toolbar-right">
            <el-input
              v-model="douyinSearch"
              placeholder="搜索作品标题..."
              :prefix-icon="Search"
              clearable
              style="width: 210px"
            />
            <el-select v-model="douyinSortBy" style="width: 138px">
              <el-option label="最新发布" value="published_at" />
              <el-option label="播放最高" value="play_count" />
              <el-option label="点赞最高" value="like_count" />
              <el-option label="完播最高" value="completion_rate" />
              <el-option label="互动率最高" value="engagement_rate" />
            </el-select>
          </div>
        </div>

        <el-table
          :data="filteredDouyinWorks"
          v-loading="loading"
          style="width: 100%"
          class="sunbird-table"
        >
          <el-table-column label="作品标题与账号" min-width="260">
            <template #default="{ row }">
              <div class="work-title-cell">
                <div class="work-title-line">
                  <span class="work-title-text" :title="row.title">{{ row.title || '未命名作品' }}</span>
                  <a
                    v-if="row.video_url"
                    :href="row.video_url"
                    target="_blank"
                    rel="noopener noreferrer"
                    class="ext-link"
                    title="打开原作品"
                  >
                    <el-icon><TopRight /></el-icon>
                  </a>
                </div>
                <div class="work-meta-line">
                  <span v-if="row.account_name" class="mini-account-tag">{{ row.account_name }}</span>
                  <span>{{ formatShortDate(row.published_at) }}</span>
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="播放量" width="140" align="right">
            <template #default="{ row }">
              <div class="play-metric-cell">
                <strong class="num-strong">{{ formatNumber(row.play_count) }}</strong>
                <div class="mini-bar">
                  <span :style="{ width: `${Math.min(100, Math.round((row.play_count / maxFilteredPlay) * 100))}%` }" />
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="点赞" width="88" align="right">
            <template #default="{ row }">
              <span class="num-tabular">{{ formatNumber(row.like_count) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="评论" width="80" align="right">
            <template #default="{ row }">
              <span class="num-tabular">{{ formatNumber(row.comment_count) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="分享" width="80" align="right">
            <template #default="{ row }">
              <span class="num-tabular">{{ formatNumber(row.share_count) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="收藏" width="80" align="right">
            <template #default="{ row }">
              <span class="num-tabular">{{ formatNumber(row.collect_count) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="互动率" width="96" align="right">
            <template #default="{ row }">
              <span class="rate-pill" :class="engagementTier(calcWorkEngagementRate(row))">
                {{ formatPercent(calcWorkEngagementRate(row)) }}
              </span>
            </template>
          </el-table-column>

          <el-table-column label="完播 / 5s 完播" width="132" align="right">
            <template #default="{ row }">
              <div class="dual-metric">
                <strong>{{ formatMetricPct(row.completion_rate) }}</strong>
                <small>5s {{ formatMetricPct(row.five_sec_completion_rate) }}</small>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="2s 跳出" width="88" align="right">
            <template #default="{ row }">
              <span class="num-muted">{{ formatMetricPct(row.two_sec_bounce_rate) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="净涨粉" width="86" align="right">
            <template #default="{ row }">
              <span v-if="Number(row.follower_delta) > 0" class="gain-pill">
                +{{ formatNumber(row.follower_delta) }}
              </span>
              <span v-else class="num-muted">{{ row.follower_delta ?? '-' }}</span>
            </template>
          </el-table-column>
        </el-table>

        <el-empty v-if="!loading && filteredDouyinWorks.length === 0" description="暂无匹配的同步作品数据" />
      </template>

      <!-- ===== View B: 多平台发布记录明细 ===== -->
      <template v-else>
        <div class="table-toolbar">
          <div class="filter-chips">
            <button
              v-for="pf in PLATFORM_FILTERS"
              :key="pf.value"
              type="button"
              class="filter-chip"
              :class="{ active: filterPlatform === pf.value }"
              @click="filterPlatform = pf.value"
            >
              {{ pf.label }}
            </button>
          </div>

          <div class="toolbar-right">
            <el-select v-model="filterStatus" placeholder="全部状态" clearable style="width: 112px">
              <el-option label="发布成功" value="success" />
              <el-option label="发布失败" value="failed" />
            </el-select>
            <el-input
              v-model="searchTitle"
              placeholder="搜索发布标题..."
              :prefix-icon="Search"
              clearable
              style="width: 190px"
            />
            <div class="edit-mode-toggle">
              <span>编辑指标</span>
              <el-switch v-model="inlineEditMode" size="small" />
            </div>
          </div>
        </div>

        <el-table
          :data="filteredRecords"
          v-loading="loading"
          style="width: 100%"
          class="sunbird-table"
        >
          <el-table-column label="平台" width="92">
            <template #default="{ row }">
              <span
                class="platform-pill"
                :style="{
                  background: platformSoftBg(row.platform_type),
                  color: platformColor(row.platform_type)
                }"
              >
                {{ platformName(row.platform_type) }}
              </span>
            </template>
          </el-table-column>

          <el-table-column prop="title" label="作品标题" min-width="200" show-overflow-tooltip>
            <template #default="{ row }">
              <span class="work-title-text">{{ row.title || '未命名发布' }}</span>
            </template>
          </el-table-column>

          <el-table-column label="分发账号" min-width="170">
            <template #default="{ row }">
              <div class="account-stack">
                <div v-for="(name, idx) in getAccountNames(row)" :key="idx" class="account-cell">
                  <span class="account-name">{{ name }}</span>
                  <span v-if="getAccountFollower(name) !== null" class="account-fans">
                    {{ formatNumber(getAccountFollower(name)) }}粉
                  </span>
                </div>
              </div>
            </template>
          </el-table-column>

          <el-table-column label="播放" width="112" align="right" sortable prop="views">
            <template #default="{ row }">
              <el-input-number
                v-if="inlineEditMode"
                v-model="row.views"
                :min="0"
                size="small"
                controls-position="right"
                style="width: 96px"
                @change="onStatsChange(row)"
              />
              <strong v-else class="num-strong">{{ formatNumber(row.views) }}</strong>
            </template>
          </el-table-column>

          <el-table-column label="点赞" width="100" align="right" sortable prop="likes">
            <template #default="{ row }">
              <el-input-number
                v-if="inlineEditMode"
                v-model="row.likes"
                :min="0"
                size="small"
                controls-position="right"
                style="width: 84px"
                @change="onStatsChange(row)"
              />
              <span v-else class="num-tabular">{{ formatNumber(row.likes) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="评论" width="92" align="right" sortable prop="comments">
            <template #default="{ row }">
              <el-input-number
                v-if="inlineEditMode"
                v-model="row.comments"
                :min="0"
                size="small"
                controls-position="right"
                style="width: 78px"
                @change="onStatsChange(row)"
              />
              <span v-else class="num-tabular">{{ formatNumber(row.comments) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="分享" width="92" align="right" sortable prop="shares">
            <template #default="{ row }">
              <el-input-number
                v-if="inlineEditMode"
                v-model="row.shares"
                :min="0"
                size="small"
                controls-position="right"
                style="width: 78px"
                @change="onStatsChange(row)"
              />
              <span v-else class="num-tabular">{{ formatNumber(row.shares) }}</span>
            </template>
          </el-table-column>

          <el-table-column label="互动率" width="94" align="right">
            <template #default="{ row }">
              <span class="rate-pill" :class="engagementTier(calcRecordEngagementRate(row))">
                {{ formatPercent(calcRecordEngagementRate(row)) }}
              </span>
            </template>
          </el-table-column>

          <el-table-column label="状态" width="84">
            <template #default="{ row }">
              <span class="status-pill" :class="row.status === 'success' ? 'ok' : 'fail'">
                <i />
                {{ row.status === 'success' ? '成功' : '失败' }}
              </span>
            </template>
          </el-table-column>

          <el-table-column label="发布 / 刷新时间" width="164">
            <template #default="{ row }">
              <div class="time-stack">
                <span>{{ formatShortDate(row.created_at) }}</span>
                <small v-if="row.last_refresh_at">更新 {{ formatShortDate(row.last_refresh_at) }}</small>
              </div>
            </template>
          </el-table-column>
        </el-table>

        <el-empty v-if="!loading && filteredRecords.length === 0" description="暂无多平台发布数据" />
      </template>
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { Refresh, Download, Search, EditPen, TopRight } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { publishApi } from '@/api/publish'
import { ownContentApi } from '@/api/ownContent'

const loading = ref(false)
const activeSource = ref('douyin')
const initialAutoSwitched = ref(false)

// 两路数据源
const douyinWorks = ref([])
const records = ref([])
const followerAccounts = ref([])
const accountNameCache = ref({})
const accountFollowers = ref({})

// 抖音同步作品筛选
const selectedDouyinAccount = ref('all')
const douyinSearch = ref('')
const douyinSortBy = ref('published_at')

// 多平台发布记录筛选
const PLATFORM_FILTERS = [
  { value: 'all', label: '全部平台' },
  { value: 3, label: '抖音' },
  { value: 2, label: '视频号' },
  { value: 1, label: '小红书' },
  { value: 4, label: '快手' }
]
const filterPlatform = ref('all')
const filterStatus = ref(null)
const searchTitle = ref('')
const inlineEditMode = ref(false)

// 账号粉丝数校准
const editingFollowerId = ref(null)
const editingFollowerValue = ref(0)

const platformName = (type) => {
  const map = { 1: '小红书', 2: '视频号', 3: '抖音', 4: '快手' }
  return map[Number(type)] || '未知平台'
}

const platformColor = (type) => {
  const map = { 3: '#0f172a', 2: '#ea580c', 1: '#ef4444', 4: '#f97316' }
  return map[Number(type)] || '#64748b'
}

const platformSoftBg = (type) => {
  const map = {
    3: 'rgba(15, 23, 42, 0.08)',
    2: 'rgba(234, 88, 12, 0.1)',
    1: 'rgba(239, 68, 68, 0.1)',
    4: 'rgba(249, 115, 22, 0.1)'
  }
  return map[Number(type)] || '#f1f5f9'
}

const formatNumber = (n) => {
  const val = Number(n) || 0
  if (val >= 10000) return `${(val / 10000).toFixed(1)}万`
  return val.toLocaleString()
}

const formatPercent = (ratio) => {
  if (ratio === null || ratio === undefined || Number.isNaN(ratio)) return '-'
  return `${(Number(ratio) * 100).toFixed(1)}%`
}

const normalizePct = (raw) => {
  if (raw === null || raw === undefined || raw === '') return null
  const num = Number(raw)
  if (Number.isNaN(num)) return null
  return num > 1 ? num / 100 : num
}

const formatMetricPct = (raw) => {
  const pct = normalizePct(raw)
  if (pct === null) return '-'
  return `${(pct * 100).toFixed(1)}%`
}

const formatShortDate = (raw) => {
  if (!raw) return '-'
  return String(raw).replace('T', ' ').slice(0, 16)
}

const calcWorkEngagementRate = (row) => {
  const plays = Number(row.play_count) || 0
  if (plays <= 0) return null
  const eng = (Number(row.like_count) || 0) + (Number(row.comment_count) || 0) + (Number(row.share_count) || 0)
  return eng / plays
}

const calcRecordEngagementRate = (row) => {
  const plays = Number(row.views) || 0
  if (plays <= 0) return null
  const eng = (Number(row.likes) || 0) + (Number(row.comments) || 0) + (Number(row.shares) || 0)
  return eng / plays
}

const engagementTier = (ratio) => {
  if (ratio === null || ratio === undefined) return 'muted'
  if (ratio >= 0.05) return 'high'
  if (ratio >= 0.02) return 'mid'
  return 'low'
}

// 抖音作品过滤与排序
const douyinAccountOptions = computed(() => {
  const set = new Set()
  for (const w of douyinWorks.value) {
    if (w.account_name) set.add(w.account_name)
  }
  return Array.from(set)
})

const filteredDouyinWorks = computed(() => {
  let list = [...douyinWorks.value]
  if (selectedDouyinAccount.value !== 'all') {
    list = list.filter((w) => w.account_name === selectedDouyinAccount.value)
  }
  if (douyinSearch.value.trim()) {
    const q = douyinSearch.value.trim().toLowerCase()
    list = list.filter((w) => (w.title || '').toLowerCase().includes(q))
  }
  list.sort((a, b) => {
    if (douyinSortBy.value === 'play_count') return (b.play_count || 0) - (a.play_count || 0)
    if (douyinSortBy.value === 'like_count') return (b.like_count || 0) - (a.like_count || 0)
    if (douyinSortBy.value === 'completion_rate') {
      return (normalizePct(b.completion_rate) || 0) - (normalizePct(a.completion_rate) || 0)
    }
    if (douyinSortBy.value === 'engagement_rate') {
      return (calcWorkEngagementRate(b) || 0) - (calcWorkEngagementRate(a) || 0)
    }
    return String(b.published_at || '').localeCompare(String(a.published_at || ''))
  })
  return list
})

const maxFilteredPlay = computed(() => {
  return Math.max(1, ...filteredDouyinWorks.value.map((w) => Number(w.play_count) || 0))
})

const topDouyinWorks = computed(() => {
  return [...filteredDouyinWorks.value]
    .sort((a, b) => (b.play_count || 0) - (a.play_count || 0))
    .slice(0, 6)
})

const maxTopPlay = computed(() => {
  return Math.max(1, ...topDouyinWorks.value.map((w) => Number(w.play_count) || 0))
})

// 多平台发布记录过滤
const filteredRecords = computed(() => {
  let list = records.value
  if (filterPlatform.value !== 'all') {
    list = list.filter((r) => Number(r.platform_type) === Number(filterPlatform.value))
  }
  if (filterStatus.value) {
    list = list.filter((r) => r.status === filterStatus.value)
  }
  if (searchTitle.value.trim()) {
    const q = searchTitle.value.trim().toLowerCase()
    list = list.filter((r) => (r.title || '').toLowerCase().includes(q))
  }
  return list
})

const platformDistribution = computed(() => {
  const success = records.value.filter((r) => r.status === 'success')
  const totalViews = success.reduce((s, r) => s + (Number(r.views) || 0), 0)
  const grouped = {}
  for (const row of success) {
    const key = Number(row.platform_type) || 0
    if (!grouped[key]) {
      grouped[key] = { platformType: key, name: platformName(key), count: 0, views: 0 }
    }
    grouped[key].count++
    grouped[key].views += Number(row.views) || 0
  }
  return Object.values(grouped)
    .map((item) => ({
      ...item,
      sharePct: totalViews > 0 ? Math.round((item.views / totalViews) * 100) : Math.round((item.count / Math.max(1, success.length)) * 100)
    }))
    .sort((a, b) => b.views - a.views || b.count - a.count)
})

// 动态 KPI 聚合
const activeKpi = computed(() => {
  if (activeSource.value === 'douyin') {
    const list = filteredDouyinWorks.value
    const count = list.length
    const totalViews = list.reduce((s, r) => s + (Number(r.play_count) || 0), 0)
    const totalLikes = list.reduce((s, r) => s + (Number(r.like_count) || 0), 0)
    const totalComments = list.reduce((s, r) => s + (Number(r.comment_count) || 0), 0)
    const totalShares = list.reduce((s, r) => s + (Number(r.share_count) || 0), 0)
    const compList = list.map((r) => normalizePct(r.completion_rate)).filter((v) => v !== null)
    const fiveList = list.map((r) => normalizePct(r.five_sec_completion_rate)).filter((v) => v !== null)
    const avgComp = compList.length ? compList.reduce((a, b) => a + b, 0) / compList.length : null
    const avgFive = fiveList.length ? fiveList.reduce((a, b) => a + b, 0) / fiveList.length : null
    const totalGain = list.reduce((s, r) => s + (Number(r.follower_delta) || 0), 0)
    return {
      count,
      countSub: `覆盖 ${douyinAccountOptions.value.length || 1} 个账号 · 净涨粉 +${formatNumber(totalGain)}`,
      totalViews,
      avgViews: count > 0 ? Math.round(totalViews / count) : 0,
      totalEngagement: totalLikes + totalComments + totalShares,
      totalLikes,
      totalComments,
      totalShares,
      fourthValue: avgComp !== null ? `${(avgComp * 100).toFixed(1)}%` : '-',
      fourthSub: avgFive !== null ? `5 秒平均完播 ${(avgFive * 100).toFixed(1)}%` : '待同步完播明细'
    }
  }

  const list = filteredRecords.value
  const success = list.filter((r) => r.status === 'success')
  const count = success.length
  const totalViews = success.reduce((s, r) => s + (Number(r.views) || 0), 0)
  const totalLikes = success.reduce((s, r) => s + (Number(r.likes) || 0), 0)
  const totalComments = success.reduce((s, r) => s + (Number(r.comments) || 0), 0)
  const totalShares = success.reduce((s, r) => s + (Number(r.shares) || 0), 0)
  const totalEngagement = totalLikes + totalComments + totalShares
  const engRate = totalViews > 0 ? totalEngagement / totalViews : null
  const maxViews = success.reduce((m, r) => Math.max(m, Number(r.views) || 0), 0)
  const successRate = list.length > 0 ? Math.round((success.length / list.length) * 100) : 0
  return {
    count,
    countSub: `共 ${list.length} 条记录 · 成功率 ${successRate}%`,
    totalViews,
    avgViews: count > 0 ? Math.round(totalViews / count) : 0,
    totalEngagement,
    totalLikes,
    totalComments,
    totalShares,
    fourthValue: engRate !== null ? `${(engRate * 100).toFixed(2)}%` : '-',
    fourthSub: `最高单条播放 ${formatNumber(maxViews)}`
  }
})

const getAccountNames = (row) => {
  const files = row.account_list || []
  return files.map((f) => accountNameCache.value[f] || String(f).replace('.json', ''))
}

const getAccountFollower = (accountName) => {
  return accountFollowers.value[accountName] ?? null
}

// 并发加载全部数据
const fetchAllData = async () => {
  loading.value = true
  try {
    const [worksRes, recordsRes, followersRes] = await Promise.allSettled([
      ownContentApi.getAllDouyinWorks(200),
      publishApi.getPublishRecords(),
      publishApi.getAccountFollowers()
    ])

    if (worksRes.status === 'fulfilled' && worksRes.value?.code === 200) {
      douyinWorks.value = (worksRes.value.data || []).map((w) => ({
        ...w,
        play_count: Number(w.play_count || 0),
        like_count: Number(w.like_count || 0),
        comment_count: Number(w.comment_count || 0),
        share_count: Number(w.share_count || 0),
        collect_count: Number(w.collect_count || 0)
      }))
    }

    if (recordsRes.status === 'fulfilled' && recordsRes.value?.code === 200) {
      records.value = (recordsRes.value.data || []).map((r) => ({
        ...r,
        views: Number(r.views || 0),
        likes: Number(r.likes || 0),
        comments: Number(r.comments || 0),
        shares: Number(r.shares || 0)
      }))
    }

    if (followersRes.status === 'fulfilled' && followersRes.value?.code === 200) {
      const list = followersRes.value.data || []
      followerAccounts.value = list.map((acc) => ({
        ...acc,
        follower_count: Number(acc.follower_count || 0)
      }))
      const followers = {}
      const nameMap = {}
      for (const acc of followerAccounts.value) {
        if (acc.filePath) nameMap[acc.filePath] = acc.userName
        if (acc.userName) followers[acc.userName] = acc.follower_count
      }
      accountNameCache.value = nameMap
      accountFollowers.value = followers
    }

    if (!initialAutoSwitched.value) {
      initialAutoSwitched.value = true
      if (douyinWorks.value.length === 0 && records.value.length > 0) {
        activeSource.value = 'publish'
      }
    }
  } catch (error) {
    console.error('获取数据中心数据失败:', error)
    ElMessage.error('获取数据失败')
  } finally {
    loading.value = false
  }
}

// 账号粉丝数行内校准
const startFollowerEdit = (acc) => {
  editingFollowerId.value = acc.id
  editingFollowerValue.value = Number(acc.follower_count || 0)
}

const saveFollowerEdit = async (acc) => {
  try {
    const res = await publishApi.updateAccountFollower(acc.id, editingFollowerValue.value)
    if (res.code === 200) {
      acc.follower_count = editingFollowerValue.value
      if (acc.userName) accountFollowers.value[acc.userName] = editingFollowerValue.value
      editingFollowerId.value = null
      ElMessage.success('粉丝数已更新')
    }
  } catch (error) {
    console.error('更新粉丝数失败:', error)
  }
}

// 防抖自动保存多平台指标
const saveTimers = {}
const onStatsChange = (row) => {
  if (saveTimers[row.id]) clearTimeout(saveTimers[row.id])
  saveTimers[row.id] = setTimeout(async () => {
    try {
      await publishApi.updateStats({
        id: row.id,
        views: row.views,
        likes: row.likes,
        comments: row.comments,
        shares: row.shares
      })
      ElMessage.success({ message: '指标已自动保存', duration: 1400 })
    } catch {
      // handled by interceptor
    }
  }, 700)
}

// CSV 导出
const currentExportRows = computed(() =>
  activeSource.value === 'douyin' ? filteredDouyinWorks.value : filteredRecords.value
)

const csvEscape = (val) => {
  const str = String(val ?? '')
  return /[",\n]/.test(str) ? `"${str.replace(/"/g, '""')}"` : str
}

const exportCurrentCsv = () => {
  const rows = currentExportRows.value
  if (!rows.length) return
  let header = []
  let body = []
  if (activeSource.value === 'douyin') {
    header = ['账号', '作品标题', '发布时间', '播放量', '点赞', '评论', '分享', '收藏', '完播率', '5秒完播率', '2秒跳出率', '净涨粉']
    body = rows.map((r) => [
      r.account_name || '',
      r.title || '',
      formatShortDate(r.published_at),
      r.play_count,
      r.like_count,
      r.comment_count,
      r.share_count,
      r.collect_count,
      formatMetricPct(r.completion_rate),
      formatMetricPct(r.five_sec_completion_rate),
      formatMetricPct(r.two_sec_bounce_rate),
      r.follower_delta ?? ''
    ])
  } else {
    header = ['平台', '作品标题', '分发账号', '播放', '点赞', '评论', '分享', '状态', '发布时间']
    body = rows.map((r) => [
      platformName(r.platform_type),
      r.title || '',
      getAccountNames(r).join(' / '),
      r.views,
      r.likes,
      r.comments,
      r.shares,
      r.status === 'success' ? '成功' : '失败',
      formatShortDate(r.created_at)
    ])
  }
  const csvText = '\uFEFF' + [header, ...body].map((line) => line.map(csvEscape).join(',')).join('\n')
  const blob = new Blob([csvText], { type: 'text/csv;charset=utf-8;' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `sunbird_${activeSource.value}_data_${new Date().toISOString().slice(0, 10)}.csv`
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
  URL.revokeObjectURL(url)
  ElMessage.success(`已导出 ${rows.length} 条数据`)
}

onMounted(() => {
  fetchAllData()
  window.addEventListener('sunbird:sync-data', fetchAllData)
})

onBeforeUnmount(() => {
  window.removeEventListener('sunbird:sync-data', fetchAllData)
  Object.values(saveTimers).forEach((t) => clearTimeout(t))
})
</script>

<style lang="scss" scoped>
.data-center {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.coral-btn {
  --el-button-bg-color: #ff5a4f;
  --el-button-border-color: #ff5a4f;
  --el-button-hover-bg-color: #ff6e64;
  --el-button-hover-border-color: #ff6e64;
  --el-button-active-bg-color: #e8483d;
  --el-button-active-border-color: #e8483d;
}

/* ==================== 顶栏 ==================== */
.center-header-card {
  display: flex;
  justify-content: space-between;
  align-items: flex-end;
  gap: 16px;
  flex-wrap: wrap;
  padding: 20px 24px;
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04);

  .header-copy {
    .title-row {
      display: flex;
      align-items: center;
      gap: 10px;
    }

    h1 {
      margin: 0;
      font-size: 22px;
      font-weight: 700;
      color: #0f172a;
    }

    .center-badge {
      font-size: 11px;
      font-weight: 700;
      padding: 3px 10px;
      border-radius: 999px;
      background: rgba(255, 90, 79, 0.1);
      color: #ff5a4f;
      border: 1px solid rgba(255, 90, 79, 0.24);
    }

    .subtitle {
      margin: 6px 0 0;
      font-size: 13px;
      color: #64748b;
    }
  }

  .header-right {
    display: flex;
    align-items: center;
    gap: 12px;
    flex-wrap: wrap;
  }

  .source-switcher {
    display: inline-flex;
    gap: 4px;
    padding: 4px;
    background: #f1f5f9;
    border-radius: 11px;
    border: 1px solid #e2e8f0;

    .source-pill {
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 7px 13px;
      border-radius: 8px;
      border: none;
      background: transparent;
      color: #475569;
      font-size: 12.5px;
      font-weight: 600;
      cursor: pointer;
      transition: all 0.16s ease;

      .pill-count {
        font-size: 11px;
        padding: 1px 6px;
        border-radius: 999px;
        background: rgba(100, 116, 139, 0.14);
        color: #475569;
      }

      &.active {
        background: #ffffff;
        color: #0f172a;
        box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08);

        .pill-count {
          background: rgba(255, 90, 79, 0.14);
          color: #ff5a4f;
        }
      }
    }
  }

  .header-actions {
    display: flex;
    gap: 8px;
  }
}

/* ==================== KPI 指标条 ==================== */
.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.kpi-card {
  position: relative;
  padding: 18px 20px;
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.03);
  overflow: hidden;

  &::before {
    content: '';
    position: absolute;
    left: 0;
    top: 14px;
    bottom: 14px;
    width: 3.5px;
    border-radius: 0 4px 4px 0;
  }

  &.accent-coral::before { background: #ff5a4f; }
  &.accent-slate::before { background: #0f172a; }
  &.accent-amber::before { background: #f59e0b; }
  &.accent-emerald::before { background: #10b981; }

  .kpi-top {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;
  }

  .kpi-label {
    font-size: 13px;
    font-weight: 600;
    color: #475569;
  }

  .kpi-tag {
    font-size: 11px;
    padding: 2px 7px;
    border-radius: 6px;
    background: #f8fafc;
    color: #94a3b8;
    border: 1px solid #eef2f7;
  }

  .kpi-value {
    margin-top: 10px;
    font-size: 28px;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.15;
    font-variant-numeric: tabular-nums;
  }

  .kpi-sub {
    margin-top: 7px;
    font-size: 12px;
    color: #64748b;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
}

/* ==================== 2 列洞察带 ==================== */
.insights-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr);
  gap: 16px;
}

.insight-card {
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  padding: 18px 20px;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.03);

  .card-title-bar {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 12px;
    margin-bottom: 14px;

    h2 {
      margin: 0;
      font-size: 15px;
      font-weight: 700;
      color: #0f172a;
    }

    p {
      margin: 3px 0 0;
      font-size: 12px;
      color: #64748b;
    }

    .mini-note {
      flex-shrink: 0;
      font-size: 11.5px;
      font-weight: 600;
      padding: 3px 9px;
      border-radius: 999px;
      background: #f1f5f9;
      color: #475569;
    }
  }
}

.bar-rank-list {
  display: flex;
  flex-direction: column;
  gap: 11px;
}

.bar-rank-row {
  display: flex;
  flex-direction: column;
  gap: 5px;

  .rank-head {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 12.5px;
  }

  .rank-index {
    width: 19px;
    height: 19px;
    border-radius: 6px;
    background: #f1f5f9;
    color: #64748b;
    font-size: 11px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;

    &.top {
      background: rgba(255, 90, 79, 0.12);
      color: #ff5a4f;
    }
  }

  .platform-dot {
    width: 9px;
    height: 9px;
    border-radius: 50%;
    flex-shrink: 0;
  }

  .rank-title {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
    color: #1e293b;
    font-weight: 600;
  }

  .rank-metric {
    flex-shrink: 0;
    font-size: 12px;
    font-weight: 700;
    color: #0f172a;
    font-variant-numeric: tabular-nums;
  }

  .rank-track {
    height: 7px;
    border-radius: 999px;
    background: #f1f5f9;
    overflow: hidden;
  }

  .rank-fill {
    height: 100%;
    border-radius: 999px;
    background: linear-gradient(90deg, #ff7a6b, #ff5a4f);
    transition: width 0.3s ease;
  }
}

.account-asset-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  max-height: 240px;
  overflow-y: auto;
}

.account-asset-row {
  display: flex;
  align-items: center;
  gap: 11px;
  padding: 10px 12px;
  border-radius: 12px;
  background: #f8fafc;
  border: 1px solid #eef2f7;

  .asset-avatar {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    background: #0f172a;
    color: #ffffff;
    font-size: 13px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .asset-info {
    flex: 1;
    min-width: 0;

    .asset-name-row {
      display: flex;
      align-items: center;
      gap: 6px;

      strong {
        font-size: 13.5px;
        color: #0f172a;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }

      .asset-platform {
        font-size: 10.5px;
        padding: 1px 6px;
        border-radius: 5px;
        background: #e2e8f0;
        color: #475569;
        font-weight: 600;
      }
    }

    .asset-sub {
      display: block;
      margin-top: 2px;
      font-size: 11px;
      color: #94a3b8;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }
  }

  .asset-follower-col {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-shrink: 0;

    .follower-num {
      font-size: 14px;
      font-weight: 800;
      color: #0f172a;
      font-variant-numeric: tabular-nums;

      small {
        font-size: 11px;
        font-weight: 500;
        color: #64748b;
      }
    }

    .icon-edit-btn {
      width: 26px;
      height: 26px;
      border-radius: 7px;
      border: 1px solid #e2e8f0;
      background: #ffffff;
      color: #64748b;
      display: inline-flex;
      align-items: center;
      justify-content: center;
      cursor: pointer;

      &:hover {
        color: #ff5a4f;
        border-color: #ff5a4f;
      }
    }
  }
}

/* ==================== 明细表格卡片 ==================== */
.table-card {
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  padding: 18px 20px 20px;
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.03);
}

.table-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 16px;

  .filter-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .filter-chip {
    padding: 6px 12px;
    border-radius: 999px;
    border: 1px solid #e2e8f0;
    background: #f8fafc;
    color: #475569;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.15s ease;

    &:hover {
      border-color: #cbd5e1;
      color: #0f172a;
    }

    &.active {
      background: #ff5a4f;
      border-color: #ff5a4f;
      color: #ffffff;
    }
  }

  .toolbar-right {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .edit-mode-toggle {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 5px 11px;
    border-radius: 9px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    font-size: 12px;
    font-weight: 600;
    color: #475569;
  }
}

.sunbird-table {
  :deep(th.el-table__cell) {
    background: #f8fafc;
    color: #475569;
    font-size: 12px;
    font-weight: 700;
  }

  :deep(td.el-table__cell) {
    padding: 12px 0;
  }
}

.work-title-cell {
  display: flex;
  flex-direction: column;
  gap: 4px;

  .work-title-line {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  .ext-link {
    display: inline-flex;
    color: #94a3b8;
    flex-shrink: 0;

    &:hover {
      color: #ff5a4f;
    }
  }

  .work-meta-line {
    display: flex;
    align-items: center;
    gap: 8px;
    font-size: 11.5px;
    color: #94a3b8;
  }

  .mini-account-tag {
    padding: 1px 6px;
    border-radius: 5px;
    background: #f1f5f9;
    color: #475569;
    font-weight: 600;
  }
}

.work-title-text {
  font-size: 13.5px;
  font-weight: 600;
  color: #0f172a;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.play-metric-cell {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  gap: 4px;

  .mini-bar {
    width: 72px;
    height: 4px;
    border-radius: 999px;
    background: #f1f5f9;
    overflow: hidden;

    span {
      display: block;
      height: 100%;
      border-radius: 999px;
      background: #ff5a4f;
    }
  }
}

.num-strong {
  font-size: 14px;
  font-weight: 800;
  color: #0f172a;
  font-variant-numeric: tabular-nums;
}

.num-tabular {
  font-size: 13px;
  font-weight: 600;
  color: #334155;
  font-variant-numeric: tabular-nums;
}

.num-muted {
  font-size: 12.5px;
  color: #64748b;
  font-variant-numeric: tabular-nums;
}

.dual-metric {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  font-variant-numeric: tabular-nums;

  strong {
    font-size: 13px;
    color: #0f172a;
  }

  small {
    font-size: 11px;
    color: #94a3b8;
  }
}

.rate-pill {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;

  &.high {
    background: rgba(16, 185, 129, 0.12);
    color: #059669;
  }

  &.mid {
    background: rgba(245, 158, 11, 0.12);
    color: #d97706;
  }

  &.low {
    background: #f1f5f9;
    color: #475569;
  }

  &.muted {
    background: transparent;
    color: #94a3b8;
  }
}

.gain-pill {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  background: rgba(16, 185, 129, 0.12);
  color: #059669;
  font-size: 12px;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
}

.platform-pill {
  display: inline-block;
  padding: 3px 9px;
  border-radius: 7px;
  font-size: 11.5px;
  font-weight: 700;
}

.account-stack {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.account-cell {
  display: flex;
  align-items: center;
  gap: 6px;

  .account-name {
    font-size: 13px;
    font-weight: 600;
    color: #1e293b;
  }

  .account-fans {
    font-size: 11px;
    color: #64748b;
    background: #f1f5f9;
    padding: 1px 6px;
    border-radius: 5px;
  }
}

.status-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  font-weight: 600;

  i {
    width: 7px;
    height: 7px;
    border-radius: 50%;
  }

  &.ok {
    color: #059669;
    i { background: #10b981; }
  }

  &.fail {
    color: #dc2626;
    i { background: #ef4444; }
  }
}

.time-stack {
  display: flex;
  flex-direction: column;
  font-size: 12px;
  color: #475569;
  font-variant-numeric: tabular-nums;

  small {
    font-size: 11px;
    color: #94a3b8;
  }
}

@media (max-width: 1100px) {
  .kpi-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .insights-grid {
    grid-template-columns: 1fr;
  }
}
</style>
