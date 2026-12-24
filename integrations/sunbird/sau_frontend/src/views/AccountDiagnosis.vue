<template>
  <div class="account-diagnosis-page">
    <!-- 顶部标题栏 -->
    <header class="page-header">
      <div class="header-copy">
        <span class="eyebrow">Account Diagnosis</span>
        <h1>账号流量诊断</h1>
        <p>基于后端确定性指标事实卡，诊断自有号「为什么播放低」与对标号「真爆款还是粉丝基数」。</p>
      </div>
      <div class="header-actions">
        <el-button class="bind-trigger" @click="bindDrawerOpen = true">
          <span>自有账号绑定</span>
          <span v-if="unboundOwnCount > 0" class="dot-badge">{{ unboundOwnCount }}</span>
        </el-button>
        <el-button :icon="Refresh" :loading="loading" @click="loadAll">刷新</el-button>
      </div>
    </header>

    <!-- 紧凑发起诊断控制条 -->
    <section class="command-bar card">
      <div class="mode-switch" role="tablist" aria-label="诊断模式">
        <button
          type="button"
          class="mode-pill"
          :class="{ active: activeTab === 'own' }"
          @click="activeTab = 'own'"
        >
          自有账号诊断
        </button>
        <button
          type="button"
          class="mode-pill"
          :class="{ active: activeTab === 'benchmark' }"
          @click="activeTab = 'benchmark'"
        >
          对标账号诊断
        </button>
      </div>

      <div class="command-picker">
        <template v-if="activeTab === 'own'">
          <el-select
            v-model="selectedOwnId"
            filterable
            placeholder="选择账号管理里的抖音账号"
            class="account-select"
          >
            <el-option
              v-for="a in douyinAccounts"
              :key="a.id"
              :label="`${a.userName} · 粉丝 ${formatNum(a.follower_count)}`"
              :value="a.id"
            />
          </el-select>
          <el-button
            type="primary"
            class="diagnose-cta"
            :loading="diagnosing"
            :disabled="!selectedOwnId"
            @click="runDiagnosis('own', selectedOwnId)"
          >
            开始诊断
          </el-button>
        </template>

        <template v-else>
          <el-select
            v-model="selectedBenchmarkId"
            filterable
            placeholder="选择已同步的对标账号"
            class="account-select"
          >
            <el-option
              v-for="a in benchmarkAccounts"
              :key="a.id"
              :label="`${a.nickname || a.homepage_url} · 粉丝 ${formatNum(a.followers_count)}`"
              :value="a.id"
            />
          </el-select>
          <el-button
            type="primary"
            class="diagnose-cta"
            :loading="diagnosing"
            :disabled="!selectedBenchmarkId"
            @click="runDiagnosis('benchmark', selectedBenchmarkId)"
          >
            开始诊断
          </el-button>
        </template>
      </div>

      <div v-if="activeTab === 'own' && !douyinAccounts.length" class="inline-hint">
        还没有可诊断的抖音账号，请先在「账号管理」扫码登录抖音账号。
      </div>
      <div v-else-if="activeTab === 'benchmark' && !benchmarkAccounts.length" class="inline-hint">
        还没有对标账号，请先在「对标」同步对标账号作品。
      </div>
    </section>

    <!-- 主从两栏工作区：左历史记录，右诊断报告 -->
    <div class="workspace-grid">
      <!-- 左侧历史报告栏 -->
      <aside class="history-rail card" aria-label="历史诊断报告">
        <div class="rail-head">
          <h2>历史报告 <span>{{ filteredReports.length }}</span></h2>
          <div class="rail-filters">
            <button
              v-for="f in historyFilters"
              :key="f.value"
              type="button"
              class="filter-chip"
              :class="{ active: historyFilter === f.value }"
              @click="historyFilter = f.value"
            >
              {{ f.label }}
            </button>
          </div>
        </div>

        <div v-if="!filteredReports.length" class="rail-empty">
          <p>暂无诊断记录</p>
          <span>在上方选好账号后点击「开始诊断」</span>
        </div>

        <div v-else class="history-list">
          <button
            v-for="row in filteredReports"
            :key="row.id"
            type="button"
            class="history-item"
            :class="{ active: selectedReportId === row.id }"
            @click="selectReport(row)"
          >
            <div class="history-top">
              <span class="type-tag" :data-type="row.target_type">
                {{ row.target_type === 'own' ? '自有' : '对标' }}
              </span>
              <strong class="history-name">{{ resolveTargetName(row) }}</strong>
              <span class="status-dot" :data-status="row.status" :title="statusLabel(row.status)" />
            </div>
            <p class="history-summary">{{ reportSummary(row) }}</p>
            <div class="history-meta">
              <span>{{ formatTime(row.created_at) }}</span>
              <span>{{ statusLabel(row.status) }}</span>
            </div>
          </button>
        </div>
      </aside>

      <!-- 右侧报告主画布 -->
      <main class="report-canvas card">
        <!-- 诊断进行中 -->
        <div v-if="diagnosing" class="progress-stage">
          <div class="progress-badge">诊断进行中</div>
          <h3>{{ progressMessage || '正在分析账号数据…' }}</h3>
          <el-progress
            :percentage="progress"
            :stroke-width="10"
            color="#ff5a4f"
            class="progress-bar"
          />
          <div class="stage-steps">
            <span :class="{ done: progress >= 30 }">1. 汇总账号数据</span>
            <span :class="{ done: progress >= 60 }">2. 计算确定性指标</span>
            <span :class="{ done: progress >= 90 }">3. 生成结构化诊断</span>
          </div>
        </div>

        <!-- 选中的报告失败 -->
        <div v-else-if="activeRecord && activeRecord.status === 'failed'" class="failed-stage">
          <el-tag type="danger" effect="light">诊断失败</el-tag>
          <h3>{{ resolveTargetName(activeRecord) }}</h3>
          <p class="failed-reason">{{ activeRecord.error_message || '未知错误，请检查数据或模型配置后重试。' }}</p>
          <el-button
            type="primary"
            class="diagnose-cta"
            @click="runDiagnosis(activeRecord.target_type, activeRecord.target_id)"
          >
            重新诊断
          </el-button>
        </div>

        <!-- 选中的报告成功 -->
        <template v-else-if="activeRecord && activeRecord.report">
          <div class="canvas-head">
            <div class="canvas-title-group">
              <div class="canvas-badges">
                <span class="type-tag" :data-type="activeRecord.target_type">
                  {{ activeRecord.target_type === 'own' ? '自有账号诊断' : '对标账号诊断' }}
                </span>
                <span class="canvas-time">{{ formatTime(activeRecord.created_at) }}</span>
              </div>
              <h2>{{ resolveTargetName(activeRecord) }}</h2>
            </div>
            <div class="canvas-actions">
              <el-button size="small" :icon="CopyDocument" @click="copyActiveReport">复制报告</el-button>
              <el-button
                size="small"
                type="primary"
                plain
                :loading="diagnosing"
                @click="runDiagnosis(activeRecord.target_type, activeRecord.target_id)"
              >
                重新诊断
              </el-button>
            </div>
          </div>

          <ReportCard :report="activeRecord.report" :facts="activeRecord.facts" />
        </template>

        <!-- 空态 -->
        <div v-else class="empty-canvas">
          <div class="empty-icon">↗</div>
          <h3>开始一次账号流量诊断</h3>
          <p>在顶部选择自有账号或对标账号，系统会先计算确定性指标事实卡，再生成可执行的流量诊断报告。</p>
        </div>
      </main>
    </div>

    <!-- 次要配置：自有账号绑定抽屉（不占首屏） -->
    <el-drawer
      v-model="bindDrawerOpen"
      title="自有作品账号绑定"
      size="520px"
    >
      <p class="drawer-desc">
        把「作品复盘」导入的自有账号数据关联到「账号管理」里的抖音账号，自有账号诊断才能同时读取作品指标与粉丝基数。
      </p>
      <div v-if="!ownAccounts.length" class="rail-empty">
        <p>还没有自有账号数据</p>
        <span>请先在「作品复盘」同步或导入创作者后台数据</span>
      </div>
      <div v-else class="bind-list">
        <div v-for="row in ownAccounts" :key="row.id" class="bind-row">
          <div class="bind-info">
            <strong>{{ row.name }}</strong>
            <el-tag size="small" :type="row.user_info_id ? 'success' : 'warning'" effect="light">
              {{ row.user_info_id ? '已绑定' : '未绑定' }}
            </el-tag>
          </div>
          <div class="bind-controls">
            <el-select v-model="row._bindTarget" filterable placeholder="选择账号管理里的抖音账号" style="flex: 1">
              <el-option
                v-for="a in douyinAccounts"
                :key="a.id"
                :label="`${a.userName}（粉丝 ${formatNum(a.follower_count)}）`"
                :value="a.id"
              />
            </el-select>
            <el-button
              type="primary"
              :loading="bindingId === row.id"
              :disabled="!row._bindTarget"
              @click="bindAccount(row)"
            >
              保存绑定
            </el-button>
          </div>
        </div>
      </div>
    </el-drawer>
  </div>
</template>

<script setup>
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { CopyDocument, Refresh } from '@element-plus/icons-vue'
import { accountDiagnosisApi } from '@/api/accountDiagnosis'
import { benchmarkApi } from '@/api/benchmark'
import ReportCard from '@/components/DiagnosisReportCard.vue'

const activeTab = ref('own')
const historyFilter = ref('all')
const bindDrawerOpen = ref(false)
const loading = ref(false)
const diagnosing = ref(false)
const bindingId = ref('')

const douyinAccounts = ref([])
const ownAccounts = ref([])
const benchmarkAccounts = ref([])
const selectedOwnId = ref('')
const selectedBenchmarkId = ref('')

const reports = ref([])
const selectedReportId = ref(null)
const activeRecord = ref(null)
const progress = ref(0)
const progressMessage = ref('')
let pollTimer = null

const historyFilters = [
  { label: '全部', value: 'all' },
  { label: '自有', value: 'own' },
  { label: '对标', value: 'benchmark' }
]

const unboundOwnCount = computed(() => ownAccounts.value.filter((a) => !a.user_info_id).length)

const filteredReports = computed(() => {
  if (historyFilter.value === 'all') return reports.value
  return reports.value.filter((r) => r.target_type === historyFilter.value)
})

const formatNum = (v) => {
  const n = Number(v || 0)
  if (n >= 10000) return `${(n / 10000).toFixed(1)}万`
  return n.toLocaleString()
}

const formatTime = (v) => {
  if (!v) return ''
  return String(v).replace('T', ' ').slice(0, 16)
}

const statusLabel = (s) => ({
  success: '已完成',
  running: '诊断中',
  pending: '排队中',
  failed: '失败'
}[s] || s || '')

const resolveTargetName = (row) => {
  if (!row) return ''
  const factsAcc = row.facts?.account
  if (factsAcc?.userName) return factsAcc.userName
  if (factsAcc?.nickname) return factsAcc.nickname
  if (row.target_type === 'own') {
    const found = douyinAccounts.value.find((a) => Number(a.id) === Number(row.target_id))
    if (found?.userName) return found.userName
    return `自有账号 #${row.target_id}`
  }
  const found = benchmarkAccounts.value.find((a) => Number(a.id) === Number(row.target_id))
  if (found?.nickname) return found.nickname
  return `对标账号 #${row.target_id}`
}

const reportSummary = (row) => {
  if (row.status === 'failed') return row.error_message || '诊断失败'
  if (row.status === 'running' || row.status === 'pending') return row.progress_message || '正在生成报告…'
  const r = row.report || {}
  return r.summary || r.viral_conclusion || r.traffic_conclusion || '暂无摘要'
}

const selectReport = (row) => {
  selectedReportId.value = row.id
  activeRecord.value = row
}

const loadReports = async (autoSelectFirst = false) => {
  const res = await accountDiagnosisApi.listReports()
  reports.value = res.data || []
  if (selectedReportId.value) {
    const updated = reports.value.find((r) => r.id === selectedReportId.value)
    if (updated) activeRecord.value = updated
  }
  if (autoSelectFirst && !activeRecord.value && reports.value.length) {
    const preferred = reports.value.find((r) => r.status === 'success') || reports.value[0]
    selectReport(preferred)
  }
}

const loadAll = async () => {
  loading.value = true
  try {
    const [accs, owns, benchs] = await Promise.all([
      accountDiagnosisApi.listAccounts(),
      accountDiagnosisApi.listOwnAccounts(),
      benchmarkApi.getDouyinAccounts()
    ])
    douyinAccounts.value = accs.data || []
    ownAccounts.value = (owns.data || []).map((a) => ({ ...a, _bindTarget: a.user_info_id || '' }))
    benchmarkAccounts.value = benchs.data || []
    if (!selectedOwnId.value && douyinAccounts.value.length) selectedOwnId.value = douyinAccounts.value[0].id
    if (!selectedBenchmarkId.value && benchmarkAccounts.value.length) selectedBenchmarkId.value = benchmarkAccounts.value[0].id
    await loadReports(true)
  } finally {
    loading.value = false
  }
}

const clearPoll = () => {
  if (pollTimer) {
    clearInterval(pollTimer)
    pollTimer = null
  }
}

const pollReport = (reportId) => new Promise((resolve, reject) => {
  const tick = async () => {
    try {
      const res = await accountDiagnosisApi.getReport(reportId)
      const row = res.data || {}
      if (row.progress_percent != null) progress.value = row.progress_percent
      if (row.progress_message) progressMessage.value = row.progress_message
      if (row.status === 'success') {
        progress.value = 100
        progressMessage.value = '诊断完成'
        selectedReportId.value = row.id
        activeRecord.value = row
        resolve(row)
      } else if (row.status === 'failed') {
        selectedReportId.value = row.id
        activeRecord.value = row
        reject(new Error(row.error_message || '诊断失败'))
      }
    } catch (e) {
      reject(e)
    }
  }
  tick()
  pollTimer = setInterval(tick, 1500)
})

const runDiagnosis = async (targetType, targetId) => {
  diagnosing.value = true
  progress.value = 10
  progressMessage.value = '正在创建诊断任务…'
  clearPoll()
  try {
    const res = await accountDiagnosisApi.diagnose(targetType, targetId)
    const reportId = res.data?.reportId
    if (!reportId) throw new Error('诊断任务创建失败')
    await pollReport(reportId)
    ElMessage.success('诊断完成')
    await loadReports(false)
  } catch (error) {
    progress.value = 0
    ElMessage.error(error?.message || '诊断失败')
    await loadReports(false)
  } finally {
    clearPoll()
    diagnosing.value = false
  }
}

const bindAccount = async (row) => {
  if (!row._bindTarget) return ElMessage.warning('请先选择要绑定的账号')
  bindingId.value = row.id
  try {
    await accountDiagnosisApi.bindOwnAccount(row.id, row._bindTarget)
    row.user_info_id = row._bindTarget
    ElMessage.success(`已把「${row.name}」绑定到账号管理`)
  } catch (error) {
    ElMessage.error(error?.message || '绑定失败')
  } finally {
    bindingId.value = ''
  }
}

const copyActiveReport = async () => {
  const r = activeRecord.value?.report
  if (!r) return
  const lines = [
    `# 账号流量诊断 · ${resolveTargetName(activeRecord.value)}`,
    r.viral_conclusion || r.traffic_conclusion ? `\n**核心结论**：${r.viral_conclusion || r.traffic_conclusion}` : '',
    r.summary ? `\n${r.summary}` : '',
    r.key_metrics?.length ? `\n## 关键指标\n${r.key_metrics.map((m) => `- ${m}`).join('\n')}` : '',
    r.improvement_actions?.length ? `\n## 改进建议\n${r.improvement_actions.map((a, i) => `${i + 1}. ${a}`).join('\n')}` : '',
    r.takeaways?.length ? `\n## 可借鉴点\n${r.takeaways.map((t) => `- ${t}`).join('\n')}` : '',
    r.confidence ? `\n置信度：${r.confidence}` : ''
  ].filter(Boolean).join('\n')
  try {
    await navigator.clipboard.writeText(lines)
    ElMessage.success('诊断报告已复制')
  } catch {
    ElMessage.error('复制失败')
  }
}

onMounted(loadAll)
onBeforeUnmount(clearPoll)
</script>

<style lang="scss" scoped>
.account-diagnosis-page {
  max-width: 1360px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  gap: 16px;
  color: #171a21;
}

.card {
  background: rgba(255, 255, 255, 0.92);
  border: 1px solid #e6ecf5;
  border-radius: 14px;
  box-shadow: 0 2px 12px rgba(15, 23, 42, 0.03);
}

.page-header {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  gap: 20px;
  flex-wrap: wrap;

  .eyebrow {
    display: inline-block;
    color: #ff5a4f;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    margin-bottom: 4px;
  }

  h1 {
    margin: 0;
    font-size: 26px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: #14171f;
  }

  p {
    margin: 4px 0 0;
    color: #6b7280;
    font-size: 13px;
  }
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

.bind-trigger {
  position: relative;
}

.dot-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  margin-left: 6px;
  border-radius: 999px;
  background: #f59e0b;
  color: #fff;
  font-size: 11px;
  font-weight: 600;
}

/* 顶部发起诊断控制条 */
.command-bar {
  padding: 14px 18px;
  display: flex;
  align-items: center;
  gap: 16px;
  flex-wrap: wrap;
}

.mode-switch {
  display: inline-flex;
  padding: 3px;
  border-radius: 10px;
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  flex-shrink: 0;
}

.mode-pill {
  border: 0;
  background: transparent;
  padding: 7px 14px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 500;
  color: #64748b;
  cursor: pointer;
  transition: all 0.16s ease;

  &.active {
    background: #fff;
    color: #14171f;
    font-weight: 600;
    box-shadow: 0 1px 4px rgba(15, 23, 42, 0.08);
  }
}

.command-picker {
  display: flex;
  align-items: center;
  gap: 10px;
  flex: 1;
  min-width: 280px;
}

.account-select {
  flex: 1;
  max-width: 460px;
}

.diagnose-cta {
  background: linear-gradient(100deg, #ff6557, #ff4f4f);
  border-color: transparent;
  font-weight: 600;
  padding: 0 20px;

  &:hover,
  &:focus {
    background: linear-gradient(100deg, #ff5445, #e63e3e);
    border-color: transparent;
  }
}

.inline-hint {
  width: 100%;
  font-size: 12px;
  color: #b45309;
  background: #fffbeb;
  border: 1px solid #fde68a;
  border-radius: 8px;
  padding: 8px 12px;
}

/* 主从两栏工作区 */
.workspace-grid {
  display: grid;
  grid-template-columns: 320px minmax(0, 1fr);
  gap: 16px;
  align-items: start;
}

.history-rail {
  padding: 16px;
  position: sticky;
  top: 16px;
  max-height: calc(100vh - 150px);
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.rail-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;

  h2 {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    display: flex;
    align-items: center;
    gap: 6px;

    span {
      font-size: 12px;
      color: #64748b;
      background: #f1f5f9;
      padding: 1px 7px;
      border-radius: 999px;
      font-weight: 500;
    }
  }
}

.rail-filters {
  display: flex;
  gap: 4px;
}

.filter-chip {
  border: 0;
  background: transparent;
  color: #64748b;
  font-size: 12px;
  padding: 4px 8px;
  border-radius: 6px;
  cursor: pointer;

  &.active {
    background: #fff1f0;
    color: #e53e3e;
    font-weight: 600;
  }
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  overflow-y: auto;
  padding-right: 2px;
}

.history-item {
  width: 100%;
  text-align: left;
  border: 1px solid #edf2f7;
  background: #fbfcfe;
  border-radius: 10px;
  padding: 11px 12px;
  cursor: pointer;
  transition: all 0.15s ease;
  display: flex;
  flex-direction: column;
  gap: 6px;

  &:hover {
    border-color: #d5dfec;
    background: #fff;
  }

  &.active {
    border-color: #ff7b6f;
    background: #fff8f7;
    box-shadow: inset 3px 0 0 #ff5a4f;
  }
}

.history-top {
  display: flex;
  align-items: center;
  gap: 7px;
}

.history-name {
  flex: 1;
  min-width: 0;
  font-size: 13px;
  font-weight: 600;
  color: #171a21;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.type-tag {
  font-size: 11px;
  font-weight: 600;
  padding: 2px 7px;
  border-radius: 6px;
  flex-shrink: 0;

  &[data-type='own'] {
    background: #eff6ff;
    color: #2563eb;
  }

  &[data-type='benchmark'] {
    background: #fff1f0;
    color: #e53e3e;
  }
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  flex-shrink: 0;
  background: #94a3b8;

  &[data-status='success'] { background: #10b981; }
  &[data-status='failed'] { background: #ef4444; }
  &[data-status='running'], &[data-status='pending'] { background: #f59e0b; }
}

.history-summary {
  margin: 0;
  font-size: 12px;
  line-height: 1.5;
  color: #4b5563;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.history-meta {
  display: flex;
  justify-content: space-between;
  font-size: 11px;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
}

.rail-empty {
  padding: 36px 12px;
  text-align: center;
  color: #64748b;

  p {
    margin: 0 0 4px;
    font-size: 13px;
    font-weight: 500;
  }

  span {
    font-size: 12px;
    color: #94a3b8;
  }
}

/* 右侧报告画布 */
.report-canvas {
  padding: 22px 24px;
  min-height: 540px;
}

.canvas-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding-bottom: 16px;
  margin-bottom: 18px;
  border-bottom: 1px solid #edf2f7;
  flex-wrap: wrap;

  h2 {
    margin: 6px 0 0;
    font-size: 20px;
    font-weight: 700;
    color: #14171f;
  }
}

.canvas-badges {
  display: flex;
  align-items: center;
  gap: 10px;
}

.canvas-time {
  font-size: 12px;
  color: #94a3b8;
  font-variant-numeric: tabular-nums;
}

.canvas-actions {
  display: flex;
  gap: 8px;
}

.progress-stage,
.failed-stage,
.empty-canvas {
  padding: 72px 24px;
  text-align: center;
  max-width: 480px;
  margin: 0 auto;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 12px;

  h3 {
    margin: 0;
    font-size: 18px;
    color: #14171f;
  }

  p {
    margin: 0;
    font-size: 13px;
    line-height: 1.65;
    color: #64748b;
  }
}

.progress-badge {
  font-size: 12px;
  font-weight: 600;
  color: #e53e3e;
  background: #fff1f0;
  padding: 4px 12px;
  border-radius: 999px;
}

.progress-bar {
  width: 100%;
  margin-top: 6px;
}

.stage-steps {
  display: flex;
  gap: 16px;
  font-size: 12px;
  color: #94a3b8;
  margin-top: 4px;
  flex-wrap: wrap;
  justify-content: center;

  span.done {
    color: #10b981;
    font-weight: 600;
  }
}

.empty-icon {
  width: 48px;
  height: 48px;
  border-radius: 14px;
  display: grid;
  place-items: center;
  background: linear-gradient(145deg, #fff1f0, #ffe4e0);
  color: #ff5a4f;
  font-size: 22px;
  font-weight: 700;
}

.failed-reason {
  color: #b91c1c !important;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 8px;
  padding: 10px 14px;
  width: 100%;
}

/* 抽屉内账号绑定 */
.drawer-desc {
  margin: 0 0 16px;
  font-size: 13px;
  line-height: 1.6;
  color: #64748b;
}

.bind-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.bind-row {
  padding: 14px;
  border: 1px solid #e6ecf5;
  border-radius: 10px;
  background: #fbfcfe;
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.bind-info {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;

  strong {
    font-size: 14px;
    color: #171a21;
  }
}

.bind-controls {
  display: flex;
  gap: 8px;
  align-items: center;
}

@media (max-width: 1024px) {
  .workspace-grid {
    grid-template-columns: 1fr;
  }

  .history-rail {
    position: static;
    max-height: 300px;
  }
}
</style>
