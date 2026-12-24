<template>
  <div class="publish-center">
    <!-- ==================== 顶部页头与多任务队列栏 ==================== -->
    <header class="studio-header-card">
      <div class="header-top">
        <div class="header-copy">
          <div class="title-row">
            <h1>发布中心</h1>
            <span class="studio-badge">多平台分发</span>
          </div>
          <p class="subtitle">
            多任务并行编排、实时手机端效果预览与定时分发，支持直接承接口播成片与素材库视频
          </p>
        </div>

        <div class="header-actions">
          <el-button @click="addTab">
            <el-icon><Plus /></el-icon>
            <span>新建发布任务</span>
          </el-button>
          <el-button
            type="primary"
            class="coral-btn"
            :loading="batchPublishing"
            @click="batchPublish"
          >
            <el-icon><Promotion /></el-icon>
            <span>{{ tabs.length > 1 ? `批量发布全部 (${tabs.length})` : '发布当前任务' }}</span>
          </el-button>
        </div>
      </div>

      <!-- 任务切换条 -->
      <div class="task-strip">
        <div class="task-tabs">
          <div
            v-for="tab in tabs"
            :key="tab.name"
            class="task-tab"
            :class="{ active: activeTab === tab.name }"
            @click="activeTab = tab.name"
          >
            <span class="readiness-dot" :class="{ ready: isTabReady(tab) }" />
            <span class="task-platform-mini">{{ platformMap[tab.selectedPlatform] || '平台' }}</span>
            <span class="task-label">{{ tab.label }}</span>
            <span v-if="tab.fileList.length > 0" class="task-file-badge">{{ tab.fileList.length }}</span>
            <button
              v-if="tabs.length > 1"
              type="button"
              class="task-close-btn"
              title="关闭任务"
              @click.stop="removeTab(tab.name)"
            >
              <el-icon><Close /></el-icon>
            </button>
          </div>
        </div>
      </div>
    </header>

    <!-- ==================== 主体两栏工作区 ==================== -->
    <div
      v-for="tab in tabs"
      :key="tab.name"
      v-show="activeTab === tab.name"
      class="composer-workspace"
    >
      <!-- 左栏：编排表单卡片 -->
      <div class="composer-main">
        <!-- 发布状态提示条 -->
        <el-alert
          v-if="tab.publishStatus"
          :title="tab.publishStatus.message"
          :type="tab.publishStatus.type"
          show-icon
          closable
          class="status-banner"
          @close="tab.publishStatus = null"
        />

        <!-- Step 01: 平台与账号 -->
        <section class="composer-card">
          <div class="card-head">
            <div class="card-head-left">
              <span class="step-num">01</span>
              <div>
                <h2>发布平台与目标账号</h2>
                <p>先确定分发平台，再勾选该平台下已绑定的发布账号</p>
              </div>
            </div>
            <el-button size="small" text :loading="accountsLoading" @click="refreshAccounts">
              <el-icon><Refresh /></el-icon>
              <span>刷新账号</span>
            </el-button>
          </div>

          <!-- 平台卡片矩阵 -->
          <div class="platform-grid">
            <button
              v-for="platform in platforms"
              :key="platform.key"
              type="button"
              class="platform-card"
              :class="{ active: tab.selectedPlatform === platform.key }"
              @click="selectPlatform(tab, platform.key)"
            >
              <span class="platform-monogram" :style="{ background: platform.bg, color: platform.color }">
                {{ platform.short }}
              </span>
              <div class="platform-meta">
                <strong>{{ platform.name }}</strong>
                <span>{{ getPlatformAccounts(platform.key).length }} 个账号</span>
              </div>
              <el-icon v-if="tab.selectedPlatform === platform.key" class="platform-check"><Check /></el-icon>
            </button>
          </div>

          <!-- 内联账号选择区 -->
          <div class="inline-accounts-block">
            <div class="sub-label-row">
              <span class="sub-label">
                {{ platformMap[tab.selectedPlatform] }} 可用账号
                <small>（已选 {{ tab.selectedAccounts.length }} 个）</small>
              </span>
              <el-button
                v-if="getPlatformAccounts(tab.selectedPlatform).length > 1"
                size="small"
                link
                @click="toggleSelectAllAccounts(tab)"
              >
                {{ isAllPlatformAccountsSelected(tab) ? '取消全选' : '全选当前平台' }}
              </el-button>
            </div>

            <div v-if="getPlatformAccounts(tab.selectedPlatform).length > 0" class="account-chip-grid">
              <button
                v-for="acc in getPlatformAccounts(tab.selectedPlatform)"
                :key="acc.id"
                type="button"
                class="account-chip"
                :class="{ selected: tab.selectedAccounts.includes(acc.id) }"
                @click="toggleAccount(tab, acc.id)"
              >
                <span class="acc-avatar">{{ (acc.name || '号').slice(0, 1) }}</span>
                <div class="acc-info">
                  <span class="acc-name">{{ acc.name }}</span>
                  <span class="acc-status" :class="{ ok: acc.status === '正常' }">{{ acc.status }}</span>
                </div>
                <el-icon v-if="tab.selectedAccounts.includes(acc.id)" class="acc-check"><Check /></el-icon>
              </button>
            </div>

            <div v-else class="account-empty-hint">
              <span>当前平台暂无已登录账号</span>
              <el-button size="small" type="primary" link @click="$router.push('/account-management')">
                前往账号管理添加 →
              </el-button>
            </div>
          </div>
        </section>

        <!-- Step 02: 视频成片 -->
        <section class="composer-card">
          <div class="card-head">
            <div class="card-head-left">
              <span class="step-num">02</span>
              <div>
                <h2>视频成片</h2>
                <p>直接拖拽本地视频上传，或从「素材资产」中快速导入</p>
              </div>
            </div>
            <el-button size="small" @click="openMaterialLibrary(tab)">
              <el-icon><Folder /></el-icon>
              <span>从素材库选择</span>
            </el-button>
          </div>

          <!-- 内联拖拽上传区 -->
          <el-upload
            class="inline-video-dropzone"
            drag
            :auto-upload="true"
            :show-file-list="false"
            :action="`${apiBaseUrl}/upload`"
            :on-success="(response, file) => handleUploadSuccess(response, file, tab)"
            :on-error="handleUploadError"
            multiple
            accept="video/*"
            :headers="authHeaders"
          >
            <div class="dropzone-inner">
              <div class="dropzone-icon">
                <el-icon><Upload /></el-icon>
              </div>
              <div class="dropzone-copy">
                <strong>将视频拖到此处，或 <em>点击选择本地文件</em></strong>
                <span>支持 MP4 / MOV / AVI，可批量添加多个成片</span>
              </div>
            </div>
          </el-upload>

          <!-- 已选视频文件列表 -->
          <div v-if="tab.fileList.length > 0" class="attached-files">
            <div v-for="(file, index) in tab.fileList" :key="`${file.path}-${index}`" class="attached-file-row">
              <div class="file-icon-box">
                <el-icon><VideoCamera /></el-icon>
              </div>
              <div class="file-meta">
                <a :href="file.url" target="_blank" class="file-name-link" :title="file.name">
                  {{ file.name }}
                </a>
                <span class="file-sub">
                  {{ formatSize(file.size) }}
                  <template v-if="index === 0"> · 预览主视频</template>
                </span>
              </div>
              <el-button size="small" type="danger" plain circle @click="removeFile(tab, index)">
                <el-icon><Delete /></el-icon>
              </el-button>
            </div>
          </div>
        </section>

        <!-- Step 03: 标题与话题 -->
        <section class="composer-card">
          <div class="card-head">
            <div class="card-head-left">
              <span class="step-num">03</span>
              <div>
                <h2>作品标题与话题标签</h2>
                <p>精准表达核心观点，搭配 3–5 个垂直话题提升自然推荐匹配</p>
              </div>
            </div>
          </div>

          <div class="field-block">
            <label class="field-label">作品标题</label>
            <el-input
              v-model="tab.title"
              type="textarea"
              :rows="3"
              placeholder="输入吸引停留的作品标题与核心判断..."
              maxlength="100"
              show-word-limit
              resize="none"
            />
          </div>

          <div class="field-block">
            <label class="field-label">
              话题标签
              <small>（按回车快速添加，无需输入 # 号）</small>
            </label>

            <div class="topic-input-bar">
              <el-input
                v-model="tab.topicDraft"
                placeholder="输入自定义话题，如：AI提效、口播干货"
                clearable
                @keyup.enter="addInlineTopic(tab)"
              >
                <template #prepend>#</template>
              </el-input>
              <el-button @click="addInlineTopic(tab)">添加话题</el-button>
            </div>

            <!-- 已选话题 -->
            <div v-if="tab.selectedTopics.length > 0" class="selected-topic-pills">
              <span v-for="(topic, index) in tab.selectedTopics" :key="topic" class="selected-topic-pill">
                #{{ topic }}
                <button type="button" @click="removeTopic(tab, index)">
                  <el-icon><Close /></el-icon>
                </button>
              </span>
            </div>

            <!-- 常用推荐话题 -->
            <div class="quick-topics">
              <span class="quick-label">快速选择：</span>
              <button
                v-for="topic in recommendedTopics"
                :key="topic"
                type="button"
                class="quick-topic-chip"
                :class="{ active: tab.selectedTopics.includes(topic) }"
                @click="toggleTopicOnTab(tab, topic)"
              >
                #{{ topic }}
              </button>
            </div>
          </div>
        </section>

        <!-- Step 04: 发布时间策略 -->
        <section class="composer-card">
          <div class="card-head">
            <div class="card-head-left">
              <span class="step-num">04</span>
              <div>
                <h2>发布时间策略</h2>
                <p>选择立即发布，或按每日固定时间点自动排期分发</p>
              </div>
            </div>

            <div class="mode-toggle">
              <button
                type="button"
                class="mode-btn"
                :class="{ active: !tab.scheduleEnabled }"
                @click="tab.scheduleEnabled = false"
              >
                立即发布
              </button>
              <button
                type="button"
                class="mode-btn"
                :class="{ active: tab.scheduleEnabled }"
                @click="tab.scheduleEnabled = true"
              >
                定时队列
              </button>
            </div>
          </div>

          <div v-if="tab.scheduleEnabled" class="schedule-panel">
            <div class="schedule-row-2">
              <div class="schedule-field">
                <span class="schedule-label">每天发布条数</span>
                <el-select v-model="tab.videosPerDay" style="width: 100%">
                  <el-option v-for="num in 20" :key="num" :label="`每天 ${num} 条`" :value="num" />
                </el-select>
              </div>
              <div class="schedule-field">
                <span class="schedule-label">开始排期日期</span>
                <el-select v-model="tab.startDays" style="width: 100%">
                  <el-option label="明天开始" :value="0" />
                  <el-option label="后天开始" :value="1" />
                </el-select>
              </div>
            </div>

            <div class="schedule-field">
              <span class="schedule-label">每日发布时间点</span>
              <div class="time-slots">
                <div v-for="(time, idx) in tab.dailyTimes" :key="idx" class="time-slot-item">
                  <el-time-select
                    v-model="tab.dailyTimes[idx]"
                    start="00:00"
                    step="00:30"
                    end="23:30"
                    placeholder="选择时间"
                    style="width: 120px"
                  />
                  <button
                    v-if="tab.dailyTimes.length > 1"
                    type="button"
                    class="slot-remove-btn"
                    title="移除时间点"
                    @click="tab.dailyTimes.splice(idx, 1)"
                  >
                    <el-icon><Close /></el-icon>
                  </button>
                </div>
                <el-button
                  v-if="tab.dailyTimes.length < tab.videosPerDay"
                  size="small"
                  plain
                  @click="tab.dailyTimes.push('18:00')"
                >
                  <el-icon><Plus /></el-icon>
                  <span>添加时间点</span>
                </el-button>
              </div>
            </div>
          </div>
        </section>
      </div>

      <!-- 右栏：吸顶实时手机预览 + 发布检查与启动台 -->
      <aside class="composer-rail">
        <div class="rail-sticky">
          <!-- 手机预览卡片 -->
          <div class="preview-card">
            <div class="preview-card-head">
              <span class="preview-title">移动端预览</span>
              <span class="preview-platform-pill">{{ platformMap[tab.selectedPlatform] }}</span>
            </div>

            <div class="phone-mockup">
              <div class="phone-top-bar">
                <span>{{ tab.scheduleEnabled ? '定时排期' : '实时发布' }}</span>
                <span>9:16</span>
              </div>

              <div class="phone-media">
                <video
                  v-if="tab.fileList.length > 0 && tab.fileList[0].url"
                  :key="tab.fileList[0].url"
                  :src="tab.fileList[0].url"
                  :poster="tab.cover?.url || ''"
                  controls
                  muted
                  playsinline
                  class="phone-video"
                />
                <img
                  v-else-if="tab.cover?.url"
                  :src="tab.cover.url"
                  class="phone-video"
                  alt="封面预览"
                />
                <div v-else class="phone-empty">
                  <el-icon><VideoCamera /></el-icon>
                  <span>待添加成片视频</span>
                </div>
              </div>

              <div class="phone-overlay">
                <div class="phone-author">
                  @{{ primaryAccountName(tab) }}
                </div>
                <div class="phone-caption">
                  {{ tab.title.trim() || '这里将展示你的作品标题与核心观点...' }}
                </div>
                <div v-if="tab.selectedTopics.length > 0" class="phone-tags">
                  <span v-for="t in tab.selectedTopics.slice(0, 5)" :key="t">#{{ t }}</span>
                </div>
              </div>
            </div>
          </div>

          <!-- 发布就绪检查与操作台 -->
          <div class="launch-card">
            <div class="launch-head">
              <strong>发布前检查</strong>
              <span class="ready-count" :class="{ all: isTabReady(tab) }">
                {{ readyCheckCount(tab) }} / 4 已就绪
              </span>
            </div>

            <ul class="checklist">
              <li :class="{ done: tab.fileList.length > 0 }">
                <el-icon><Check /></el-icon>
                <span>视频成片</span>
                <small>{{ tab.fileList.length > 0 ? `${tab.fileList.length} 个文件` : '未添加' }}</small>
              </li>
              <li :class="{ done: Boolean(tab.selectedPlatform) }">
                <el-icon><Check /></el-icon>
                <span>发布平台</span>
                <small>{{ platformMap[tab.selectedPlatform] || '未选择' }}</small>
              </li>
              <li :class="{ done: tab.selectedAccounts.length > 0 }">
                <el-icon><Check /></el-icon>
                <span>目标账号</span>
                <small>{{ tab.selectedAccounts.length > 0 ? `已选 ${tab.selectedAccounts.length} 个` : '未选择' }}</small>
              </li>
              <li :class="{ done: Boolean(tab.title.trim()) }">
                <el-icon><Check /></el-icon>
                <span>作品标题</span>
                <small>{{ tab.title.trim() ? `${tab.title.trim().length} 字` : '未填写' }}</small>
              </li>
            </ul>

            <div class="launch-actions">
              <el-button
                type="primary"
                class="coral-btn launch-submit-btn"
                size="large"
                :loading="publishingTabName === tab.name"
                @click="handleSinglePublish(tab)"
              >
                <el-icon><Promotion /></el-icon>
                <span>{{ tab.scheduleEnabled ? '提交定时发布' : '立即发布作品' }}</span>
              </el-button>
              <el-button class="reset-btn" @click="resetTab(tab)">重置本任务</el-button>
            </div>
          </div>
        </div>
      </aside>
    </div>

    <!-- ==================== 单例弹窗：素材库选择 ==================== -->
    <el-dialog
      v-model="materialLibraryVisible"
      title="从素材库选择视频"
      width="720px"
      class="material-library-dialog"
    >
      <div class="material-picker-body">
        <div class="picker-search-bar">
          <el-input
            v-model="materialPickerSearch"
            placeholder="搜索素材文件名..."
            :prefix-icon="Search"
            clearable
          />
          <span class="picker-count">已选 {{ selectedMaterials.length }} 个</span>
        </div>

        <el-checkbox-group v-if="filteredPickerMaterials.length > 0" v-model="selectedMaterials">
          <div class="picker-grid">
            <label
              v-for="material in filteredPickerMaterials"
              :key="material.id"
              class="picker-item"
              :class="{ checked: selectedMaterials.includes(material.id) }"
            >
              <el-checkbox :value="material.id" :label="material.id" class="picker-checkbox">
                <div class="picker-info">
                  <div class="picker-name" :title="material.filename">{{ material.filename }}</div>
                  <div class="picker-meta">
                    <span>{{ material.filesize }} MB</span>
                    <span>{{ material.upload_time }}</span>
                  </div>
                </div>
              </el-checkbox>
            </label>
          </div>
        </el-checkbox-group>

        <el-empty v-else description="素材库暂无匹配文件" />
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="materialLibraryVisible = false">取消</el-button>
          <el-button type="primary" class="coral-btn" @click="confirmMaterialSelection">
            导入所选 ({{ selectedMaterials.length }})
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- ==================== 单例弹窗：批量发布进度 ==================== -->
    <el-dialog
      v-model="batchPublishDialogVisible"
      title="批量发布进度"
      width="500px"
      :close-on-click-modal="false"
      :close-on-press-escape="false"
      :show-close="publishProgress === 100"
    >
      <div class="publish-progress">
        <el-progress
          :percentage="publishProgress"
          :status="publishProgress === 100 ? 'success' : ''"
          :stroke-width="10"
        />
        <div v-if="currentPublishingTab && publishProgress < 100" class="current-publishing">
          正在发布：<strong>{{ currentPublishingTab.label }}</strong>
        </div>

        <div v-if="publishResults.length > 0" class="publish-results">
          <div
            v-for="(result, index) in publishResults"
            :key="index"
            :class="['result-item', result.status]"
          >
            <el-icon v-if="result.status === 'success'"><Check /></el-icon>
            <el-icon v-else-if="result.status === 'error'"><Close /></el-icon>
            <el-icon v-else><InfoFilled /></el-icon>
            <span class="label">{{ result.label }}</span>
            <span class="message">{{ result.message }}</span>
          </div>
        </div>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button v-if="publishProgress < 100" @click="cancelBatchPublish">
            取消剩余任务
          </el-button>
          <el-button
            v-if="publishProgress === 100"
            type="primary"
            class="coral-btn"
            @click="batchPublishDialogVisible = false"
          >
            完成
          </el-button>
        </div>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import {
  Upload,
  Plus,
  Close,
  Folder,
  Check,
  InfoFilled,
  Refresh,
  Delete,
  Search,
  VideoCamera,
  Promotion
} from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { useAccountStore } from '@/stores/account'
import { useAppStore } from '@/stores/app'
import { accountApi } from '@/api/account'
import { materialApi } from '@/api/material'
import { kouboApi } from '@/api/koubo'
import { http } from '@/utils/request'

const apiBaseUrl = import.meta.env.VITE_API_BASE_URL || 'http://localhost:5409'

const authHeaders = computed(() => {
  const token = localStorage.getItem('token') || ''
  return token ? { Authorization: `Bearer ${token}` } : {}
})

const accountStore = useAccountStore()
const appStore = useAppStore()

// 平台定义（与后端 type 字段一致）
const platforms = [
  { key: 3, name: '抖音', short: '抖', bg: '#111827', color: '#ffffff' },
  { key: 2, name: '视频号', short: '视', bg: '#fff7ed', color: '#ea580c' },
  { key: 1, name: '小红书', short: '红', bg: '#fef2f2', color: '#ef4444' },
  { key: 4, name: '快手', short: '快', bg: '#fff1f2', color: '#f97316' }
]

const platformMap = {
  3: '抖音',
  2: '视频号',
  1: '小红书',
  4: '快手'
}

const recommendedTopics = [
  'AI工具', '人工智能', '效率神器', '科技数码', '干货分享', '自媒体运营',
  '口播', '创业思考', '职场成长', '生活记录', '美食', '旅行'
]

let tabCounter = 1
const activeTab = ref('tab1')
const accountsLoading = ref(false)
const publishingTabName = ref('')

const createTabModel = (idx, defaultPlatform = 3) => ({
  name: `tab${idx}`,
  label: `任务 ${idx}`,
  fileList: [],
  displayFileList: [],
  selectedAccounts: [],
  selectedPlatform: defaultPlatform,
  title: '',
  selectedTopics: [],
  topicDraft: '',
  scheduleEnabled: false,
  videosPerDay: 1,
  dailyTimes: ['10:00'],
  startDays: 0,
  publishStatus: null,
  cover: null,
  kouboProjectId: null
})

const tabs = reactive([createTabModel(1, 3)])

// 刷新已绑定账号
const refreshAccounts = async () => {
  accountsLoading.value = true
  try {
    const res = await accountApi.getValidAccounts()
    if (res.code === 200 && Array.isArray(res.data)) {
      accountStore.setAccounts(res.data)
    }
  } catch (error) {
    console.error('加载账号列表失败:', error)
  } finally {
    accountsLoading.value = false
  }
}

const getPlatformAccounts = (platformKey) => {
  const name = platformMap[platformKey]
  if (!name) return []
  return accountStore.accounts.filter((acc) => acc.platform === name)
}

const selectPlatform = (tab, platformKey) => {
  if (tab.selectedPlatform === platformKey) return
  tab.selectedPlatform = platformKey
  tab.selectedAccounts = []
}

const toggleAccount = (tab, accountId) => {
  const idx = tab.selectedAccounts.indexOf(accountId)
  if (idx > -1) {
    tab.selectedAccounts.splice(idx, 1)
  } else {
    tab.selectedAccounts.push(accountId)
  }
}

const isAllPlatformAccountsSelected = (tab) => {
  const list = getPlatformAccounts(tab.selectedPlatform)
  return list.length > 0 && list.every((acc) => tab.selectedAccounts.includes(acc.id))
}

const toggleSelectAllAccounts = (tab) => {
  const list = getPlatformAccounts(tab.selectedPlatform)
  if (isAllPlatformAccountsSelected(tab)) {
    tab.selectedAccounts = []
  } else {
    tab.selectedAccounts = list.map((acc) => acc.id)
  }
}

const primaryAccountName = (tab) => {
  if (tab.selectedAccounts.length === 0) return '选择发布账号'
  const acc = accountStore.accounts.find((a) => a.id === tab.selectedAccounts[0])
  const suffix = tab.selectedAccounts.length > 1 ? ` 等${tab.selectedAccounts.length}号` : ''
  return (acc ? acc.name : tab.selectedAccounts[0]) + suffix
}

// 就绪度检查
const readyCheckCount = (tab) => {
  let score = 0
  if (tab.fileList.length > 0) score++
  if (tab.selectedPlatform) score++
  if (tab.selectedAccounts.length > 0) score++
  if (tab.title.trim()) score++
  return score
}

const isTabReady = (tab) => readyCheckCount(tab) === 4

// 载入口播草稿
const loadKouboPublishDraft = () => {
  const raw = localStorage.getItem('koubo_publish_draft')
  if (!raw) return
  try {
    const draft = JSON.parse(raw)
    const tab = tabs[0]
    tab.label = '口播成片'
    tab.title = draft.title || ''
    tab.selectedTopics = Array.isArray(draft.tags) ? draft.tags : []
    if (draft.video) {
      tab.fileList = [{
        name: draft.video.original_name || 'final.mp4',
        path: draft.video.absolute_path,
        url: `${apiBaseUrl}${draft.video.content_url}?token=${encodeURIComponent(localStorage.getItem('koubo_admin_token') || '')}`,
        size: draft.video.size || 0
      }]
      tab.displayFileList = [...tab.fileList]
    }
    if (draft.cover) {
      tab.cover = {
        path: draft.cover.absolute_path,
        url: `${apiBaseUrl}${draft.cover.content_url}?token=${encodeURIComponent(localStorage.getItem('koubo_admin_token') || '')}`
      }
    }
    tab.kouboProjectId = draft.project_id || null
    localStorage.removeItem('koubo_publish_draft')
    ElMessage.success('口播成片和发布文案已载入，请选择发布账号')
  } catch (error) {
    console.error('Failed to load koubo publish draft', error)
  }
}

onMounted(() => {
  loadKouboPublishDraft()
  if (accountStore.accounts.length === 0) {
    refreshAccounts()
  }
})

// Tab 管理
const addTab = () => {
  tabCounter++
  const newTab = createTabModel(tabCounter, 3)
  tabs.push(newTab)
  activeTab.value = newTab.name
}

const removeTab = (tabName) => {
  const index = tabs.findIndex((tab) => tab.name === tabName)
  if (index > -1) {
    tabs.splice(index, 1)
    if (activeTab.value === tabName && tabs.length > 0) {
      activeTab.value = tabs[0].name
    }
  }
}

const resetTab = (tab) => {
  tab.fileList = []
  tab.displayFileList = []
  tab.selectedAccounts = []
  tab.title = ''
  tab.selectedTopics = []
  tab.topicDraft = ''
  tab.scheduleEnabled = false
  tab.videosPerDay = 1
  tab.dailyTimes = ['10:00']
  tab.startDays = 0
  tab.publishStatus = null
  tab.cover = null
  ElMessage.info('已重置当前发布任务')
}

// 文件上传与素材库导入
const formatSize = (bytes) => {
  const mb = (Number(bytes) || 0) / (1024 * 1024)
  return `${mb.toFixed(2)} MB`
}

const handleUploadSuccess = (response, file, tab) => {
  if (response.code === 200) {
    const filePath = response.data?.path || response.data
    const filename = String(filePath).split('/').pop()
    const fileInfo = {
      name: file.name,
      url: materialApi.getMaterialPreviewUrl(filename),
      path: filePath,
      size: file.size || 0,
      type: file.type
    }
    tab.fileList.push(fileInfo)
    tab.displayFileList = tab.fileList.map((item) => ({ name: item.name, url: item.url }))
    ElMessage.success(`已添加视频：${file.name}`)
  } else {
    ElMessage.error(response.msg || '上传失败')
  }
}

const handleUploadError = (error) => {
  console.error('上传错误:', error)
  ElMessage.error('视频上传失败，请检查文件格式与网络')
}

const removeFile = (tab, index) => {
  tab.fileList.splice(index, 1)
  tab.displayFileList = tab.fileList.map((item) => ({ name: item.name, url: item.url }))
}

// 素材库弹窗（单例）
const materialLibraryVisible = ref(false)
const currentUploadTab = ref(null)
const selectedMaterials = ref([])
const materialPickerSearch = ref('')
const materials = computed(() => appStore.materials)

const filteredPickerMaterials = computed(() => {
  const q = materialPickerSearch.value.trim().toLowerCase()
  if (!q) return materials.value
  return materials.value.filter((m) => (m.filename || '').toLowerCase().includes(q))
})

const openMaterialLibrary = async (tab) => {
  currentUploadTab.value = tab
  materialPickerSearch.value = ''
  if (materials.value.length === 0) {
    try {
      const response = await materialApi.getAllMaterials()
      if (response.code === 200) {
        appStore.setMaterials(response.data)
      }
    } catch (error) {
      console.error('获取素材列表出错:', error)
      return
    }
  }
  selectedMaterials.value = []
  materialLibraryVisible.value = true
}

const confirmMaterialSelection = () => {
  if (selectedMaterials.value.length === 0) {
    ElMessage.warning('请先选择至少一个素材')
    return
  }
  if (currentUploadTab.value) {
    selectedMaterials.value.forEach((materialId) => {
      const material = materials.value.find((m) => m.id === materialId)
      if (material) {
        const fileInfo = {
          name: material.filename,
          url: materialApi.getMaterialPreviewUrl(material.file_path.split('/').pop()),
          path: material.file_path,
          size: (Number(material.filesize) || 0) * 1024 * 1024,
          type: 'video/mp4'
        }
        const exists = currentUploadTab.value.fileList.some((file) => file.path === fileInfo.path)
        if (!exists) {
          currentUploadTab.value.fileList.push(fileInfo)
        }
      }
    })
    currentUploadTab.value.displayFileList = currentUploadTab.value.fileList.map((item) => ({
      name: item.name,
      url: item.url
    }))
  }
  const addedCount = selectedMaterials.value.length
  materialLibraryVisible.value = false
  selectedMaterials.value = []
  currentUploadTab.value = null
  ElMessage.success(`已导入 ${addedCount} 个视频素材`)
}

// 话题操作（内联）
const addInlineTopic = (tab) => {
  const raw = String(tab.topicDraft || '').replace(/^#+/, '').trim()
  if (!raw) return
  if (!tab.selectedTopics.includes(raw)) {
    tab.selectedTopics.push(raw)
  }
  tab.topicDraft = ''
}

const toggleTopicOnTab = (tab, topic) => {
  const idx = tab.selectedTopics.indexOf(topic)
  if (idx > -1) {
    tab.selectedTopics.splice(idx, 1)
  } else {
    tab.selectedTopics.push(topic)
  }
}

const removeTopic = (tab, index) => {
  tab.selectedTopics.splice(index, 1)
}

// 单任务发布核心
const confirmPublish = async (tab) => {
  if (tab.fileList.length === 0) {
    const err = new Error('请先添加视频文件')
    ElMessage.error(err.message)
    throw err
  }
  if (!tab.title.trim()) {
    const err = new Error('请输入作品标题')
    ElMessage.error(err.message)
    throw err
  }
  if (!tab.selectedPlatform) {
    const err = new Error('请选择发布平台')
    ElMessage.error(err.message)
    throw err
  }
  if (tab.selectedAccounts.length === 0) {
    const err = new Error('请选择至少一个发布账号')
    ElMessage.error(err.message)
    throw err
  }

  const currentPlatformName = platformMap[tab.selectedPlatform]
  const selectedAccountObjects = tab.selectedAccounts
    .map((accountId) => accountStore.accounts.find((acc) => acc.id === accountId))
    .filter(Boolean)
  const invalidAccounts = selectedAccountObjects.filter((account) => account.platform !== currentPlatformName)
  if (invalidAccounts.length > 0) {
    tab.selectedAccounts = []
    const err = new Error('已选账号与当前平台不一致，请重新选择账号')
    ElMessage.error(err.message)
    throw err
  }

  const publishData = {
    type: tab.selectedPlatform,
    title: tab.title.trim(),
    tags: tab.selectedTopics,
    fileList: tab.fileList.map((file) => file.path),
    accountList: selectedAccountObjects.map((account) => account.filePath),
    enableTimer: tab.scheduleEnabled ? 1 : 0,
    videosPerDay: tab.scheduleEnabled ? tab.videosPerDay || 1 : 1,
    dailyTimes: tab.scheduleEnabled ? tab.dailyTimes || ['10:00'] : ['10:00'],
    startDays: tab.scheduleEnabled ? tab.startDays || 0 : 0,
    category: 0
  }
  if (tab.cover?.path) {
    publishData.thumbnail = tab.cover.path
  }

  try {
    const data = await http.post('/postVideo', publishData)
    if (data.code === 200) {
      if (tab.kouboProjectId) {
        kouboApi.markPublished(tab.kouboProjectId, {
          platform: tab.selectedPlatform,
          status: 'success'
        }).catch((error) => console.error('Failed to update koubo project status', error))
      }
      tab.publishStatus = {
        message: '作品已提交发布任务，请留意对应平台发布状态',
        type: 'success'
      }
      tab.fileList = []
      tab.displayFileList = []
      tab.title = ''
      tab.selectedTopics = []
      tab.selectedAccounts = []
      tab.scheduleEnabled = false
      tab.cover = null
      return true
    }
    throw new Error(data.msg || '发布失败')
  } catch (error) {
    const msg = error?.response?.data?.msg || error?.message || '发布失败，请检查网络或账号状态'
    if (tab.kouboProjectId) {
      kouboApi.markPublished(tab.kouboProjectId, {
        platform: tab.selectedPlatform,
        status: 'failed',
        error_message: msg
      }).catch((err) => console.error('Failed to update koubo project status', err))
    }
    tab.publishStatus = {
      message: `发布失败：${msg}`,
      type: 'error'
    }
    throw new Error(msg)
  }
}

const handleSinglePublish = async (tab) => {
  if (publishingTabName.value) return
  publishingTabName.value = tab.name
  try {
    await confirmPublish(tab)
    ElMessage.success('发布任务已提交')
  } catch {
    // 错误状态已写入 tab.publishStatus
  } finally {
    publishingTabName.value = ''
  }
}

// 批量发布
const batchPublishing = ref(false)
const batchPublishDialogVisible = ref(false)
const currentPublishingTab = ref(null)
const publishProgress = ref(0)
const publishResults = ref([])
const isCancelled = ref(false)

const cancelBatchPublish = () => {
  isCancelled.value = true
  ElMessage.info('正在取消剩余任务...')
}

const batchPublish = async () => {
  if (tabs.length === 1) {
    await handleSinglePublish(tabs[0])
    return
  }
  if (batchPublishing.value) return

  batchPublishing.value = true
  currentPublishingTab.value = null
  publishProgress.value = 0
  publishResults.value = []
  isCancelled.value = false
  batchPublishDialogVisible.value = true

  try {
    for (let i = 0; i < tabs.length; i++) {
      if (isCancelled.value) {
        publishResults.value.push({
          label: tabs[i].label,
          status: 'cancelled',
          message: '已取消'
        })
        continue
      }
      const tab = tabs[i]
      currentPublishingTab.value = tab
      publishProgress.value = Math.floor((i / tabs.length) * 100)
      try {
        await confirmPublish(tab)
        publishResults.value.push({
          label: tab.label,
          status: 'success',
          message: '发布成功'
        })
      } catch (error) {
        publishResults.value.push({
          label: tab.label,
          status: 'error',
          message: error.message
        })
      }
    }

    publishProgress.value = 100
    const successCount = publishResults.value.filter((r) => r.status === 'success').length
    const failCount = publishResults.value.filter((r) => r.status === 'error').length
    if (failCount === 0 && !isCancelled.value) {
      ElMessage.success(`全部 ${successCount} 个任务发布成功`)
    } else {
      ElMessage.warning(`发布结束：${successCount} 成功，${failCount} 失败`)
    }
  } finally {
    batchPublishing.value = false
    isCancelled.value = false
  }
}
</script>

<style lang="scss" scoped>
@use '@/styles/variables.scss' as *;

.publish-center {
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

/* ==================== 顶部页头与任务栏 ==================== */
.studio-header-card {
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

    .studio-badge {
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
    gap: 10px;
  }

  .task-strip {
    padding: 12px 24px;
    background: #f8fafc;
    border-top: 1px solid #eef2f7;
  }

  .task-tabs {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .task-tab {
    display: inline-flex;
    align-items: center;
    gap: 7px;
    padding: 6px 12px;
    border-radius: 10px;
    border: 1px solid #e2e8f0;
    background: #ffffff;
    color: #475569;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.16s ease;

    &:hover {
      border-color: #cbd5e1;
      color: #0f172a;
    }

    &.active {
      border-color: #ff5a4f;
      background: rgba(255, 90, 79, 0.08);
      color: #0f172a;
      box-shadow: 0 2px 10px rgba(255, 90, 79, 0.12);

      .task-platform-mini {
        background: #ff5a4f;
        color: #ffffff;
      }
    }

    .readiness-dot {
      width: 7px;
      height: 7px;
      border-radius: 50%;
      background: #cbd5e1;

      &.ready {
        background: #10b981;
      }
    }

    .task-platform-mini {
      font-size: 11px;
      font-weight: 700;
      padding: 1px 6px;
      border-radius: 5px;
      background: #f1f5f9;
      color: #475569;
    }

    .task-file-badge {
      font-size: 11px;
      padding: 0 6px;
      border-radius: 999px;
      background: #e2e8f0;
      color: #334155;
    }

    .task-close-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      width: 18px;
      height: 18px;
      border: none;
      border-radius: 50%;
      background: transparent;
      color: #94a3b8;
      cursor: pointer;
      padding: 0;

      &:hover {
        background: rgba(15, 23, 42, 0.08);
        color: #0f172a;
      }
    }
  }
}

/* ==================== 两栏主体工作区 ==================== */
.composer-workspace {
  display: grid;
  grid-template-columns: minmax(0, 1fr) 348px;
  gap: 18px;
  align-items: start;
}

.composer-main {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.status-banner {
  border-radius: 12px;
}

.composer-card {
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  padding: 20px 22px;
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.03);
}

.card-head {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  gap: 12px;
  margin-bottom: 16px;

  .card-head-left {
    display: flex;
    align-items: flex-start;
    gap: 12px;
  }

  .step-num {
    display: inline-flex;
    align-items: center;
    justify-content: center;
    width: 28px;
    height: 28px;
    border-radius: 9px;
    background: rgba(255, 90, 79, 0.1);
    color: #ff5a4f;
    font-size: 12px;
    font-weight: 800;
    flex-shrink: 0;
  }

  h2 {
    margin: 0;
    font-size: 15.5px;
    font-weight: 700;
    color: #0f172a;
    line-height: 1.3;
  }

  p {
    margin: 3px 0 0;
    font-size: 12.5px;
    color: #64748b;
  }
}

/* ---------- Step 01: 平台与账号 ---------- */
.platform-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 10px;
}

.platform-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px;
  border-radius: 12px;
  border: 1.5px solid #e6ecf5;
  background: #f8fafc;
  text-align: left;
  cursor: pointer;
  transition: all 0.16s ease;

  &:hover {
    border-color: #cbd5e1;
    background: #ffffff;
  }

  &.active {
    border-color: #ff5a4f;
    background: #ffffff;
    box-shadow: 0 6px 16px rgba(255, 90, 79, 0.12);
  }

  .platform-monogram {
    width: 34px;
    height: 34px;
    border-radius: 10px;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    font-weight: 800;
    flex-shrink: 0;
  }

  .platform-meta {
    display: flex;
    flex-direction: column;
    min-width: 0;

    strong {
      font-size: 13.5px;
      color: #0f172a;
    }

    span {
      font-size: 11.5px;
      color: #64748b;
      margin-top: 2px;
    }
  }

  .platform-check {
    margin-left: auto;
    color: #ff5a4f;
    font-size: 16px;
  }
}

.inline-accounts-block {
  margin-top: 16px;
  padding-top: 14px;
  border-top: 1px solid #f1f5f9;

  .sub-label-row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 10px;
  }

  .sub-label {
    font-size: 13px;
    font-weight: 600;
    color: #334155;

    small {
      font-weight: 500;
      color: #64748b;
    }
  }
}

.account-chip-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(190px, 1fr));
  gap: 10px;
}

.account-chip {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 12px;
  border-radius: 11px;
  border: 1.5px solid #e2e8f0;
  background: #ffffff;
  text-align: left;
  cursor: pointer;
  transition: all 0.16s ease;

  &:hover {
    border-color: #cbd5e1;
    background: #f8fafc;
  }

  &.selected {
    border-color: #ff5a4f;
    background: rgba(255, 90, 79, 0.06);
  }

  .acc-avatar {
    width: 30px;
    height: 30px;
    border-radius: 50%;
    background: #0f172a;
    color: #ffffff;
    font-size: 12px;
    font-weight: 700;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .acc-info {
    display: flex;
    flex-direction: column;
    min-width: 0;
    flex: 1;
  }

  .acc-name {
    font-size: 13px;
    font-weight: 600;
    color: #0f172a;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .acc-status {
    font-size: 11px;
    color: #ef4444;

    &.ok {
      color: #10b981;
    }
  }

  .acc-check {
    color: #ff5a4f;
    flex-shrink: 0;
  }
}

.account-empty-hint {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  border-radius: 10px;
  background: #f8fafc;
  border: 1px dashed #cbd5e1;
  font-size: 13px;
  color: #64748b;
}

/* ---------- Step 02: 视频成片 ---------- */
.inline-video-dropzone {
  width: 100%;

  :deep(.el-upload) {
    width: 100%;
  }

  :deep(.el-upload-dragger) {
    width: 100%;
    padding: 22px 20px;
    border-radius: 12px;
    border: 1.5px dashed #cbd5e1;
    background: #f8fafc;
    transition: all 0.18s ease;

    &:hover {
      border-color: #ff5a4f;
      background: rgba(255, 90, 79, 0.03);
    }
  }

  .dropzone-inner {
    display: flex;
    align-items: center;
    justify-content: center;
    gap: 14px;
  }

  .dropzone-icon {
    width: 42px;
    height: 42px;
    border-radius: 12px;
    background: rgba(255, 90, 79, 0.1);
    color: #ff5a4f;
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 20px;
  }

  .dropzone-copy {
    display: flex;
    flex-direction: column;
    text-align: left;
    gap: 3px;

    strong {
      font-size: 13.5px;
      color: #0f172a;
      font-weight: 600;

      em {
        font-style: normal;
        color: #ff5a4f;
      }
    }

    span {
      font-size: 12px;
      color: #64748b;
    }
  }
}

.attached-files {
  margin-top: 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.attached-file-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 14px;
  border-radius: 11px;
  background: #f8fafc;
  border: 1px solid #e6ecf5;

  .file-icon-box {
    width: 34px;
    height: 34px;
    border-radius: 9px;
    background: #0f172a;
    color: #ffffff;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
  }

  .file-meta {
    display: flex;
    flex-direction: column;
    min-width: 0;
    flex: 1;
  }

  .file-name-link {
    font-size: 13.5px;
    font-weight: 600;
    color: #0f172a;
    text-decoration: none;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;

    &:hover {
      color: #ff5a4f;
    }
  }

  .file-sub {
    font-size: 11.5px;
    color: #64748b;
    margin-top: 2px;
  }
}

/* ---------- Step 03: 标题与话题 ---------- */
.field-block {
  display: flex;
  flex-direction: column;
  gap: 8px;

  & + .field-block {
    margin-top: 16px;
  }
}

.field-label {
  font-size: 13px;
  font-weight: 600;
  color: #334155;

  small {
    font-weight: 400;
    color: #94a3b8;
  }
}

.topic-input-bar {
  display: flex;
  gap: 10px;
}

.selected-topic-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 4px;
}

.selected-topic-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 4px 10px;
  border-radius: 999px;
  background: rgba(255, 90, 79, 0.1);
  color: #e0483d;
  font-size: 12.5px;
  font-weight: 600;

  button {
    display: inline-flex;
    align-items: center;
    border: none;
    background: transparent;
    color: #e0483d;
    cursor: pointer;
    padding: 0;
    font-size: 12px;
  }
}

.quick-topics {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
  margin-top: 4px;

  .quick-label {
    font-size: 12px;
    color: #64748b;
  }

  .quick-topic-chip {
    padding: 4px 10px;
    border-radius: 999px;
    border: 1px solid #e2e8f0;
    background: #f8fafc;
    color: #475569;
    font-size: 12px;
    cursor: pointer;
    transition: all 0.15s ease;

    &:hover {
      border-color: #cbd5e1;
      color: #0f172a;
    }

    &.active {
      border-color: #ff5a4f;
      background: #ff5a4f;
      color: #ffffff;
    }
  }
}

/* ---------- Step 04: 定时发布策略 ---------- */
.mode-toggle {
  display: inline-flex;
  gap: 4px;
  padding: 3px;
  background: #f1f5f9;
  border-radius: 10px;

  .mode-btn {
    border: none;
    background: transparent;
    padding: 6px 12px;
    border-radius: 8px;
    font-size: 12.5px;
    font-weight: 600;
    color: #64748b;
    cursor: pointer;
    transition: all 0.16s ease;

    &.active {
      background: #ffffff;
      color: #0f172a;
      box-shadow: 0 2px 6px rgba(15, 23, 42, 0.08);
    }
  }
}

.schedule-panel {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 16px;
  border-radius: 12px;
  background: #f8fafc;
  border: 1px solid #e6ecf5;

  .schedule-row-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 14px;
  }

  .schedule-field {
    display: flex;
    flex-direction: column;
    gap: 6px;
  }

  .schedule-label {
    font-size: 12.5px;
    font-weight: 600;
    color: #475569;
  }

  .time-slots {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px;
  }

  .time-slot-item {
    display: inline-flex;
    align-items: center;
    gap: 4px;
  }

  .slot-remove-btn {
    width: 24px;
    height: 24px;
    border-radius: 6px;
    border: 1px solid #e2e8f0;
    background: #ffffff;
    color: #64748b;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;

    &:hover {
      color: #ef4444;
      border-color: #fecaca;
    }
  }
}

/* ==================== 右栏：实时预览 + 启动台 ==================== */
.composer-rail {
  .rail-sticky {
    position: sticky;
    top: 16px;
    display: flex;
    flex-direction: column;
    gap: 16px;
  }
}

.preview-card,
.launch-card {
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  padding: 16px;
  box-shadow: 0 4px 16px rgba(15, 23, 42, 0.03);
}

.preview-card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;

  .preview-title {
    font-size: 13.5px;
    font-weight: 700;
    color: #0f172a;
  }

  .preview-platform-pill {
    font-size: 11px;
    font-weight: 700;
    padding: 2px 9px;
    border-radius: 999px;
    background: #0f172a;
    color: #ffffff;
  }
}

.phone-mockup {
  position: relative;
  height: 410px;
  border-radius: 22px;
  overflow: hidden;
  background: linear-gradient(160deg, #0b101d 0%, #172033 100%);
  border: 4px solid #0f172a;
  display: flex;
  flex-direction: column;

  .phone-top-bar {
    position: absolute;
    top: 10px;
    left: 12px;
    right: 12px;
    z-index: 2;
    display: flex;
    justify-content: space-between;
    pointer-events: none;

    span {
      font-size: 10.5px;
      font-weight: 600;
      padding: 2px 8px;
      border-radius: 999px;
      background: rgba(15, 23, 42, 0.68);
      color: #e2e8f0;
      backdrop-filter: blur(6px);
    }
  }

  .phone-media {
    flex: 1;
    display: flex;
    align-items: center;
    justify-content: center;
    overflow: hidden;

    .phone-video {
      width: 100%;
      height: 100%;
      object-fit: cover;
    }

    .phone-empty {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
      color: #64748b;
      font-size: 12.5px;

      .el-icon {
        font-size: 28px;
        opacity: 0.6;
      }
    }
  }

  .phone-overlay {
    position: absolute;
    left: 0;
    right: 0;
    bottom: 0;
    padding: 28px 14px 14px;
    background: linear-gradient(to top, rgba(6, 9, 17, 0.92) 30%, transparent);
    color: #ffffff;
    pointer-events: none;

    .phone-author {
      font-size: 12.5px;
      font-weight: 700;
      color: #f8fafc;
    }

    .phone-caption {
      margin-top: 5px;
      font-size: 12px;
      line-height: 1.45;
      color: #e2e8f0;
      display: -webkit-box;
      -webkit-line-clamp: 2;
      -webkit-box-orient: vertical;
      overflow: hidden;
    }

    .phone-tags {
      margin-top: 6px;
      display: flex;
      flex-wrap: wrap;
      gap: 6px;
      font-size: 11px;
      color: #fda4af;
      font-weight: 600;
    }
  }
}

.launch-card {
  .launch-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 12px;

    strong {
      font-size: 14px;
      color: #0f172a;
    }

    .ready-count {
      font-size: 11.5px;
      font-weight: 700;
      padding: 2px 8px;
      border-radius: 999px;
      background: #f1f5f9;
      color: #64748b;

      &.all {
        background: rgba(16, 185, 129, 0.12);
        color: #059669;
      }
    }
  }

  .checklist {
    list-style: none;
    margin: 0 0 16px;
    padding: 0;
    display: flex;
    flex-direction: column;
    gap: 8px;

    li {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 12.5px;
      color: #64748b;

      .el-icon {
        width: 18px;
        height: 18px;
        border-radius: 50%;
        background: #f1f5f9;
        color: #94a3b8;
        font-size: 11px;
      }

      small {
        margin-left: auto;
        font-size: 11.5px;
        color: #94a3b8;
      }

      &.done {
        color: #0f172a;
        font-weight: 600;

        .el-icon {
          background: rgba(16, 185, 129, 0.15);
          color: #059669;
        }

        small {
          color: #059669;
          font-weight: 500;
        }
      }
    }
  }

  .launch-actions {
    display: flex;
    flex-direction: column;
    gap: 8px;

    .launch-submit-btn,
    .reset-btn {
      width: 100%;
      margin-left: 0;
    }
  }
}

/* ==================== 弹窗样式 ==================== */
.material-picker-body {
  padding: 0 16px;

  .picker-search-bar {
    display: flex;
    align-items: center;
    gap: 12px;
    margin-bottom: 14px;

    .picker-count {
      flex-shrink: 0;
      font-size: 12.5px;
      font-weight: 600;
      color: #ff5a4f;
    }
  }

  .picker-grid {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 10px;
    max-height: 380px;
    overflow-y: auto;
  }

  .picker-item {
    display: flex;
    padding: 10px 12px;
    border-radius: 10px;
    border: 1.5px solid #e6ecf5;
    background: #ffffff;
    cursor: pointer;

    &.checked {
      border-color: #ff5a4f;
      background: rgba(255, 90, 79, 0.05);
    }

    .picker-checkbox {
      width: 100%;
      height: auto;
    }

    .picker-info {
      display: flex;
      flex-direction: column;
      gap: 4px;
      min-width: 0;
    }

    .picker-name {
      font-size: 13px;
      font-weight: 600;
      color: #0f172a;
      max-width: 240px;
      overflow: hidden;
      text-overflow: ellipsis;
      white-space: nowrap;
    }

    .picker-meta {
      display: flex;
      gap: 10px;
      font-size: 11.5px;
      color: #64748b;
    }
  }
}

.publish-progress {
  padding: 10px 20px;

  .current-publishing {
    margin: 14px 0 4px;
    text-align: center;
    font-size: 13px;
    color: #475569;
  }

  .publish-results {
    margin-top: 16px;
    border-top: 1px solid #eef2f7;
    padding-top: 12px;
    max-height: 260px;
    overflow-y: auto;
    display: flex;
    flex-direction: column;
    gap: 8px;

    .result-item {
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 13px;
      padding: 8px 10px;
      border-radius: 8px;
      background: #f8fafc;

      .label {
        font-weight: 600;
        color: #0f172a;
      }

      .message {
        margin-left: auto;
        font-size: 12px;
        color: #64748b;
      }

      &.success {
        color: #059669;
      }

      &.error {
        color: #dc2626;
      }
    }
  }
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

@media (max-width: 1080px) {
  .composer-workspace {
    grid-template-columns: 1fr;
  }

  .platform-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
