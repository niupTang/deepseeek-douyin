<template>
  <div class="dashboard-page">
    <header class="dashboard-hero">
      <div>
        <div class="eyebrow">SUNBIRD OS · CONTENT INTELLIGENCE</div>
        <h1>增长总览</h1>
        <p v-if="hasData">本地记录 · 自有作品和雷达作品各最多统计 500 条</p>
      </div>
      <el-button :loading="loading" @click="fetchDashboardData">刷新数据</el-button>
    </header>
    <el-alert v-if="failed" type="warning" :closable="false" title="部分数据读取失败，请刷新重试。未读取的指标显示为 —。" />
    <el-empty v-if="!hasData && !loading && !failed" description="暂无增长数据">
      <p>先在「作品复盘」导入作品，或在「对标」添加账号。</p>
    </el-empty>
    <template v-if="hasData && !loading">
    <section class="stat-grid" aria-label="核心指标">
      <article v-for="card in statCards" :key="card.label" class="stat-card" :class="`tone-${card.tone}`">
        <div class="stat-icon"><el-icon><component :is="card.icon" /></el-icon></div>
        <div class="stat-copy"><strong>{{ card.value }}</strong><span>{{ card.unit }}</span><p>{{ card.label }}</p></div>

      </article>
    </section>

    <article v-if="daily.length" class="panel trend-panel">
      <div class="panel-head">
        <h2>自有作品每日发布量</h2>
        <div class="segmented">
          <button v-for="period in [7, 30, 90]" :key="period" :class="{ active: period === days }" @click="days = period">{{ period }}天</button>
        </div>
      </div>
      <div class="trend-chart daily-counts">
        <div v-for="day in daily" :key="day.date" :title="`${day.date}：${day.count} 条`" :style="{height: `${day.count / peak * 100}%`}"></div>
      </div>
      <div class="daily-range"><span>{{ daily[0].date }}</span><span>单日最高 {{ peak }} 条</span><span>{{ daily.at(-1).date }}</span></div>
    </article>

    <section class="bottom-grid">
      <article v-if="videos" class="panel list-panel"><div class="panel-head"><h2><span class="heading-mark flame">♦</span>雷达作品点赞 TOP 5</h2><button class="link-button" @click="navigateTo('/idea-radar')">查看更多 <el-icon><ArrowRight /></el-icon></button></div><ol v-if="viralItems.length" class="viral-list"><li v-for="(item, index) in viralItems" :key="`${item.title}-${index}`"><span class="rank" :class="`rank-${index + 1}`">{{ index + 1 }}</span><div class="thumb" :class="`thumb-${index + 1}`" :style="item.coverUrl ? { backgroundImage: `url(${item.coverUrl})`, backgroundSize: 'cover', backgroundPosition: 'center' } : undefined"></div><div class="viral-copy"><strong>{{ item.title }}</strong><small>▷ {{ item.views }}　♡ {{ item.likes }}　▢ {{ item.comments }}</small></div><time>{{ item.date }}</time></li></ol><el-empty v-else class="panel-empty" description="暂无雷达作品" :image-size="54" /></article>
      <article v-if="accounts" class="panel list-panel"><div class="panel-head"><h2><span class="heading-mark blue-mark">●</span>对标账号获赞</h2><button class="link-button" @click="navigateTo('/benchmark-management')">查看更多 <el-icon><ArrowRight /></el-icon></button></div><ol v-if="accountItems.length" class="account-list"><li v-for="(item, index) in accountItems" :key="item.name"><span class="rank" :class="`rank-${index + 1}`">{{ index + 1 }}</span><div class="avatar" :class="`avatar-${index + 1}`">{{ item.name.slice(0, 1) }}</div><div class="account-copy"><strong>{{ item.name }}</strong><div class="bar"><i :style="{ width: item.width, background: item.color }"></i></div></div><b>{{ item.value }}</b></li></ol><el-empty v-else class="panel-empty" description="暂无对标账号数据" :image-size="54" /></article>
      <article v-if="works" class="panel calendar-panel"><div class="panel-head"><h2><span class="heading-mark purple-mark">▣</span>内容发布日历</h2></div><div class="month"><strong>{{ calendarTitle }}</strong></div><div class="week"><span v-for="day in weekDays" :key="day">{{ day }}</span></div><div class="calendar-grid"><span v-for="day in calendarDays" :key="day.key" :class="day.class">{{ day.label }}</span></div><div class="calendar-legend"><span><i class="green-dot"></i>已发布</span></div></article>
    </section>
    </template>
  </div>
</template>

<script setup>
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { Aim, ArrowRight, DataAnalysis, DocumentChecked, TrendCharts } from '@element-plus/icons-vue'
import { benchmarkApi } from '@/api/benchmark'
import { ownContentApi } from '@/api/ownContent'

const router = useRouter()
const loading = ref(true)
const works = ref(null)
const accounts = ref(null)
const videos = ref(null)
const failed = computed(() => !loading.value && (!works.value || !accounts.value || !videos.value))
const hasData = computed(() => Boolean(works.value?.length || accounts.value?.length || videos.value?.length))
const likes = video => parseMetric(video.like_score ?? video.like_count)
const statCards = computed(() => [
  { label: '自有作品', value: works.value?.length ?? '—', unit: '条', tone: 'coral', icon: DocumentChecked },
  { label: '雷达作品', value: videos.value?.length ?? '—', unit: '条', tone: 'blue', icon: DataAnalysis },
  { label: '对标账号', value: accounts.value?.length ?? '—', unit: '个', tone: 'green', icon: Aim },
  { label: '雷达万赞作品', value: videos.value?.filter(video => likes(video) >= 10000).length ?? '—', unit: '条', tone: 'purple', icon: TrendCharts }
])
const viralItems = ref([])
const accountItems = ref([])
const publishedDays = ref(new Set())
const days = ref(30)
const dates = computed(() => (works.value || []).filter(work => work.published_at)
  .map(work => new Date(work.published_at)).filter(date => Number.isFinite(date.getTime())).sort((a, b) => b - a))
const dateKey = date => [date.getFullYear(), date.getMonth() + 1, date.getDate()].map(n => String(n).padStart(2, '0')).join('-')
const daily = computed(() => {
  const latest = dates.value[0]
  if (!latest) return []
  const counts = new Map()
  for (const date of dates.value) {
    const key = dateKey(date)
    counts.set(key, (counts.get(key) || 0) + 1)
  }
  return Array.from({ length: days.value }, (_, index) => {
    const date = dateKey(new Date(latest.getFullYear(), latest.getMonth(), latest.getDate() - days.value + 1 + index))
    return { date, count: counts.get(date) || 0 }
  })
})
const peak = computed(() => Math.max(0, ...daily.value.map(day => day.count)))
const calendarYear = ref(new Date().getFullYear())
const calendarMonth = ref(new Date().getMonth() + 1)
const weekDays = ['一', '二', '三', '四', '五', '六', '日']
const calendarTitle = computed(() => `${calendarYear.value}年 ${calendarMonth.value}月`)
const calendarDays = computed(() => { const days = []; const first = new Date(calendarYear.value, calendarMonth.value - 1, 1); const offset = (first.getDay() + 6) % 7; const previousMonthDays = new Date(calendarYear.value, calendarMonth.value - 1, 0).getDate(); const daysInMonth = new Date(calendarYear.value, calendarMonth.value, 0).getDate(); for (let i = offset - 1; i >= 0; i -= 1) days.push({ key: `prev-${i}`, label: previousMonthDays - i, class: 'muted' }); for (let i = 1; i <= daysInMonth; i += 1) days.push({ key: i, label: i, class: publishedDays.value.has(i) ? 'has-event' : '' }); let next = 1; while (days.length < 35) days.push({ key: `next-${next}`, label: next++, class: 'muted' }); return days })
const navigateTo = (path) => router.push(path)
const parseMetric = (value) => { if (typeof value === 'number') return value; const text = String(value || '').trim().toLowerCase(); const number = Number(text.replace(/[^0-9.]/g, '')); if (!Number.isFinite(number)) return 0; if (text.includes('亿')) return number * 100000000; if (text.includes('万') || text.includes('w')) return number * 10000; if (text.includes('千') || text.includes('k')) return number * 1000; return number }
const formatMetric = (value) => { if (value === null || value === undefined || value === '') return '—'; const number = parseMetric(value); if (number >= 10000) return `${(number / 10000).toFixed(1)}w`; return number.toLocaleString() }
const formatDate = (value) => { if (!value) return '—'; const date = new Date(value); return Number.isNaN(date.getTime()) ? '--' : `${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}` }
const records = result => result.status === 'fulfilled' && Array.isArray(result.value?.data) ? result.value.data : null
let requestId = 0
const fetchDashboardData = async () => {
  const id = ++requestId
  loading.value = true
  const [worksResult, accountsResult, videosResult] = await Promise.allSettled([ownContentApi.getAllDouyinWorks(500), benchmarkApi.getDouyinAccounts(), benchmarkApi.getIdeaRadarVideos(500)])
  if (id !== requestId) return
  works.value = records(worksResult)
  accounts.value = records(accountsResult)
  videos.value = records(videosResult)
  viralItems.value = (videos.value || []).slice().sort((a, b) => likes(b) - likes(a)).slice(0, 5).map((video) => ({ title: video.title || '未命名作品', views: formatMetric(video.play_count ?? video.view_count), likes: formatMetric(video.like_score ?? video.like_count), comments: formatMetric(video.comment_count), date: formatDate(video.published_at), coverUrl: video.cover_url || '' }))
  const rankedAccounts = (accounts.value || []).map((account) => ({ ...account, score: parseMetric(account.received_likes_count ?? account.likes_count) })).sort((a, b) => b.score - a.score).slice(0, 4); const maxAccountScore = rankedAccounts[0]?.score || 1
  accountItems.value = rankedAccounts.map((account, index) => ({ name: account.nickname || account.name || `账号 ${index + 1}`, value: formatMetric(account.received_likes_count ?? account.likes_count), width: `${Math.max(0, Math.round((account.score / maxAccountScore) * 100))}%`, color: ['#ff8f87', '#55a9ed', '#3cc59b', '#8c6df2'][index] }))
  const datedWorks = dates.value
  const latest = datedWorks[0] || new Date(); calendarYear.value = latest.getFullYear(); calendarMonth.value = latest.getMonth() + 1; publishedDays.value = new Set(datedWorks.filter((date) => date.getFullYear() === calendarYear.value && date.getMonth() + 1 === calendarMonth.value).map((date) => date.getDate()))
  loading.value = false
}
onMounted(() => {
  window.addEventListener('sunbird:sync-data', fetchDashboardData)
  fetchDashboardData()
})
onUnmounted(() => {
  requestId++
  window.removeEventListener('sunbird:sync-data', fetchDashboardData)
})
</script>

<style lang="scss">
 .dashboard-page .daily-counts { display:flex; align-items:flex-end; gap:2px; height:150px; margin:20px 0 8px; padding:0; border-bottom:1px solid #ddd; }
.daily-counts > div { flex:1; background:#fa796c; border-radius:3px 3px 0 0; }
.daily-range { display:flex; justify-content:space-between; font-size:12px; color:#667085; }
.dashboard-page { max-width: 1320px; margin: 0 auto; color: #17223a; }.dashboard-hero { display:flex; align-items:flex-end; justify-content:space-between; min-height:112px; padding:4px 0 28px; }.eyebrow { color:#95a2b7; font-size:11px; font-weight:700; letter-spacing:.14em; }.dashboard-hero h1 { margin:6px 0 2px; font-size:38px; line-height:1.1; letter-spacing:-.04em; }.dashboard-hero p { color:#6f7d94; font-size:15px; }.date-range { display:flex; align-items:center; gap:10px; padding:11px 15px; border:1px solid #dce6f2; border-radius:10px; background:#fff; color:#40516d; box-shadow:0 5px 15px #436b9c12; font-size:13px; }.date-range span { color:#9aa8ba; }.stat-grid { display:grid; grid-template-columns:repeat(4,1fr); gap:16px; }.stat-card { position:relative; min-height:128px; overflow:hidden; padding:18px; border:1px solid #e0e8f2; border-radius:15px; background:#fff; box-shadow:0 8px 22px #436b9c0d; }.stat-icon { width:40px; height:40px; display:grid; place-items:center; border-radius:12px; font-size:21px; }.stat-copy { position:absolute; top:20px; left:68px; }.stat-copy strong { font-size:27px; letter-spacing:-.04em; }.stat-copy > span { margin-left:5px; color:#65738b; font-size:13px; }.stat-copy p { margin-top:3px; color:#61718b; font-size:14px; }.stat-change { position:absolute; top:25px; right:17px; font-size:13px; font-weight:700; }.sparkline { position:absolute; right:14px; bottom:8px; width:45%; height:46px; opacity:.95; }.tone-coral { color:#ff5f52; }.tone-coral .stat-icon { background:#ffebe9; }.tone-blue { color:#398fee; }.tone-blue .stat-icon { background:#e6f2ff; }.tone-green { color:#13b889; }.tone-green .stat-icon { background:#e2f8f1; }.tone-purple { color:#7857ed; }.tone-purple .stat-icon { background:#eeeaff; }.stat-copy, .stat-copy strong, .stat-copy p { color:#17223a; }.tone-coral .stat-change { color:#ff5f52; }.tone-blue .stat-change { color:#398fee; }.tone-green .stat-change { color:#13b889; }.tone-purple .stat-change { color:#7857ed; }.main-grid { display:grid; grid-template-columns:minmax(0,2.1fr) minmax(320px,1fr); gap:16px; margin-top:18px; }.bottom-grid { display:grid; grid-template-columns:1.1fr 1.05fr .95fr; gap:16px; margin-top:18px; padding-bottom:16px; }.panel { border:1px solid #e0e8f2; border-radius:15px; background:#fff; box-shadow:0 8px 22px #436b9c0b; }.trend-panel, .distribution-panel, .list-panel, .calendar-panel { padding:20px; }.trend-panel, .distribution-panel { min-height:286px; }.panel-head { display:flex; align-items:center; justify-content:space-between; gap:10px; }.panel-head h2 { display:flex; align-items:center; gap:10px; font-size:19px; letter-spacing:-.02em; }.heading-mark { width:5px; height:21px; border-radius:5px; display:inline-block; }.heading-mark.coral { background:#ff5d4f; }.heading-mark.flame { width:auto; color:#ff624f; font-size:19px; }.heading-mark.blue-mark { width:auto; color:#388fe9; font-size:17px; }.heading-mark.purple-mark { width:auto; color:#7257e8; font-size:18px; }.legend { display:flex; align-items:center; gap:15px; color:#8492a7; font-size:12px; }.legend span { display:flex; align-items:center; gap:5px; }.dot { width:8px; height:8px; border-radius:50%; }.dot.coral { background:#ff6557; }.dot.blue { background:#3d96ee; }.dot.green { background:#1db98a; }.segmented { display:flex; padding:3px; border-radius:8px; background:#f2f5f9; }.segmented button { padding:4px 8px; border-radius:6px; color:#8190a6; font-size:12px; }.segmented button.active { background:#fff; color:#2d3e59; box-shadow:0 2px 5px #375b8b17; }.trend-chart { position:relative; margin:22px 0 0 27px; }.trend-chart svg { width:100%; height:188px; overflow:visible; }.grid-lines path { stroke:#e6edf5; stroke-width:1; stroke-dasharray:3 4; }.line { fill:none; stroke-width:2.5; stroke-linecap:round; stroke-linejoin:round; }.coral-line { stroke:#fb5b4d; }.blue-line { stroke:#3d94eb; }.green-line { stroke:#19b789; }.coral-area { fill:#ff725c; opacity:.08; }.point { stroke:#fff; stroke-width:2; }.coral-point { fill:#fb5b4d; }.blue-point { fill:#3d94eb; }.green-point { fill:#19b789; }.y-labels { position:absolute; top:-8px; left:-27px; bottom:1px; display:flex; flex-direction:column; justify-content:space-between; color:#8d9bb0; font-size:11px; }.x-labels { display:flex; justify-content:space-between; color:#8d9bb0; font-size:11px; }.distribution-panel .more-icon { color:#93a0b1; }.distribution-body { display:flex; align-items:center; gap:24px; margin-top:28px; }.donut { width:155px; height:155px; flex:0 0 auto; display:grid; place-items:center; border-radius:50%; background:conic-gradient(#3f94ed 0 33.6%,#5bb0f2 33.6% 54.8%,#3bc59b 54.8% 70.7%,#ffb940 70.7% 84.9%,#8b6bf4 84.9% 93.7%,#b9cde8 93.7%); }.donut::after { content:""; position:absolute; width:103px; height:103px; border-radius:50%; background:#fff; }.donut > div { position:relative; z-index:1; display:grid; place-items:center; }.donut strong { font-size:23px; }.donut span { color:#7f8da2; font-size:11px; }.distribution-body ul { display:grid; gap:10px; width:100%; }.distribution-body li { display:grid; grid-template-columns:10px 1fr auto auto; align-items:center; gap:7px; color:#65738b; font-size:12px; }.distribution-body li i { width:9px; height:9px; border-radius:50%; }.distribution-body li b { color:#33445f; }.distribution-body li em { width:40px; color:#91a0b4; font-style:normal; text-align:right; }.bottom-grid .panel { min-height:290px; }.link-button { display:flex; align-items:center; gap:4px; color:#718097; font-size:12px; }.viral-list,.account-list { display:grid; gap:10px; margin-top:18px; }.viral-list li,.account-list li { display:flex; align-items:center; gap:8px; min-width:0; }.rank { width:24px; height:24px; flex:0 0 auto; display:grid; place-items:center; border-radius:8px; background:#edf2f8; color:#58708e; font-size:12px; font-weight:700; }.rank-1 { background:#fff0d5; color:#df9c24; }.rank-2 { background:#e6f1fb; color:#6094c5; }.rank-3 { background:#ffead6; color:#d88635; }.thumb,.avatar { width:42px; height:42px; flex:0 0 auto; border-radius:8px; }.thumb { background:linear-gradient(145deg,#253e58,#a8bcc7); }.thumb-2 { background:linear-gradient(145deg,#161d27,#5b6e7f); }.thumb-3 { background:linear-gradient(145deg,#59626d,#d9dde0); }.thumb-4 { background:linear-gradient(145deg,#253447,#be9a77); }.thumb-5 { background:linear-gradient(145deg,#7f9bad,#d5a477); }.viral-copy,.account-copy { min-width:0; flex:1; }.viral-copy strong,.account-copy strong { display:block; overflow:hidden; color:#30415d; font-size:13px; font-weight:600; text-overflow:ellipsis; white-space:nowrap; }.viral-copy small { display:block; margin-top:3px; color:#91a0b4; font-size:11px; }.viral-list time { color:#8190a6; font-size:11px; }.avatar { display:grid; place-items:center; border-radius:9px; background:#e7eef8; color:#314c71; font-weight:700; }.avatar-2 { background:#f2e8df; }.avatar-3 { background:#fff0dc; }.avatar-4 { background:#edf0f4; }.account-copy { display:grid; gap:7px; }.account-list li > b { width:47px; color:#4a5b75; font-size:12px; text-align:right; }.bar { height:8px; overflow:hidden; border-radius:6px; background:#edf1f6; }.bar i { display:block; height:100%; border-radius:inherit; }.month { display:flex; justify-content:center; align-items:center; gap:18px; margin:16px 0 12px; color:#31415d; }.month .el-icon { color:#a3afc1; }.week,.calendar-grid { display:grid; grid-template-columns:repeat(7,1fr); gap:5px; text-align:center; }.week { margin-bottom:6px; color:#9aa7b9; font-size:11px; }.calendar-grid span { height:27px; display:grid; place-items:center; border:1px solid #edf1f6; border-radius:7px; color:#5d6f8b; font-size:11px; }.calendar-grid .muted { border-color:transparent; color:#c4cedb; background:#f7f9fb; }.calendar-grid .has-event::after { content:""; width:4px; height:4px; margin-top:-5px; border-radius:50%; background:#24bd8b; }.calendar-grid .today { background:#ff6858; color:#fff; border-color:#ff6858; box-shadow:0 4px 9px #ff68584d; }.calendar-legend { display:flex; justify-content:space-between; margin-top:16px; color:#8795a9; font-size:10px; }.calendar-legend span { display:flex; align-items:center; gap:4px; }.calendar-legend i { width:8px; height:8px; display:inline-block; border-radius:50%; }.green-dot { background:#24bd8b; }.blue-dot { background:#47a0ec; }.pink-dot { background:#ed6c9c; }
@media (max-width:1100px) { .bottom-grid { grid-template-columns:1fr 1fr; }.calendar-panel { grid-column:span 2; }.main-grid { grid-template-columns:1fr; } } @media (max-width:720px) { .dashboard-hero { display:block; }.date-range { margin-top:16px; }.stat-grid { grid-template-columns:1fr 1fr; }.legend { flex-wrap:wrap; }.bottom-grid { grid-template-columns:1fr; }.calendar-panel { grid-column:auto; }.distribution-body { gap:12px; }.donut { width:125px; height:125px; }.donut::after { width:83px; height:83px; } } @media (max-width:480px) { .stat-grid { grid-template-columns:1fr; }.panel-head { align-items:flex-start; }.legend { gap:8px; }.segmented { order:2; }.trend-panel,.distribution-panel,.list-panel,.calendar-panel { padding:15px; } }
</style>
