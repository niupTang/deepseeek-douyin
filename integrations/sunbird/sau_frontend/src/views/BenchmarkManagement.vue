<template>
  <div class="benchmark-page">
    <!-- ==================== 顶部页头 + 快速添加对标栏 ==================== -->
    <header class="bm-header-card">
      <div class="header-top">
        <div class="header-copy">
          <div class="title-row">
            <h1>对标雷达</h1>
            <span class="bm-badge">创作者情报库</span>
          </div>
          <p class="subtitle">
            持续追踪行业头部创作者，沉淀高互动作品样本、开头钩子结构与可复刻脚本套路
          </p>
        </div>

        <div class="header-actions">
          <el-button @click="router.push('/benchmark-search')">
            <el-icon><Search /></el-icon>
            <span>抖音搜对标</span>
          </el-button>
          <el-button @click="piDrawerVisible = true">
            <el-icon><MagicStick /></el-icon>
            <span>AI 分析助手</span>
          </el-button>
          <el-button :loading="loading" @click="fetchAccounts">
            <el-icon><Refresh /></el-icon>
            <span>刷新</span>
          </el-button>
        </div>
      </div>

      <!-- 一体化快速入库条 -->
      <div class="quick-add-bar">
        <div class="add-input-wrap">
          <el-icon class="add-icon"><Link /></el-icon>
          <el-input
            v-model="homepageUrl"
            placeholder="粘贴抖音对标账号主页链接（如 https://www.douyin.com/user/...），回车一键入库并拉取作品"
            clearable
            class="add-input"
            @keyup.enter="addAccount"
          />
        </div>
        <el-button type="primary" class="coral-btn add-submit-btn" :loading="adding" @click="addAccount">
          <el-icon><Plus /></el-icon>
          <span>添加并同步</span>
        </el-button>
      </div>
    </header>

    <!-- ==================== 4 列情报概览 KPI ==================== -->
    <section class="kpi-strip">
      <article class="kpi-card accent-coral">
        <span class="kpi-label">追踪对标账号</span>
        <div class="kpi-value">{{ accounts.length }}</div>
        <div class="kpi-sub">
          正常 {{ syncedAccountCount }} 个
          <template v-if="failedAccountCount > 0"> · 异常 {{ failedAccountCount }} 个</template>
        </div>
      </article>

      <article class="kpi-card accent-slate">
        <span class="kpi-label">已入库作品样本</span>
        <div class="kpi-value">{{ formatNumber(totalSyncedVideos) }}</div>
        <div class="kpi-sub">可供拆解与 MCP 创作上下文检索</div>
      </article>

      <article class="kpi-card accent-amber">
        <span class="kpi-label">对标总粉丝体量</span>
        <div class="kpi-value">{{ formatNumber(totalFollowers) }}</div>
        <div class="kpi-sub">覆盖 {{ accounts.length }} 个头部创作者池</div>
      </article>

      <article class="kpi-card accent-emerald">
        <span class="kpi-label">对标总获赞规模</span>
        <div class="kpi-value">{{ formatNumber(totalReceivedLikes) }}</div>
        <div class="kpi-sub">按最新同步账号主页数据汇总</div>
      </article>
    </section>

    <!-- ==================== 主从分栏工作区 ==================== -->
    <div v-if="accounts.length > 0 || loading" class="workspace-grid" v-loading="loading && accounts.length === 0">
      <!-- 左栏：对标账号花名册 -->
      <aside class="roster-rail">
        <div class="rail-header">
          <div class="rail-title">
            <strong>账号池</strong>
            <span class="rail-count">{{ filteredAccounts.length }}</span>
          </div>
          <el-input
            v-model="accountSearch"
            placeholder="筛选账号..."
            :prefix-icon="Search"
            size="small"
            clearable
            class="rail-search"
          />
        </div>

        <div class="roster-list">
          <article
            v-for="acc in pagedAccounts"
            :key="acc.id"
            class="roster-card"
            :class="{ active: selectedAccount?.id === acc.id }"
            @click="selectAccount(acc)"
          >
            <div class="roster-top">
              <el-avatar :src="acc.avatar" :size="44" class="roster-avatar">
                {{ avatarText(acc) }}
              </el-avatar>
              <div class="roster-identity">
                <div class="roster-name-row">
                  <strong :title="acc.nickname">{{ acc.nickname || '未识别账号' }}</strong>
                  <span class="status-dot" :class="acc.status || 'pending'" :title="statusText(acc.status)" />
                </div>
                <div class="roster-sync-meta">
                  <span>{{ acc.last_sync_at ? `同步于 ${formatShortTime(acc.last_sync_at)}` : '尚未同步' }}</span>
                </div>
              </div>
            </div>

            <div class="roster-metrics">
              <div class="rm-item">
                <span>粉丝</span>
                <strong>{{ displayMetric(acc.followers_count) }}</strong>
              </div>
              <div class="rm-item">
                <span>获赞</span>
                <strong>{{ displayMetric(acc.received_likes_count) }}</strong>
              </div>
              <div class="rm-item">
                <span>已同步</span>
                <strong>{{ acc.synced_video_count || 0 }} 条</strong>
              </div>
            </div>

            <div v-if="acc.error_message" class="roster-error" :title="acc.error_message">
              {{ acc.error_message }}
            </div>

            <div class="roster-actions" @click.stop>
              <el-button
                size="small"
                text
                :loading="syncingId === acc.id"
                @click="syncAccount(acc)"
              >
                <el-icon><Refresh /></el-icon>
                <span>同步</span>
              </el-button>
              <el-button
                size="small"
                text
                @click="openDouyinPreview(acc.homepage_url)"
              >
                <el-icon><TopRight /></el-icon>
                <span>主页</span>
              </el-button>
              <el-button
                size="small"
                text
                type="danger"
                :loading="deletingId === acc.id"
                @click="deleteAccount(acc)"
              >
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </article>

          <el-empty
            v-if="!loading && filteredAccounts.length === 0"
            :image-size="64"
            description="无匹配账号"
          />
        </div>

        <div v-if="filteredAccounts.length > accountPageSize" class="rail-pagination">
          <el-pagination
            v-model:current-page="accountPage"
            :page-size="accountPageSize"
            :total="filteredAccounts.length"
            layout="prev, pager, next"
            size="small"
            background
          />
        </div>
      </aside>

      <!-- 右栏：选中账号的档案头 + 作品视觉墙 -->
      <main class="feed-stage">
        <template v-if="selectedAccount">
          <!-- 选中创作者横幅 -->
          <div class="creator-banner">
            <div class="creator-banner-left">
              <el-avatar :src="selectedAccount.avatar" :size="58" class="banner-avatar">
                {{ avatarText(selectedAccount) }}
              </el-avatar>
              <div class="banner-info">
                <div class="banner-name-row">
                  <h2>{{ selectedAccount.nickname || '未识别账号' }}</h2>
                  <span class="status-pill" :class="selectedAccount.status || 'pending'">
                    {{ statusText(selectedAccount.status) }}
                  </span>
                </div>
                <div class="banner-stats">
                  <span>粉丝 <strong>{{ displayMetric(selectedAccount.followers_count) }}</strong></span>
                  <span class="sep">·</span>
                  <span>获赞 <strong>{{ displayMetric(selectedAccount.received_likes_count) }}</strong></span>
                  <span class="sep">·</span>
                  <span>关注 <strong>{{ displayMetric(selectedAccount.following_count) }}</strong></span>
                  <span class="sep">·</span>
                  <span>平台作品 <strong>{{ displayMetric(selectedAccount.video_count) }}</strong></span>
                  <span class="sep">·</span>
                  <span>已入库 <strong>{{ videos.length }}</strong> 条</span>
                </div>
              </div>
            </div>

            <div class="creator-banner-actions">
              <el-button size="small" @click="openDouyinPreview(selectedAccount.homepage_url)">
                <el-icon><TopRight /></el-icon>
                <span>打开抖音主页</span>
              </el-button>
              <el-button
                size="small"
                type="primary"
                class="coral-btn"
                :loading="syncingId === selectedAccount.id"
                @click="syncAccount(selectedAccount)"
              >
                <el-icon><Refresh /></el-icon>
                <span>同步最新作品</span>
              </el-button>
            </div>
          </div>

          <!-- 作品筛选与视图工具栏 -->
          <div class="feed-toolbar">
            <div class="feed-toolbar-left">
              <el-input
                v-model="videoSearch"
                placeholder="搜索该账号作品标题或关键词..."
                :prefix-icon="Search"
                clearable
                style="width: 260px"
              />
              <el-select v-model="videoSortBy" style="width: 136px">
                <el-option label="点赞最高" value="likes" />
                <el-option label="最新同步" value="newest" />
                <el-option label="默认顺序" value="default" />
              </el-select>
              <span class="video-count-tip">共 {{ filteredVideos.length }} 条作品</span>
            </div>

            <div class="view-mode-switch">
              <button
                type="button"
                class="mode-btn"
                :class="{ active: videoViewMode === 'grid' }"
                @click="videoViewMode = 'grid'"
              >
                <el-icon><Grid /></el-icon>
                <span>封面墙</span>
              </button>
              <button
                type="button"
                class="mode-btn"
                :class="{ active: videoViewMode === 'list' }"
                @click="videoViewMode = 'list'"
              >
                <el-icon><List /></el-icon>
                <span>列表</span>
              </button>
            </div>
          </div>

          <!-- 作品内容区 -->
          <div v-loading="videosLoading" class="feed-body">
            <!-- 网格海报墙视图 -->
            <div v-if="videoViewMode === 'grid' && pagedVideos.length > 0" class="poster-grid">
              <article
                v-for="video in pagedVideos"
                :key="video.id"
                class="poster-card"
              >
                <div class="poster-media" @click="openVideoAnalysis(video)">
                  <el-image
                    v-if="video.cover_url"
                    :src="video.cover_url"
                    fit="cover"
                    lazy
                    class="poster-img"
                  >
                    <template #error>
                      <div class="poster-fallback">
                        <el-icon><VideoCamera /></el-icon>
                        <span>封面加载失败</span>
                      </div>
                    </template>
                  </el-image>
                  <div v-else class="poster-fallback">
                    <el-icon><VideoCamera /></el-icon>
                    <span>暂无封面</span>
                  </div>

                  <button
                    type="button"
                    class="poster-ext-btn"
                    title="在抖音打开原作品"
                    @click.stop="openDouyinPreview(video.video_url)"
                  >
                    <el-icon><TopRight /></el-icon>
                  </button>

                  <div class="poster-scrim">
                    <span class="like-badge">
                      ♥ {{ displayMetric(video.like_count) }}
                    </span>
                    <span class="hover-analyze-pill">点击拆解</span>
                  </div>
                </div>

                <div class="poster-body">
                  <h3 class="poster-title" :title="video.title">
                    {{ video.title || '无标题作品' }}
                  </h3>
                  <div class="poster-footer">
                    <span class="poster-date">{{ formatShortTime(video.created_at) }}</span>
                    <el-button
                      size="small"
                      type="primary"
                      plain
                      :loading="analyzingId === video.id"
                      @click="openVideoAnalysis(video)"
                    >
                      深度拆解
                    </el-button>
                  </div>
                </div>
              </article>
            </div>

            <!-- 紧凑列表视图 -->
            <el-table
              v-else-if="videoViewMode === 'list' && pagedVideos.length > 0"
              :data="pagedVideos"
              style="width: 100%"
              class="sunbird-table"
            >
              <el-table-column label="作品" min-width="320">
                <template #default="{ row }">
                  <div class="list-video-cell">
                    <el-image
                      v-if="row.cover_url"
                      :src="row.cover_url"
                      fit="cover"
                      class="list-thumb"
                    />
                    <div v-else class="list-thumb list-thumb-empty">
                      <el-icon><VideoCamera /></el-icon>
                    </div>
                    <div class="list-video-meta">
                      <span class="list-video-title" :title="row.title">{{ row.title || '无标题作品' }}</span>
                      <span class="list-video-sub">同步于 {{ formatShortTime(row.created_at) }}</span>
                    </div>
                  </div>
                </template>
              </el-table-column>

              <el-table-column label="点赞" width="120" align="right">
                <template #default="{ row }">
                  <strong class="list-like-num">{{ displayMetric(row.like_count) }}</strong>
                </template>
              </el-table-column>

              <el-table-column label="操作" width="190" align="right">
                <template #default="{ row }">
                  <el-button size="small" text @click="openDouyinPreview(row.video_url)">
                    原作品
                  </el-button>
                  <el-button
                    size="small"
                    type="primary"
                    plain
                    :loading="analyzingId === row.id"
                    @click="openVideoAnalysis(row)"
                  >
                    深度拆解
                  </el-button>
                </template>
              </el-table-column>
            </el-table>

            <div v-else-if="!videosLoading" class="feed-empty">
              <el-empty description="该账号暂无匹配的作品样本">
                <el-button
                  type="primary"
                  class="coral-btn"
                  :loading="syncingId === selectedAccount.id"
                  @click="syncAccount(selectedAccount)"
                >
                  立即同步作品
                </el-button>
              </el-empty>
            </div>

            <div v-if="filteredVideos.length > 0" class="feed-pagination">
              <el-pagination
                v-model:current-page="videoPage"
                v-model:page-size="videoPageSize"
                :page-sizes="[12, 24, 48]"
                :total="filteredVideos.length"
                layout="total, sizes, prev, pager, next, jumper"
                background
                @size-change="videoPage = 1"
              />
            </div>
          </div>
        </template>

        <div v-else class="feed-empty">
          <el-empty description="请从左侧选择一个对标账号查看作品" />
        </div>
      </main>
    </div>

    <!-- 无账号时的首次引导空态 -->
    <section v-else class="onboarding-empty">
      <el-empty description="还没有添加任何对标账号">
        <p class="empty-hint">
          在上方粘贴任意抖音创作者主页链接，或前往「抖音搜对标」按关键词批量发现头部账号
        </p>
        <el-button type="primary" class="coral-btn" @click="router.push('/benchmark-search')">
          去抖音搜对标
        </el-button>
      </el-empty>
    </section>

    <!-- ==================== 作品深度拆解抽屉 ==================== -->
    <el-drawer
      v-model="analysisDrawerVisible"
      title="作品爆款深度拆解"
      size="560px"
      class="analysis-drawer"
    >
      <div v-loading="analysisLoading" class="analysis-drawer-body">
        <template v-if="selectedVideo">
          <!-- 顶部作品摘要卡 -->
          <div class="drawer-video-hero">
            <el-image
              v-if="selectedVideo.cover_url"
              :src="selectedVideo.cover_url"
              fit="cover"
              class="drawer-cover"
            />
            <div class="drawer-video-meta">
              <div class="drawer-video-title">{{ selectedVideo.title || '暂无标题/文案' }}</div>
              <div class="drawer-video-pills">
                <span class="hero-like-pill">♥ {{ displayMetric(selectedVideo.like_count) }}</span>
                <span v-if="videoAnalysis" class="hero-engine-pill">
                  {{ analysisEngineLabel(videoAnalysis.analysis_type) }}
                </span>
              </div>
              <div class="drawer-hero-actions">
                <el-button size="small" @click="openDouyinPreview(selectedVideo.video_url)">
                  <el-icon><TopRight /></el-icon>
                  <span>打开原作品</span>
                </el-button>
                <el-button
                  size="small"
                  type="primary"
                  class="coral-btn"
                  :loading="analysisLoading"
                  @click="regenerateVideoAnalysis"
                >
                  <el-icon><Refresh /></el-icon>
                  <span>重新拆解</span>
                </el-button>
              </div>
            </div>
          </div>

          <template v-if="videoAnalysis">
            <!-- 开头钩子 / 核心观点 / 总结 -->
            <div class="insight-stack">
              <div class="insight-box hook-box">
                <span class="box-kicker">OPENING HOOK · 开头钩子</span>
                <p>{{ videoAnalysis.hook || '暂未识别到明确开头钩子' }}</p>
              </div>

              <div class="insight-box">
                <span class="box-kicker">CORE VIEWPOINT · 核心观点</span>
                <p>{{ videoAnalysis.core_viewpoint || '-' }}</p>
              </div>

              <div class="insight-box">
                <span class="box-kicker">SUMMARY · 内容总结</span>
                <p>{{ videoAnalysis.summary || '-' }}</p>
              </div>
            </div>

            <!-- 爆点标签 -->
            <section v-if="videoAnalysis.viral_points?.length" class="drawer-section">
              <h3>爆点要素</h3>
              <div class="viral-tags">
                <span v-for="item in videoAnalysis.viral_points" :key="item" class="viral-tag">
                  {{ item }}
                </span>
              </div>
            </section>

            <!-- 双列：人群痛点 + 可复刻点 -->
            <div class="dual-cards">
              <section class="mini-list-card">
                <h3>人群痛点</h3>
                <ul v-if="videoAnalysis.pain_points?.length">
                  <li v-for="item in videoAnalysis.pain_points" :key="item">{{ item }}</li>
                </ul>
                <span v-else class="empty-inline">暂无记录</span>
              </section>

              <section class="mini-list-card reusable">
                <h3>可复刻点</h3>
                <ul v-if="videoAnalysis.reusable_points?.length">
                  <li v-for="item in videoAnalysis.reusable_points" :key="item">{{ item }}</li>
                </ul>
                <span v-else class="empty-inline">暂无记录</span>
              </section>
            </div>

            <!-- 脚本复刻建议 -->
            <section v-if="videoAnalysis.script_suggestions?.length" class="drawer-section">
              <h3>脚本复刻建议</h3>
              <div class="script-steps">
                <div
                  v-for="(item, index) in videoAnalysis.script_suggestions"
                  :key="index"
                  class="script-step"
                >
                  <span class="step-badge">{{ String(index + 1).padStart(2, '0') }}</span>
                  <p>{{ item }}</p>
                </div>
              </div>
            </section>
          </template>

          <el-empty v-else-if="!analysisLoading" description="暂无拆解数据，点击上方「重新拆解」生成" />
        </template>
      </div>
    </el-drawer>

    <!-- ==================== AI 分析助手抽屉 ==================== -->
    <el-drawer v-model="piDrawerVisible" title="对标 AI 分析助手" size="540px" class="pi-drawer">
      <div class="pi-drawer-body">
        <div class="pi-config-card">
          <div>
            <strong>DeepSeek Harness · {{ selectedAccount?.nickname || '未选择对标账号' }}</strong>
            <p>使用 Harness 默认模型，结合该账号粉丝数和最近入库的最多 50 条作品标题、点赞数回答。</p>
          </div>
        </div>

        <div class="pi-presets">
          <span class="preset-label">快捷提问：</span>
          <button
            v-for="q in PI_QUICK_PROMPTS"
            :key="q"
            type="button"
            class="preset-chip"
            @click="piPrompt = q"
          >
            {{ q }}
          </button>
        </div>

        <el-input
          v-model="piPrompt"
          type="textarea"
          :rows="4"
          placeholder="输入你想追问的对标问题，例如：这个对标账号是靠内容爆了还是靠粉丝基数？"
        />

        <div class="pi-submit-row">
          <el-button type="primary" class="coral-btn" :loading="piRunning" @click="askHarness">
            <el-icon><MagicStick /></el-icon>
            <span>开始分析</span>
          </el-button>
        </div>

        <div v-if="piResult" class="pi-result-box">
          <div class="result-kicker">分析结论</div>
          <pre>{{ piResult }}</pre>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, onMounted, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import {
  Search,
  Refresh,
  Plus,
  Link,
  TopRight,
  Delete,
  VideoCamera,
  Grid,
  List,
  MagicStick
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { benchmarkApi } from '@/api/benchmark'
import { useDouyinPreview } from '@/composables/useDouyinPreview'

const { openDouyinPreview } = useDouyinPreview()
const router = useRouter()

const PI_QUICK_PROMPTS = [
  '这个对标账号是靠内容爆了，还是靠粉丝基数？',
  '提炼这个账号最近 10 条高赞作品的共同开头钩子',
  '对比这些对标样本，我下一条口播应该切什么差异化角度？'
]

const homepageUrl = ref('')
const loading = ref(false)
const adding = ref(false)
const syncingId = ref(null)
const deletingId = ref(null)
const accounts = ref([])
const accountSearch = ref('')
const accountPage = ref(1)
const accountPageSize = ref(8)

const selectedAccount = ref(null)
const videos = ref([])
const videosLoading = ref(false)
const videoSearch = ref('')
const videoSortBy = ref('likes')
const videoViewMode = ref('grid')
const videoPage = ref(1)
const videoPageSize = ref(12)

const analysisDrawerVisible = ref(false)
const analysisLoading = ref(false)
const analyzingId = ref(null)
const selectedVideo = ref(null)
const videoAnalysis = ref(null)

const piDrawerVisible = ref(false)
const piPrompt = ref('')
const piResult = ref('')
const piRunning = ref(false)

// 解析数字与中文“万/亿”计数
const parseMetric = (raw) => {
  if (raw === null || raw === undefined || raw === '') return 0
  if (typeof raw === 'number') return Number.isFinite(raw) ? raw : 0
  const text = String(raw).replace(/,/g, '').trim()
  const m = text.match(/([\d.]+)\s*(亿|万|w|W|k|K)?/)
  if (!m) return 0
  const base = parseFloat(m[1]) || 0
  const unit = m[2]
  if (unit === '亿') return Math.round(base * 1e8)
  if (unit === '万' || unit === 'w' || unit === 'W') return Math.round(base * 1e4)
  if (unit === 'k' || unit === 'K') return Math.round(base * 1e3)
  return Math.round(base)
}

const formatNumber = (n) => {
  const val = Number(n) || 0
  if (val >= 1e8) return `${(val / 1e8).toFixed(2)}亿`
  if (val >= 1e4) return `${(val / 1e4).toFixed(1)}万`
  return val.toLocaleString()
}

const displayMetric = (raw) => {
  if (raw === null || raw === undefined || raw === '') return '-'
  if (typeof raw === 'string' && /[万亿wWkK]/.test(raw)) return raw
  return formatNumber(parseMetric(raw))
}

const formatShortTime = (raw) => {
  if (!raw) return '-'
  return String(raw).replace('T', ' ').slice(0, 16)
}

const avatarText = (account) => (account?.nickname || '抖').slice(0, 1)

const statusText = (status) => {
  const map = { success: '已同步', failed: '同步异常', pending: '待同步' }
  return map[status] || status || '未知'
}

const analysisEngineLabel = (type) => {
  if (type === 'dsh') return 'DeepSeek Harness 深度拆解'
  if (type === 'codex_cli') return 'Codex CLI 深度拆解'
  if (type === 'metadata_fallback') return '规则兜底拆解'
  if (type === 'metadata') return '元数据拆解'
  return 'AI 拆解'
}

// KPI 聚合
const syncedAccountCount = computed(() => accounts.value.filter((a) => a.status === 'success').length)
const failedAccountCount = computed(() => accounts.value.filter((a) => a.status === 'failed').length)
const totalSyncedVideos = computed(() =>
  accounts.value.reduce((sum, a) => sum + (Number(a.synced_video_count) || 0), 0)
)
const totalFollowers = computed(() =>
  accounts.value.reduce((sum, a) => sum + parseMetric(a.followers_count), 0)
)
const totalReceivedLikes = computed(() =>
  accounts.value.reduce((sum, a) => sum + parseMetric(a.received_likes_count), 0)
)

const filteredAccounts = computed(() => {
  const q = accountSearch.value.trim().toLowerCase()
  if (!q) return accounts.value
  return accounts.value.filter((acc) =>
    (acc.nickname || '').toLowerCase().includes(q) ||
    (acc.homepage_url || '').toLowerCase().includes(q)
  )
})

const pagedAccounts = computed(() => {
  const start = (accountPage.value - 1) * accountPageSize.value
  return filteredAccounts.value.slice(start, start + accountPageSize.value)
})

const filteredVideos = computed(() => {
  let list = [...videos.value]
  const q = videoSearch.value.trim().toLowerCase()
  if (q) {
    list = list.filter((v) => (v.title || '').toLowerCase().includes(q))
  }
  if (videoSortBy.value === 'likes') {
    list.sort((a, b) => parseMetric(b.like_count) - parseMetric(a.like_count))
  } else if (videoSortBy.value === 'newest') {
    list.sort((a, b) => String(b.created_at || '').localeCompare(String(a.created_at || '')))
  }
  return list
})

const pagedVideos = computed(() => {
  const start = (videoPage.value - 1) * videoPageSize.value
  return filteredVideos.value.slice(start, start + videoPageSize.value)
})

watch(accountSearch, () => {
  accountPage.value = 1
})

watch(() => filteredAccounts.value.length, (total) => {
  const lastPage = Math.max(1, Math.ceil(total / accountPageSize.value))
  if (accountPage.value > lastPage) accountPage.value = lastPage
})

watch([videoSearch, videoSortBy], () => {
  videoPage.value = 1
})

watch(() => filteredVideos.value.length, (total) => {
  const lastPage = Math.max(1, Math.ceil(total / videoPageSize.value))
  if (videoPage.value > lastPage) videoPage.value = lastPage
})

const fetchVideosForAccount = async (account) => {
  if (!account) return
  videosLoading.value = true
  try {
    const response = await benchmarkApi.getDouyinVideos(account.id)
    videos.value = response.data || []
  } catch (error) {
    console.error('获取作品失败:', error)
    ElMessage.error('获取对标作品失败')
  } finally {
    videosLoading.value = false
  }
}

const selectAccount = async (account) => {
  if (selectedAccount.value?.id === account.id) return
  piResult.value = ''
  selectedAccount.value = account
  videoSearch.value = ''
  videoPage.value = 1
  await fetchVideosForAccount(account)
}

const fetchAccounts = async () => {
  loading.value = true
  try {
    const response = await benchmarkApi.getDouyinAccounts()
    accounts.value = response.data || []
    if (accounts.value.length === 0) {
      selectedAccount.value = null
      videos.value = []
      return
    }
    const stillExists = selectedAccount.value
      ? accounts.value.find((a) => a.id === selectedAccount.value.id)
      : null
    if (stillExists) {
      selectedAccount.value = stillExists
    } else {
      selectedAccount.value = accounts.value[0]
      await fetchVideosForAccount(selectedAccount.value)
    }
  } catch (error) {
    console.error('获取对标账号失败:', error)
    ElMessage.error('获取对标账号失败')
  } finally {
    loading.value = false
  }
}

const addAccount = async () => {
  if (!homepageUrl.value.trim()) {
    ElMessage.warning('请先粘贴抖音主页链接')
    return
  }
  adding.value = true
  try {
    await benchmarkApi.addDouyinAccount(homepageUrl.value.trim())
    ElMessage.success('对标账号已添加并同步')
    homepageUrl.value = ''
    await fetchAccounts()
  } catch (error) {
    console.error('添加对标账号失败:', error)
    ElMessage.error('添加对标账号失败')
  } finally {
    adding.value = false
  }
}

const syncAccount = async (account) => {
  syncingId.value = account.id
  try {
    const response = await benchmarkApi.syncDouyinAccount(account.id)
    const sync = response.data?.sync || {}
    ElMessage.success(`同步完成：新增 ${sync.inserted || 0} 条，更新 ${sync.updated || 0} 条`)
    await fetchAccounts()
    if (selectedAccount.value?.id === account.id) {
      await fetchVideosForAccount(account)
    }
  } catch (error) {
    console.error('同步失败:', error)
    ElMessage.error('同步失败')
    await fetchAccounts()
  } finally {
    syncingId.value = null
  }
}

const deleteAccount = async (account) => {
  try {
    await ElMessageBox.confirm(
      `确定删除「${account.nickname || '该对标账号'}」吗？同时会清空其 ${account.synced_video_count || 0} 条已同步作品及相关拆解记录。`,
      '删除对标账号',
      {
        confirmButtonText: '删除并清空作品',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
  } catch (action) {
    if (action === 'cancel' || action === 'close') return
    throw action
  }

  deletingId.value = account.id
  try {
    const response = await benchmarkApi.deleteDouyinAccount(account.id)
    const result = response.data || {}
    if (selectedAccount.value?.id === account.id) {
      selectedAccount.value = null
      videos.value = []
      selectedVideo.value = null
      videoAnalysis.value = null
      analysisDrawerVisible.value = false
    }
    await fetchAccounts()
    ElMessage.success(`已删除对标账号并清空 ${result.deleted_videos || 0} 条作品`)
  } catch (error) {
    console.error('删除对标失败:', error)
    ElMessage.error('删除对标失败')
  } finally {
    deletingId.value = null
  }
}

const openVideoAnalysis = async (video) => {
  selectedVideo.value = video
  videoAnalysis.value = null
  analysisDrawerVisible.value = true
  analysisLoading.value = true
  analyzingId.value = video.id
  try {
    const response = await benchmarkApi.createDouyinVideoAnalysis(video.id)
    videoAnalysis.value = response.data || null
  } catch (error) {
    console.error('作品拆解失败:', error)
    ElMessage.error('作品拆解失败')
  } finally {
    analysisLoading.value = false
    analyzingId.value = null
  }
}

const regenerateVideoAnalysis = async () => {
  if (!selectedVideo.value) return
  analysisLoading.value = true
  analyzingId.value = selectedVideo.value.id
  try {
    const response = await benchmarkApi.createDouyinVideoAnalysis(selectedVideo.value.id, true)
    videoAnalysis.value = response.data || null
    ElMessage.success('拆解已重新生成')
  } catch (error) {
    console.error('重新拆解失败:', error)
    ElMessage.error('重新拆解失败')
  } finally {
    analysisLoading.value = false
    analyzingId.value = null
  }
}

const askHarness = async () => {
  const accountId = selectedAccount.value?.id
  if (!accountId) return ElMessage.warning('请先选择对标账号')
  if (!piPrompt.value.trim()) return ElMessage.warning('请输入要分析的问题')
  piRunning.value = true
  piResult.value = ''
  try {
    const result = await benchmarkApi.askHarness({ accountId, question: piPrompt.value.trim() })
    if (selectedAccount.value?.id === accountId) piResult.value = result.data.answer
  } catch (error) {
    piResult.value = error.response?.data?.msg || '分析失败，请检查 DeepSeek Harness 默认模型后重试。'
  } finally {
    piRunning.value = false
  }
}

onMounted(fetchAccounts)
</script>

<style lang="scss" scoped>
.benchmark-page {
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

/* ==================== 顶部页头与快速添加 ==================== */
.bm-header-card {
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04);
  overflow: hidden;

  .header-top {
    display: flex;
    justify-content: space-between;
    align-items: flex-end;
    gap: 16px;
    flex-wrap: wrap;
    padding: 20px 24px 16px;
  }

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

    .bm-badge {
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

  .header-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-wrap: wrap;
  }

  .quick-add-bar {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px 24px;
    background: #f8fafc;
    border-top: 1px solid #eef2f7;

    .add-input-wrap {
      flex: 1;
      display: flex;
      align-items: center;
      gap: 8px;
      background: #ffffff;
      border: 1px solid #dbe4f0;
      border-radius: 10px;
      padding: 2px 10px;

      &:focus-within {
        border-color: #ff5a4f;
        box-shadow: 0 0 0 3px rgba(255, 90, 79, 0.1);
      }

      .add-icon {
        color: #94a3b8;
        font-size: 16px;
      }

      .add-input {
        flex: 1;

        :deep(.el-input__wrapper) {
          box-shadow: none !important;
          background: transparent;
          padding-left: 0;
        }
      }
    }

    .add-submit-btn {
      flex-shrink: 0;
      height: 38px;
      padding: 0 18px;
      border-radius: 10px;
    }
  }
}

/* ==================== KPI 条 ==================== */
.kpi-strip {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 14px;
}

.kpi-card {
  position: relative;
  padding: 16px 20px;
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  box-shadow: 0 4px 14px rgba(15, 23, 42, 0.03);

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

  .kpi-label {
    font-size: 12.5px;
    font-weight: 600;
    color: #64748b;
  }

  .kpi-value {
    margin-top: 8px;
    font-size: 26px;
    font-weight: 800;
    color: #0f172a;
    line-height: 1.15;
    font-variant-numeric: tabular-nums;
  }

  .kpi-sub {
    margin-top: 6px;
    font-size: 12px;
    color: #94a3b8;
  }
}

/* ==================== 主从分栏工作区 ==================== */
.workspace-grid {
  display: grid;
  grid-template-columns: 332px minmax(0, 1fr);
  gap: 18px;
  align-items: start;
}

.roster-rail {
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  padding: 14px;
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.03);
  position: sticky;
  top: 14px;

  .rail-header {
    display: flex;
    flex-direction: column;
    gap: 10px;
    margin-bottom: 12px;

    .rail-title {
      display: flex;
      align-items: center;
      gap: 8px;

      strong {
        font-size: 14.5px;
        color: #0f172a;
      }

      .rail-count {
        font-size: 11px;
        font-weight: 700;
        padding: 1px 7px;
        border-radius: 999px;
        background: #f1f5f9;
        color: #475569;
      }
    }
  }

  .roster-list {
    display: flex;
    flex-direction: column;
    gap: 10px;
    max-height: calc(100vh - 280px);
    overflow-y: auto;
    padding-right: 2px;
  }
}

.roster-card {
  padding: 13px;
  border-radius: 13px;
  border: 1.5px solid #eef2f7;
  background: #f8fafc;
  cursor: pointer;
  transition: all 0.16s ease;

  &:hover {
    border-color: #cbd5e1;
    background: #ffffff;
  }

  &.active {
    border-color: #ff5a4f;
    background: #ffffff;
    box-shadow: 0 6px 18px rgba(255, 90, 79, 0.11);

    .roster-avatar {
      box-shadow: 0 0 0 2.5px #ff5a4f;
    }
  }

  .roster-top {
    display: flex;
    align-items: center;
    gap: 11px;
  }

  .roster-avatar {
    flex-shrink: 0;
    background: #0f172a;
    color: #fff;
    font-weight: 700;
  }

  .roster-identity {
    flex: 1;
    min-width: 0;

    .roster-name-row {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 6px;

      strong {
        font-size: 14px;
        color: #0f172a;
        overflow: hidden;
        text-overflow: ellipsis;
        white-space: nowrap;
      }
    }

    .status-dot {
      width: 8px;
      height: 8px;
      border-radius: 50%;
      flex-shrink: 0;

      &.success { background: #10b981; }
      &.failed { background: #ef4444; }
      &.pending { background: #94a3b8; }
    }

    .roster-sync-meta {
      margin-top: 3px;
      font-size: 11.5px;
      color: #94a3b8;
    }
  }

  .roster-metrics {
    margin-top: 11px;
    padding: 8px 10px;
    border-radius: 9px;
    background: #ffffff;
    border: 1px solid #eef2f7;
    display: grid;
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 6px;

    .rm-item {
      display: flex;
      flex-direction: column;
      gap: 2px;

      span {
        font-size: 10.5px;
        color: #94a3b8;
      }

      strong {
        font-size: 12.5px;
        font-weight: 700;
        color: #1e293b;
        font-variant-numeric: tabular-nums;
      }
    }
  }

  .roster-error {
    margin-top: 8px;
    padding: 5px 8px;
    border-radius: 7px;
    background: #fef2f2;
    color: #dc2626;
    font-size: 11.5px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .roster-actions {
    margin-top: 8px;
    padding-top: 6px;
    border-top: 1px solid #f1f5f9;
    display: flex;
    align-items: center;
    justify-content: space-between;
  }
}

/* ==================== 右侧作品视觉墙 ==================== */
.feed-stage {
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.03);
  overflow: hidden;
}

.creator-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
  padding: 20px 22px;
  background: linear-gradient(135deg, #fbfcfe 0%, #f4f7fb 100%);
  border-bottom: 1px solid #eef2f7;

  .creator-banner-left {
    display: flex;
    align-items: center;
    gap: 14px;
    min-width: 0;
  }

  .banner-avatar {
    flex-shrink: 0;
    background: #0f172a;
    color: #fff;
    font-size: 20px;
    font-weight: 800;
    box-shadow: 0 4px 14px rgba(15, 23, 42, 0.14);
  }

  .banner-info {
    min-width: 0;

    .banner-name-row {
      display: flex;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;

      h2 {
        margin: 0;
        font-size: 18px;
        font-weight: 800;
        color: #0f172a;
      }
    }

    .status-pill {
      font-size: 11px;
      font-weight: 700;
      padding: 2px 9px;
      border-radius: 999px;

      &.success {
        background: rgba(16, 185, 129, 0.12);
        color: #059669;
      }

      &.failed {
        background: rgba(239, 68, 68, 0.12);
        color: #dc2626;
      }

      &.pending {
        background: #e2e8f0;
        color: #475569;
      }
    }

    .banner-stats {
      margin-top: 6px;
      display: flex;
      align-items: center;
      flex-wrap: wrap;
      gap: 7px;
      font-size: 12.5px;
      color: #64748b;

      strong {
        color: #0f172a;
        font-variant-numeric: tabular-nums;
      }

      .sep {
        color: #cbd5e1;
      }
    }
  }

  .creator-banner-actions {
    display: flex;
    align-items: center;
    gap: 8px;
  }
}

.feed-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  flex-wrap: wrap;
  padding: 14px 22px;
  border-bottom: 1px solid #f1f5f9;

  .feed-toolbar-left {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;
  }

  .video-count-tip {
    font-size: 12.5px;
    color: #64748b;
  }

  .view-mode-switch {
    display: inline-flex;
    gap: 4px;
    padding: 3px;
    background: #f1f5f9;
    border-radius: 9px;

    .mode-btn {
      display: inline-flex;
      align-items: center;
      gap: 5px;
      border: none;
      background: transparent;
      padding: 5px 10px;
      border-radius: 7px;
      font-size: 12px;
      font-weight: 600;
      color: #64748b;
      cursor: pointer;

      &.active {
        background: #ffffff;
        color: #0f172a;
        box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
      }
    }
  }
}

.feed-body {
  padding: 18px 22px 22px;
  min-height: 360px;
}

.poster-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 16px;
}

.poster-card {
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 14px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;

  &:hover {
    transform: translateY(-2px);
    border-color: #d2deee;
    box-shadow: 0 12px 26px rgba(15, 23, 42, 0.08);

    .poster-img :deep(img) {
      transform: scale(1.04);
    }

    .hover-analyze-pill {
      opacity: 1;
      transform: translateY(0);
    }
  }

  .poster-media {
    position: relative;
    aspect-ratio: 3 / 4;
    background: #0f172a;
    overflow: hidden;
    cursor: pointer;
  }

  .poster-img {
    width: 100%;
    height: 100%;

    :deep(img) {
      transition: transform 0.28s ease;
    }
  }

  .poster-fallback {
    width: 100%;
    height: 100%;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    gap: 6px;
    color: #64748b;
    font-size: 12px;

    .el-icon {
      font-size: 24px;
    }
  }

  .poster-ext-btn {
    position: absolute;
    top: 8px;
    right: 8px;
    width: 28px;
    height: 28px;
    border-radius: 8px;
    border: 1px solid rgba(255, 255, 255, 0.22);
    background: rgba(15, 23, 42, 0.62);
    backdrop-filter: blur(6px);
    color: #ffffff;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;

    &:hover {
      background: #ff5a4f;
      border-color: #ff5a4f;
    }
  }

  .poster-scrim {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    padding: 26px 10px 10px;
    background: linear-gradient(to top, rgba(6, 9, 17, 0.85), transparent);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;

    .like-badge {
      font-size: 12.5px;
      font-weight: 800;
      color: #ffffff;
      font-variant-numeric: tabular-nums;
      text-shadow: 0 1px 4px rgba(0, 0, 0, 0.5);
    }

    .hover-analyze-pill {
      font-size: 11px;
      font-weight: 700;
      padding: 3px 9px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.94);
      color: #0f172a;
      opacity: 0;
      transform: translateY(4px);
      transition: all 0.18s ease;
    }
  }

  .poster-body {
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 10px;
    flex: 1;
  }

  .poster-title {
    margin: 0;
    font-size: 13px;
    font-weight: 600;
    color: #0f172a;
    line-height: 1.45;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    min-height: 38px;
  }

  .poster-footer {
    margin-top: auto;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;

    .poster-date {
      font-size: 11px;
      color: #94a3b8;
      font-variant-numeric: tabular-nums;
    }
  }
}

/* 列表模式 */
.sunbird-table {
  :deep(th.el-table__cell) {
    background: #f8fafc;
    color: #475569;
    font-size: 12px;
    font-weight: 700;
  }
}

.list-video-cell {
  display: flex;
  align-items: center;
  gap: 12px;

  .list-thumb {
    width: 48px;
    height: 64px;
    border-radius: 7px;
    flex-shrink: 0;
    background: #0f172a;
  }

  .list-thumb-empty {
    display: flex;
    align-items: center;
    justify-content: center;
    color: #64748b;
  }

  .list-video-meta {
    display: flex;
    flex-direction: column;
    gap: 4px;
    min-width: 0;
  }

  .list-video-title {
    font-size: 13.5px;
    font-weight: 600;
    color: #0f172a;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .list-video-sub {
    font-size: 11.5px;
    color: #94a3b8;
  }
}

.list-like-num {
  font-size: 14px;
  font-weight: 800;
  color: #0f172a;
  font-variant-numeric: tabular-nums;
}

.feed-empty,
.onboarding-empty {
  padding: 46px 20px;
  background: #ffffff;
  border-radius: 16px;
}

.rail-pagination {
  margin-top: 12px;
  padding-top: 10px;
  border-top: 1px solid #f1f5f9;
  display: flex;
  justify-content: center;
}

.feed-pagination {
  margin-top: 20px;
  padding-top: 16px;
  border-top: 1px solid #f1f5f9;
  display: flex;
  justify-content: flex-end;
  flex-wrap: wrap;
}

.rail-pagination,
.feed-pagination {
  :deep(.el-pagination.is-background .el-pager li.is-active) {
    background-color: #ff5a4f;
  }
}

.onboarding-empty {
  border: 1px solid #e6ecf5;

  .empty-hint {
    margin: 0 0 14px;
    font-size: 13px;
    color: #64748b;
  }
}

/* ==================== 深度拆解抽屉 ==================== */
.analysis-drawer-body {
  display: flex;
  flex-direction: column;
  gap: 18px;
  min-height: 300px;
}

.drawer-video-hero {
  display: flex;
  gap: 14px;
  padding: 14px;
  border-radius: 14px;
  background: #f8fafc;
  border: 1px solid #e6ecf5;

  .drawer-cover {
    width: 86px;
    height: 114px;
    border-radius: 10px;
    flex-shrink: 0;
    background: #0f172a;
  }

  .drawer-video-meta {
    flex: 1;
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }

  .drawer-video-title {
    font-size: 14.5px;
    font-weight: 700;
    color: #0f172a;
    line-height: 1.45;
  }

  .drawer-video-pills {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;

    .hero-like-pill {
      font-size: 12px;
      font-weight: 700;
      padding: 2px 9px;
      border-radius: 999px;
      background: rgba(255, 90, 79, 0.1);
      color: #ff5a4f;
    }

    .hero-engine-pill {
      font-size: 11.5px;
      font-weight: 600;
      padding: 2px 9px;
      border-radius: 999px;
      background: #e2e8f0;
      color: #475569;
    }
  }

  .drawer-hero-actions {
    margin-top: auto;
    display: flex;
    gap: 8px;
  }
}

.insight-stack {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.insight-box {
  padding: 14px 16px;
  border-radius: 12px;
  background: #ffffff;
  border: 1px solid #e6ecf5;

  &.hook-box {
    border-left: 3.5px solid #ff5a4f;
    background: linear-gradient(90deg, rgba(255, 90, 79, 0.04), #ffffff 40%);
  }

  .box-kicker {
    display: block;
    font-size: 10.5px;
    font-weight: 800;
    letter-spacing: 0.06em;
    color: #94a3b8;
    margin-bottom: 5px;
  }

  p {
    margin: 0;
    font-size: 13.5px;
    line-height: 1.65;
    color: #1e293b;
  }
}

.drawer-section {
  h3 {
    margin: 0 0 10px;
    font-size: 14px;
    font-weight: 700;
    color: #0f172a;
  }
}

.viral-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;

  .viral-tag {
    padding: 4px 11px;
    border-radius: 999px;
    background: rgba(245, 158, 11, 0.12);
    color: #b45309;
    font-size: 12.5px;
    font-weight: 600;
  }
}

.dual-cards {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 12px;

  .mini-list-card {
    padding: 14px;
    border-radius: 12px;
    background: #f8fafc;
    border: 1px solid #eef2f7;

    &.reusable {
      background: rgba(16, 185, 129, 0.05);
      border-color: rgba(16, 185, 129, 0.18);
    }

    h3 {
      margin: 0 0 8px;
      font-size: 13px;
      font-weight: 700;
      color: #0f172a;
    }

    ul {
      margin: 0;
      padding-left: 16px;
      display: flex;
      flex-direction: column;
      gap: 6px;
      font-size: 12.5px;
      line-height: 1.55;
      color: #334155;
    }

    .empty-inline {
      font-size: 12px;
      color: #94a3b8;
    }
  }
}

.script-steps {
  display: flex;
  flex-direction: column;
  gap: 9px;

  .script-step {
    display: flex;
    align-items: flex-start;
    gap: 10px;
    padding: 11px 13px;
    border-radius: 11px;
    background: #f8fafc;
    border: 1px solid #eef2f7;

    .step-badge {
      padding: 2px 7px;
      border-radius: 6px;
      background: #ff5a4f;
      color: #ffffff;
      font-size: 11px;
      font-weight: 800;
      flex-shrink: 0;
    }

    p {
      margin: 0;
      font-size: 13px;
      line-height: 1.6;
      color: #1e293b;
    }
  }
}

/* ==================== AI 助手抽屉 ==================== */
.pi-drawer-body {
  display: flex;
  flex-direction: column;
  gap: 14px;

  .pi-config-card {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    padding: 14px 16px;
    border-radius: 12px;
    background: #f8fafc;
    border: 1px solid #e6ecf5;

    strong {
      font-size: 13.5px;
      color: #0f172a;
    }

    p {
      margin: 4px 0 0;
      font-size: 12px;
      color: #64748b;
    }
  }

  .pi-presets {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 7px;

    .preset-label {
      font-size: 12px;
      color: #64748b;
    }

    .preset-chip {
      border: 1px solid #e2e8f0;
      background: #ffffff;
      color: #334155;
      font-size: 12px;
      padding: 4px 10px;
      border-radius: 999px;
      cursor: pointer;

      &:hover {
        border-color: #ff5a4f;
        color: #ff5a4f;
      }
    }
  }

  .pi-submit-row {
    display: flex;
    justify-content: flex-end;
  }

  .pi-result-box {
    padding: 14px 16px;
    border-radius: 12px;
    background: #f8fafc;
    border: 1px solid #e6ecf5;

    .result-kicker {
      font-size: 12px;
      font-weight: 700;
      color: #0f172a;
      margin-bottom: 8px;
    }

    pre {
      margin: 0;
      white-space: pre-wrap;
      word-break: break-word;
      font-family: inherit;
      font-size: 13px;
      line-height: 1.7;
      color: #334155;
    }
  }
}

@media (max-width: 1080px) {
  .kpi-strip {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }

  .workspace-grid {
    grid-template-columns: 1fr;
  }

  .roster-rail {
    position: static;
  }
}
</style>
