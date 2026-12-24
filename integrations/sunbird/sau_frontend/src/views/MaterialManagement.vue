<template>
  <div class="material-management">
    <!-- 顶部页头 + 双标签切换 -->
    <div class="page-header-bar">
      <div class="header-copy">
        <div class="title-row">
          <h1>素材资产</h1>
          <span class="vibe-badge">Vibe-Motion × OpenFilm</span>
        </div>
        <p class="subtitle">
          沉淀可复用的参数化口播动画与本地媒体文件，支持实时调参预览、一键直出 OpenFilm 页面及 MCP 调用
        </p>
      </div>

      <div class="tab-switcher" role="tablist">
        <button
          type="button"
          class="tab-pill"
          :class="{ active: activeTab === 'motion' }"
          @click="activeTab = 'motion'"
        >
          <el-icon><Film /></el-icon>
          <span>动画素材库</span>
          <span class="tab-count">{{ motionAssets.length }}</span>
        </button>
        <button
          type="button"
          class="tab-pill"
          :class="{ active: activeTab === 'files' }"
          @click="switchToFilesTab"
        >
          <el-icon><Files /></el-icon>
          <span>媒体文件</span>
          <span class="tab-count">{{ appStore.materials.length }}</span>
        </button>
      </div>
    </div>

    <!-- ==================== Tab 1: 动画素材库 ==================== -->
    <section v-show="activeTab === 'motion'" class="motion-section">
      <!-- 筛选与工具栏 -->
      <div class="motion-toolbar">
        <div class="category-chips">
          <button
            v-for="cat in CATEGORY_OPTIONS"
            :key="cat.value"
            type="button"
            class="cat-chip"
            :class="{ active: selectedCategory === cat.value }"
            @click="selectedCategory = cat.value"
          >
            {{ cat.label }}
          </button>
        </div>

        <div class="toolbar-actions">
          <el-input
            v-model="motionSearch"
            placeholder="搜索动画名称、标签或模板..."
            :prefix-icon="Search"
            clearable
            class="motion-search-input"
          />
          <el-button type="primary" class="coral-btn" @click="openCreateStudio">
            <el-icon><Plus /></el-icon>
            <span>新建动画</span>
          </el-button>
          <el-button @click="loadMotionLibrary" :loading="motionLoading">
            <el-icon><Refresh /></el-icon>
          </el-button>
        </div>
      </div>

      <!-- 动画卡片网格 -->
      <div v-loading="motionLoading" class="motion-grid-wrap">
        <div v-if="filteredMotionAssets.length > 0" class="motion-grid">
          <article
            v-for="asset in filteredMotionAssets"
            :key="asset.id"
            class="motion-card"
          >
            <!-- 实时缩放动效预览舞台 -->
            <div class="card-stage" @click="openEditStudio(asset)">
              <div class="stage-viewport">
                <iframe
                  v-if="asset.preview_html"
                  class="stage-iframe"
                  sandbox="allow-scripts"
                  :srcdoc="asset.preview_html"
                  :style="cardIframeStyle(asset)"
                  :title="asset.name"
                />
                <div v-else class="stage-empty">暂无预览</div>
              </div>

              <div class="stage-overlay-top">
                <span class="meta-pill dark">
                  {{ asset.width }}×{{ asset.height }} · {{ Number(asset.duration).toFixed(1) }}s
                </span>
                <span v-if="asset.usage_count > 0" class="meta-pill coral">
                  已复用 {{ asset.usage_count }} 次
                </span>
              </div>

              <div class="stage-hover-cta">
                <span>点击进入调参预览</span>
              </div>
            </div>

            <!-- 卡片信息 -->
            <div class="card-body">
              <div class="card-title-row">
                <h3 class="card-title" :title="asset.name">{{ asset.name }}</h3>
                <span class="cat-badge">{{ categoryLabel(asset.category) }}</span>
              </div>

              <p class="card-desc">{{ asset.description || '参数化 OpenFilm 动画页面资产' }}</p>

              <div class="card-tags">
                <span class="tpl-tag">{{ templateOriginLabel(asset.template_id) }}</span>
                <span v-for="tag in (asset.tags || []).slice(0, 3)" :key="tag" class="soft-tag">
                  #{{ tag }}
                </span>
              </div>

              <div class="card-actions">
                <el-button size="small" type="primary" plain @click="openEditStudio(asset)">
                  <el-icon><EditPen /></el-icon>
                  <span>调参预览</span>
                </el-button>
                <el-button size="small" @click="openExportDialog(asset)">
                  <el-icon><FolderOpened /></el-icon>
                  <span>导出 OpenFilm</span>
                </el-button>
                <el-button
                  size="small"
                  circle
                  title="下载 OpenFilm HTML"
                  @click="downloadMotionHtml(asset)"
                >
                  <el-icon><Download /></el-icon>
                </el-button>
                <el-button
                  size="small"
                  circle
                  type="danger"
                  plain
                  title="删除动画素材"
                  @click="handleDeleteMotion(asset)"
                >
                  <el-icon><Delete /></el-icon>
                </el-button>
              </div>
            </div>
          </article>
        </div>

        <div v-else class="empty-panel">
          <el-empty description="当前筛选下暂无动画素材">
            <el-button type="primary" class="coral-btn" @click="openCreateStudio">
              新建一个 Vibe-Motion 动画
            </el-button>
          </el-empty>
        </div>
      </div>
    </section>

    <!-- ==================== Tab 2: 媒体文件（完整保留原有功能） ==================== -->
    <section v-show="activeTab === 'files'" class="files-section">
      <div class="material-list-container">
        <div class="material-search">
          <el-input
            v-model="searchKeyword"
            placeholder="输入文件名搜索"
            :prefix-icon="Search"
            clearable
            @clear="handleSearch"
            @input="handleSearch"
          />
          <div class="action-buttons">
            <el-button type="primary" class="coral-btn" @click="handleUploadMaterial">
              <el-icon><Upload /></el-icon>
              <span>上传素材</span>
            </el-button>
            <el-button @click="fetchMaterials" :loading="isRefreshing">
              <el-icon :class="{ 'is-loading': isRefreshing }"><Refresh /></el-icon>
              <span>{{ isRefreshing ? '刷新中' : '刷新' }}</span>
            </el-button>
          </div>
        </div>

        <div v-if="filteredMaterials.length > 0" class="material-list">
          <el-table :data="filteredMaterials" style="width: 100%">
            <el-table-column prop="filename" label="文件名" min-width="260" />
            <el-table-column prop="filesize" label="文件大小" width="120">
              <template #default="scope">
                {{ scope.row.filesize }} MB
              </template>
            </el-table-column>
            <el-table-column prop="upload_time" label="上传时间" width="190" />
            <el-table-column label="操作" width="180">
              <template #default="scope">
                <el-button size="small" @click="handlePreview(scope.row)">预览</el-button>
                <el-button size="small" type="danger" plain @click="handleDelete(scope.row)">删除</el-button>
              </template>
            </el-table-column>
          </el-table>
        </div>

        <div v-else class="empty-data">
          <el-empty description="暂无媒体文件素材" />
        </div>
      </div>
    </section>

    <!-- ==================== 动画调参预览工作台弹窗 ==================== -->
    <el-dialog
      v-model="studioVisible"
      :title="studioMode === 'create' ? '新建动画素材' : `调参预览 · ${studioForm.name}`"
      width="1120px"
      top="4vh"
      destroy-on-close
      class="motion-studio-dialog"
    >
      <div class="studio-layout">
        <!-- 左侧：实时预览舞台 + 时间轴控制 -->
        <div class="studio-stage-col">
          <div class="stage-head">
            <span class="stage-dim-label">
              {{ studioForm.width }} × {{ studioForm.height }} · {{ Number(studioForm.duration).toFixed(1) }}s
            </span>
            <div class="backdrop-switch">
              <button
                v-for="bg in BACKDROP_OPTIONS"
                :key="bg.value"
                type="button"
                class="bg-chip"
                :class="{ active: studioBackdrop === bg.value }"
                @click="studioBackdrop = bg.value"
              >
                {{ bg.label }}
              </button>
            </div>
          </div>

          <div class="studio-canvas-frame" :class="`bg-${studioBackdrop}`" v-loading="studioPreviewLoading">
            <iframe
              v-if="studioPreviewHtml"
              ref="studioIframeRef"
              class="studio-iframe"
              sandbox="allow-scripts"
              :srcdoc="studioPreviewHtml"
              :style="studioIframeStyle"
              title="动画实时预览"
            />
            <div v-else class="stage-empty">正在渲染预览...</div>
          </div>

          <!-- 播放与逐帧拖拽条 -->
          <div class="transport-bar">
            <el-button size="small" circle @click="toggleStudioPlay">
              <el-icon>
                <VideoPause v-if="studioPlaying" />
                <VideoPlay v-else />
              </el-icon>
            </el-button>
            <el-slider
              v-model="studioTime"
              :min="0"
              :max="Number(studioForm.duration) || 4.5"
              :step="0.05"
              :show-tooltip="false"
              class="transport-slider"
              @input="handleStudioScrub"
            />
            <span class="timecode">
              {{ studioTime.toFixed(2) }}s / {{ (Number(studioForm.duration) || 4.5).toFixed(2) }}s
            </span>
          </div>
        </div>

        <!-- 右侧：模板选择 + 参数表单 -->
        <div class="studio-inspector-col">
          <el-form label-position="top" size="default" class="inspector-form">
            <el-form-item label="动画模板（Vibe-Motion 参数化 / 自定义 HTML）">
              <el-select
                v-model="studioForm.template_id"
                :disabled="studioMode === 'edit'"
                style="width: 100%"
                @change="handleTemplateChange"
              >
                <el-option
                  v-for="tpl in motionTemplates"
                  :key="tpl.id"
                  :label="`${tpl.name} (${tpl.inspired_by})`"
                  :value="tpl.id"
                />
                <el-option label="自定义 OpenFilm HTML（window.film 规范）" value="custom" />
              </el-select>
            </el-form-item>

            <div class="form-row-2">
              <el-form-item label="素材名称" required>
                <el-input v-model="studioForm.name" placeholder="例如：5 秒完播率刻度尺" />
              </el-form-item>
              <el-form-item label="标签（逗号分隔）">
                <el-input v-model="studioTagsText" placeholder="刻度尺, 数据, 口播" />
              </el-form-item>
            </div>

            <el-form-item label="使用说明">
              <el-input v-model="studioForm.description" placeholder="一句话说明这个动画适合用在什么口播场景" />
            </el-form-item>

            <!-- 画幅与时长 -->
            <div class="spec-row">
              <el-form-item label="画幅预设">
                <div class="ratio-chips">
                  <button
                    type="button"
                    class="ratio-chip"
                    :class="{ active: studioForm.width === 1280 && studioForm.height === 720 }"
                    @click="setCanvasSize(1280, 720)"
                  >
                    16:9 横屏
                  </button>
                  <button
                    type="button"
                    class="ratio-chip"
                    :class="{ active: studioForm.width === 1080 && studioForm.height === 1080 }"
                    @click="setCanvasSize(1080, 1080)"
                  >
                    1:1 方形
                  </button>
                  <button
                    type="button"
                    class="ratio-chip"
                    :class="{ active: studioForm.width === 1080 && studioForm.height === 1920 }"
                    @click="setCanvasSize(1080, 1920)"
                  >
                    9:16 竖屏
                  </button>
                </div>
              </el-form-item>

              <el-form-item label="时长 (秒)">
                <el-input-number
                  v-model="studioForm.duration"
                  :min="0.5"
                  :max="60"
                  :step="0.5"
                  controls-position="right"
                  style="width: 110px"
                  @change="schedulePreview"
                />
              </el-form-item>

              <el-form-item label="透明底">
                <el-switch v-model="studioForm.transparent_bg" @change="schedulePreview" />
              </el-form-item>
            </div>

            <!-- 动态模板参数区 -->
            <template v-if="studioForm.template_id !== 'custom' && activeTemplate">
              <div class="inspector-divider">
                <span>模板参数 · {{ activeTemplate.name }}</span>
              </div>

              <div class="params-grid">
                <el-form-item
                  v-for="field in activeTemplate.fields"
                  :key="field.key"
                  :label="field.label"
                  :class="{ 'span-2': field.type === 'textarea' || field.key === 'footerText' || field.key === 'headline' || field.key === 'body' }"
                >
                  <el-input
                    v-if="field.type === 'text'"
                    v-model="studioForm.params[field.key]"
                    @input="schedulePreview"
                  />
                  <el-input
                    v-else-if="field.type === 'textarea'"
                    v-model="studioForm.params[field.key]"
                    type="textarea"
                    :rows="3"
                    @input="schedulePreview"
                  />
                  <el-input-number
                    v-else-if="field.type === 'number'"
                    v-model="studioForm.params[field.key]"
                    controls-position="right"
                    style="width: 100%"
                    @change="schedulePreview"
                  />
                  <el-switch
                    v-else-if="field.type === 'boolean'"
                    v-model="studioForm.params[field.key]"
                    @change="schedulePreview"
                  />
                  <div v-else-if="field.type === 'color'" class="color-field">
                    <el-color-picker v-model="studioForm.params[field.key]" @change="schedulePreview" />
                    <el-input v-model="studioForm.params[field.key]" @input="schedulePreview" />
                  </div>
                </el-form-item>
              </div>
            </template>

            <!-- 自定义 OpenFilm HTML 代码区 -->
            <template v-else>
              <div class="inspector-divider">
                <span>自定义 OpenFilm HTML（需定义 window.film = { width, height, duration, frame }）</span>
              </div>
              <el-form-item>
                <el-input
                  v-model="studioForm.custom_html"
                  type="textarea"
                  :rows="10"
                  class="code-textarea"
                  placeholder="粘贴 OpenFilm pages/*.html 源码..."
                />
                <div class="code-actions">
                  <el-button size="small" @click="refreshStudioPreview">刷新预览</el-button>
                </div>
              </el-form-item>
            </template>
          </el-form>
        </div>
      </div>

      <template #footer>
        <div class="studio-footer">
          <div class="footer-left">
            <el-button
              v-if="studioMode === 'edit'"
              @click="saveStudioAsset(true)"
              :loading="studioSaving"
            >
              另存为新素材
            </el-button>
          </div>
          <div class="footer-right">
            <el-button @click="studioVisible = false">取消</el-button>
            <el-button type="primary" class="coral-btn" :loading="studioSaving" @click="saveStudioAsset(false)">
              {{ studioMode === 'create' ? '保存到动画库' : '保存修改' }}
            </el-button>
          </div>
        </div>
      </template>
    </el-dialog>

    <!-- ==================== 导出到 OpenFilm 工程弹窗 ==================== -->
    <el-dialog
      v-model="exportDialogVisible"
      title="导出动画页面到 OpenFilm 工程"
      width="560px"
    >
      <div v-if="exportTargetAsset" class="export-body">
        <div class="export-summary">
          <strong>{{ exportTargetAsset.name }}</strong>
          <span>将生成符合 <code>window.film</code> 规范的独立 HTML 文件并写入目标工程的 <code>pages/</code> 目录</span>
        </div>

        <el-form label-position="top">
          <el-form-item v-if="recentOpenFilmProjects.length > 0" label="最近打开的 OpenFilm 工程（点击快速选中）">
            <div class="recent-project-list">
              <button
                v-for="proj in recentOpenFilmProjects"
                :key="proj.path"
                type="button"
                class="recent-project-item"
                :class="{ active: exportForm.film_dir === proj.path }"
                @click="exportForm.film_dir = proj.path"
              >
                <div class="proj-top">
                  <span class="proj-name">{{ proj.name }}</span>
                  <span v-if="proj.has_film_html" class="proj-badge">film.html</span>
                </div>
                <div class="proj-path">{{ proj.path }}</div>
              </button>
            </div>
          </el-form-item>

          <el-form-item label="目标 OpenFilm 工程目录" required>
            <el-input
              v-model="exportForm.film_dir"
              placeholder="例如：/Users/.../04_工程/film"
              clearable
            />
          </el-form-item>

          <el-form-item label="页面文件名（写入 pages/<文件名>.html）">
            <el-input
              v-model="exportForm.filename"
              placeholder="例如：callout_metric（留空则使用素材 ID）"
              clearable
            >
              <template #prepend>pages/</template>
              <template #append>.html</template>
            </el-input>
          </el-form-item>
        </el-form>
      </div>

      <template #footer>
        <div class="dialog-footer">
          <el-button @click="exportDialogVisible = false">取消</el-button>
          <el-button type="primary" class="coral-btn" :loading="exporting" @click="submitExportOpenFilm">
            确认导出
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- ==================== 原有媒体上传对话框 ==================== -->
    <el-dialog
      v-model="uploadDialogVisible"
      title="上传媒体素材"
      width="460px"
      @close="handleUploadDialogClose"
    >
      <div class="upload-form">
        <el-form label-width="80px">
          <el-form-item label="文件名称:">
            <el-input
              v-model="customFilename"
              placeholder="选填"
              clearable
            />
          </el-form-item>
          <el-form-item label="选择文件">
            <el-upload
              class="upload-demo"
              drag
              :auto-upload="false"
              :on-change="handleFileChange"
              :file-list="fileList"
              :limit="1"
            >
              <el-icon class="el-icon--upload"><Upload /></el-icon>
              <div class="el-upload__text">
                将文件拖到此处，或<em>点击上传</em>
              </div>
              <template #tip>
                <div class="el-upload__tip">
                  支持视频、图片等格式文件，每次上传一个文件
                </div>
              </template>
            </el-upload>
          </el-form-item>
        </el-form>
      </div>
      <template #footer>
        <div class="dialog-footer">
          <el-button @click="uploadDialogVisible = false">取消</el-button>
          <el-button type="primary" class="coral-btn" @click="submitUpload" :loading="isUploading">
            {{ isUploading ? '上传中' : '确认上传' }}
          </el-button>
        </div>
      </template>
    </el-dialog>

    <!-- ==================== 原有媒体预览对话框 ==================== -->
    <el-dialog
      v-model="previewDialogVisible"
      title="素材预览"
      width="56%"
      top="8vh"
    >
      <div class="preview-container" v-if="currentMaterial">
        <div v-if="isVideoFile(currentMaterial.filename)" class="video-preview">
          <video controls style="max-width: 100%; max-height: 60vh;">
            <source :src="getPreviewUrl(currentMaterial.file_path)" type="video/mp4">
            您的浏览器不支持视频播放
          </video>
        </div>
        <div v-else-if="isImageFile(currentMaterial.filename)" class="image-preview">
          <img :src="getPreviewUrl(currentMaterial.file_path)" style="max-width: 100%; max-height: 60vh;" />
        </div>
        <div v-else class="file-info">
          <p>文件名: {{ currentMaterial.filename }}</p>
          <p>文件大小: {{ currentMaterial.filesize }} MB</p>
          <p>上传时间: {{ currentMaterial.upload_time }}</p>
          <el-button type="primary" @click="downloadFile(currentMaterial)">下载文件</el-button>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import {
  Refresh,
  Upload,
  Plus,
  Search,
  VideoPlay,
  VideoPause,
  Download,
  FolderOpened,
  Delete,
  EditPen,
  Film,
  Files
} from '@element-plus/icons-vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { materialApi, motionApi } from '@/api/material'
import { useAppStore } from '@/stores/app'

const appStore = useAppStore()
const activeTab = ref('motion')

// ==================== 动画素材库状态 ====================
const CATEGORY_OPTIONS = [
  { value: 'all', label: '全部' },
  { value: 'ruler', label: '3D 刻度尺' },
  { value: 'spotlight', label: '聚光灯' },
  { value: 'fisheye', label: '鱼眼屏摄' },
  { value: 'terminal', label: 'Claude 终端' },
  { value: 'vinyl', label: '黑胶拟物' },
  { value: 'finance', label: 'K 线终端' },
  { value: 'chat', label: '微信对话' },
  { value: 'particles', label: '3D 粒子' },
  { value: 'custom', label: '自定义 HTML' }
]

const BACKDROP_OPTIONS = [
  { value: 'dark', label: '深色舞台' },
  { value: 'checker', label: '透明棋盘' },
  { value: 'light', label: '浅色舞台' }
]

const motionTemplates = ref([])
const motionAssets = ref([])
const motionLoading = ref(false)
const selectedCategory = ref('all')
const motionSearch = ref('')

// 调参工作台弹窗状态
const studioVisible = ref(false)
const studioMode = ref('create') // 'create' | 'edit'
const studioSaving = ref(false)
const studioPreviewLoading = ref(false)
const studioPreviewHtml = ref('')
const studioBackdrop = ref('dark')
const studioPlaying = ref(true)
const studioTime = ref(0)
const studioIframeRef = ref(null)
const studioTagsText = ref('')
let previewDebounceTimer = null

const studioForm = reactive({
  id: '',
  name: '',
  template_id: 'ruler-progress',
  category: 'data',
  description: '',
  width: 1080,
  height: 1920,
  duration: 4.5,
  transparent_bg: true,
  params: {},
  custom_html: ''
})

// 导出 OpenFilm 弹窗状态
const exportDialogVisible = ref(false)
const exportTargetAsset = ref(null)
const recentOpenFilmProjects = ref([])
const exporting = ref(false)
const exportForm = reactive({
  film_dir: '',
  filename: ''
})

const templateById = computed(() => {
  const map = {}
  for (const tpl of motionTemplates.value) {
    map[tpl.id] = tpl
  }
  return map
})

const activeTemplate = computed(() => templateById.value[studioForm.template_id] || null)

const filteredMotionAssets = computed(() => {
  const q = motionSearch.value.trim().toLowerCase()
  return motionAssets.value.filter((asset) => {
    if (selectedCategory.value !== 'all' && asset.category !== selectedCategory.value) {
      return false
    }
    if (!q) return true
    const inName = (asset.name || '').toLowerCase().includes(q)
    const inDesc = (asset.description || '').toLowerCase().includes(q)
    const inTpl = (asset.template_id || '').toLowerCase().includes(q)
    const inTags = (asset.tags || []).some((t) => String(t).toLowerCase().includes(q))
    return inName || inDesc || inTpl || inTags
  })
})

const categoryLabel = (cat) => {
  const found = CATEGORY_OPTIONS.find((item) => item.value === cat)
  return found ? found.label : cat
}

const templateOriginLabel = (templateId) => {
  if (templateId === 'custom') return '自定义 OpenFilm'
  const tpl = templateById.value[templateId]
  return tpl ? tpl.name : templateId
}

const calcIframeStyle = (width, height, stageW, stageH) => {
  const w = Math.max(320, Number(width) || 1080)
  const h = Math.max(320, Number(height) || 1920)
  const scale = Math.min(stageW / w, stageH / h)
  return {
    width: `${w}px`,
    height: `${h}px`,
    transform: `translate(-50%, -50%) scale(${scale})`
  }
}

const cardIframeStyle = (asset) => calcIframeStyle(asset.width, asset.height, 360, 236)

const studioIframeStyle = computed(() =>
  calcIframeStyle(studioForm.width, studioForm.height, 444, 480)
)

const loadMotionLibrary = async () => {
  motionLoading.value = true
  try {
    const [tplRes, assetsRes] = await Promise.all([
      motionApi.listTemplates(),
      motionApi.listAssets()
    ])
    if (tplRes.code === 200) {
      motionTemplates.value = tplRes.data || []
    }
    if (assetsRes.code === 200) {
      motionAssets.value = assetsRes.data || []
    }
  } catch (error) {
    console.error('加载动画素材库失败:', error)
  } finally {
    motionLoading.value = false
  }
}

const buildTemplateDefaults = (templateId) => {
  const tpl = templateById.value[templateId]
  const out = {}
  if (tpl && Array.isArray(tpl.fields)) {
    for (const f of tpl.fields) {
      out[f.key] = f.default
    }
  }
  return out
}

const handleTemplateChange = (tplId) => {
  if (tplId === 'custom') {
    studioForm.category = 'custom'
    if (!studioForm.custom_html.trim()) {
      studioForm.custom_html = `<!doctype html>
<html lang="zh-CN">
<head><meta charset="utf-8"><style>
html,body{margin:0;width:1080px;height:1920px;background:transparent;display:flex;align-items:center;justify-content:center;font-family:-apple-system,"PingFang SC",sans-serif;}
#card{padding:40px 56px;border-radius:28px;background:rgba(12,16,26,0.92);color:#fff;font-size:56px;font-weight:800;border:2px solid #ff5a4f;}
</style></head>
<body>
<div id="card">自定义 OpenFilm 动画</div>
<script>
window.film = { width: 1080, height: 1920, duration: 4.0, ready: true, frame: frame };
function frame(t){ var p=Math.min(1,t/0.4); var el=document.getElementById('card'); el.style.opacity=p; el.style.transform='translateY('+((1-p)*30)+'px)'; }
frame(0);
<\/script>
</body>
</html>`
    }
  } else {
    const tpl = templateById.value[tplId]
    if (tpl) {
      studioForm.category = tpl.category
      studioForm.width = tpl.default_width
      studioForm.height = tpl.default_height
      studioForm.duration = tpl.default_duration
      studioForm.transparent_bg = tpl.default_transparent
      studioForm.params = buildTemplateDefaults(tplId)
      if (studioMode.value === 'create' && !studioForm.name.trim()) {
        studioForm.name = `${tpl.name} · 自定义`
      }
    }
  }
  refreshStudioPreview()
}

const openCreateStudio = () => {
  studioMode.value = 'create'
  const firstTpl = motionTemplates.value[0]
  const tplId = firstTpl ? firstTpl.id : 'ruler-progress'
  studioForm.id = ''
  studioForm.template_id = tplId
  studioForm.name = firstTpl ? `${firstTpl.name} · 副本` : '新建动画素材'
  studioForm.category = firstTpl ? firstTpl.category : 'data'
  studioForm.description = firstTpl ? firstTpl.description : ''
  studioForm.width = firstTpl ? firstTpl.default_width : 1080
  studioForm.height = firstTpl ? firstTpl.default_height : 1920
  studioForm.duration = firstTpl ? firstTpl.default_duration : 4.5
  studioForm.transparent_bg = true
  studioForm.params = buildTemplateDefaults(tplId)
  studioForm.custom_html = ''
  studioTagsText.value = 'vibe-motion, 口播'
  studioPlaying.value = true
  studioTime.value = 0
  studioVisible.value = true
  refreshStudioPreview()
}

const openEditStudio = (asset) => {
  studioMode.value = 'edit'
  studioForm.id = asset.id
  studioForm.name = asset.name
  studioForm.template_id = asset.template_id
  studioForm.category = asset.category
  studioForm.description = asset.description || ''
  studioForm.width = asset.width || 1080
  studioForm.height = asset.height || 1920
  studioForm.duration = Number(asset.duration) || 4.5
  studioForm.transparent_bg = Boolean(asset.transparent_bg)
  studioForm.params = { ...buildTemplateDefaults(asset.template_id), ...(asset.params || {}) }
  studioForm.custom_html = asset.custom_html || ''
  studioTagsText.value = (asset.tags || []).join(', ')
  studioPlaying.value = true
  studioTime.value = 0
  studioVisible.value = true
  refreshStudioPreview()
}

const setCanvasSize = (w, h) => {
  studioForm.width = w
  studioForm.height = h
  schedulePreview()
}

const refreshStudioPreview = async () => {
  studioPreviewLoading.value = true
  try {
    const res = await motionApi.renderPreview({
      template_id: studioForm.template_id,
      width: studioForm.width,
      height: studioForm.height,
      duration: studioForm.duration,
      transparent_bg: studioForm.transparent_bg,
      params: studioForm.params,
      custom_html: studioForm.custom_html,
      preview_autoplay: true
    })
    if (res.code === 200 && res.data?.html) {
      studioPreviewHtml.value = res.data.html
      studioPlaying.value = true
      studioTime.value = 0
    }
  } catch (error) {
    console.error('渲染预览失败:', error)
  } finally {
    studioPreviewLoading.value = false
  }
}

const schedulePreview = () => {
  if (previewDebounceTimer) clearTimeout(previewDebounceTimer)
  previewDebounceTimer = setTimeout(() => {
    refreshStudioPreview()
  }, 180)
}

const postToStudioIframe = (msg) => {
  const win = studioIframeRef.value?.contentWindow
  if (win) {
    win.postMessage(msg, '*')
  }
}

const toggleStudioPlay = () => {
  studioPlaying.value = !studioPlaying.value
  if (studioPlaying.value) {
    postToStudioIframe({ type: 'motion:play', t: studioTime.value })
  } else {
    postToStudioIframe({ type: 'motion:pause' })
  }
}

const handleStudioScrub = (val) => {
  studioPlaying.value = false
  postToStudioIframe({ type: 'motion:seek', t: Number(val) || 0 })
}

const parseTagsInput = (raw) => {
  return String(raw || '')
    .split(/[,，\s]+/)
    .map((item) => item.trim())
    .filter(Boolean)
}

const saveStudioAsset = async (saveAsCopy = false) => {
  if (!studioForm.name.trim()) {
    ElMessage.warning('请填写动画素材名称')
    return
  }
  studioSaving.value = true
  try {
    const payload = {
      name: saveAsCopy ? `${studioForm.name.trim()}（副本）` : studioForm.name.trim(),
      template_id: studioForm.template_id,
      category: studioForm.category,
      description: studioForm.description.trim(),
      tags: parseTagsInput(studioTagsText.value),
      width: studioForm.width,
      height: studioForm.height,
      duration: studioForm.duration,
      transparent_bg: studioForm.transparent_bg,
      params: { ...studioForm.params },
      custom_html: studioForm.custom_html
    }
    const isCreate = studioMode.value === 'create' || saveAsCopy
    const res = isCreate
      ? await motionApi.createAsset(payload)
      : await motionApi.updateAsset(studioForm.id, payload)
    if (res.code === 200) {
      ElMessage.success(isCreate ? '已保存到动画素材库' : '动画素材已更新')
      studioVisible.value = false
      await loadMotionLibrary()
    }
  } catch (error) {
    console.error('保存动画素材失败:', error)
  } finally {
    studioSaving.value = false
  }
}

const downloadMotionHtml = async (asset) => {
  try {
    const res = await motionApi.getAssetHtmlJson(asset.id, false)
    if (res.code === 200 && res.data?.html) {
      const blob = new Blob([res.data.html], { type: 'text/html;charset=utf-8' })
      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')
      link.href = url
      link.download = `${asset.id}.html`
      document.body.appendChild(link)
      link.click()
      document.body.removeChild(link)
      URL.revokeObjectURL(url)
      ElMessage.success(`已下载 ${asset.id}.html`)
    }
  } catch (error) {
    console.error('下载动画 HTML 失败:', error)
  }
}

const handleDeleteMotion = (asset) => {
  ElMessageBox.confirm(`确定删除动画素材「${asset.name}」吗？`, '删除确认', {
    confirmButtonText: '确定删除',
    cancelButtonText: '取消',
    type: 'warning'
  })
    .then(async () => {
      try {
        const res = await motionApi.deleteAsset(asset.id)
        if (res.code === 200) {
          ElMessage.success('已删除动画素材')
          await loadMotionLibrary()
        }
      } catch (error) {
        console.error('删除动画素材失败:', error)
      }
    })
    .catch(() => {})
}

const openExportDialog = async (asset) => {
  exportTargetAsset.value = asset
  exportForm.filename = asset.id
  exportDialogVisible.value = true
  try {
    const res = await motionApi.listRecentOpenFilmProjects(12)
    if (res.code === 200) {
      recentOpenFilmProjects.value = (res.data?.items || []).filter((item) => item.exists)
      if (!exportForm.film_dir && recentOpenFilmProjects.value.length > 0) {
        exportForm.film_dir = recentOpenFilmProjects.value[0].path
      }
    }
  } catch (error) {
    console.error('读取最近 OpenFilm 工程失败:', error)
  }
}

const submitExportOpenFilm = async () => {
  if (!exportTargetAsset.value) return
  if (!exportForm.film_dir.trim()) {
    ElMessage.warning('请选择或填写目标 OpenFilm 工程目录')
    return
  }
  exporting.value = true
  try {
    const res = await motionApi.exportToOpenFilm(exportTargetAsset.value.id, {
      film_dir: exportForm.film_dir.trim(),
      filename: exportForm.filename.trim() || undefined
    })
    if (res.code === 200) {
      const rel = res.data?.relative_path || 'pages/'
      ElMessage.success(`已导出到 OpenFilm 工程：${rel}`)
      exportDialogVisible.value = false
      await loadMotionLibrary()
    }
  } catch (error) {
    console.error('导出到 OpenFilm 失败:', error)
  } finally {
    exporting.value = false
  }
}

// ==================== 原有媒体文件管理状态与逻辑 ====================
const searchKeyword = ref('')
const isRefreshing = ref(false)
const isUploading = ref(false)
const uploadDialogVisible = ref(false)
const previewDialogVisible = ref(false)
const currentMaterial = ref(null)
const fileList = ref([])
const customFilename = ref('')

const switchToFilesTab = () => {
  activeTab.value = 'files'
  if (appStore.materials.length === 0) {
    fetchMaterials()
  }
}

const fetchMaterials = async () => {
  isRefreshing.value = true
  try {
    const response = await materialApi.getAllMaterials()
    if (response.code === 200) {
      appStore.setMaterials(response.data)
    } else {
      ElMessage.error('获取素材列表失败')
    }
  } catch (error) {
    console.error('获取素材列表出错:', error)
    ElMessage.error('获取素材列表失败')
  } finally {
    isRefreshing.value = false
  }
}

const filteredMaterials = computed(() => {
  if (!searchKeyword.value) return appStore.materials
  const keyword = searchKeyword.value.toLowerCase()
  return appStore.materials.filter((material) =>
    material.filename.toLowerCase().includes(keyword)
  )
})

const handleSearch = () => {}

const handleUploadMaterial = () => {
  fileList.value = []
  customFilename.value = ''
  uploadDialogVisible.value = true
}

const handleUploadDialogClose = () => {
  fileList.value = []
  customFilename.value = ''
}

const handleFileChange = (file) => {
  if (file.raw) {
    fileList.value = [file]
  }
}

const submitUpload = async () => {
  if (fileList.value.length === 0) {
    ElMessage.warning('请选择要上传的文件')
    return
  }
  const fileObj = fileList.value[0]
  if (!fileObj || !fileObj.raw) {
    ElMessage.warning('文件对象无效，请重新选择文件')
    return
  }
  isUploading.value = true
  try {
    const formData = new FormData()
    formData.append('file', fileObj.raw)
    if (customFilename.value.trim()) {
      formData.append('filename', customFilename.value.trim())
    }
    const response = await materialApi.uploadMaterial(formData)
    if (response.code === 200) {
      ElMessage.success('上传成功')
      uploadDialogVisible.value = false
      await fetchMaterials()
    } else {
      ElMessage.error(response.msg || '上传失败')
    }
  } catch (error) {
    console.error('上传素材出错:', error)
    ElMessage.error('上传失败: ' + (error.message || '未知错误'))
  } finally {
    isUploading.value = false
  }
}

const handlePreview = async (material) => {
  currentMaterial.value = null
  previewDialogVisible.value = true
  try {
    await new Promise((resolve) => setTimeout(resolve, 80))
    currentMaterial.value = material
  } catch (error) {
    console.error('预览素材出错:', error)
    ElMessage.error('预览加载失败')
    previewDialogVisible.value = false
  }
}

const handleDelete = (material) => {
  ElMessageBox.confirm(`确定要删除素材 ${material.filename} 吗？`, '警告', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  })
    .then(async () => {
      try {
        const response = await materialApi.deleteMaterial(material.id)
        if (response.code === 200) {
          appStore.removeMaterial(material.id)
          ElMessage.success('删除成功')
        } else {
          ElMessage.error(response.msg || '删除失败')
        }
      } catch (error) {
        console.error('删除素材出错:', error)
        ElMessage.error('删除失败')
      }
    })
    .catch(() => {})
}

const getPreviewUrl = (filePath) => {
  const filename = filePath.split('/').pop()
  return materialApi.getMaterialPreviewUrl(filename)
}

const downloadFile = (material) => {
  const url = materialApi.downloadMaterial(material.file_path)
  window.open(url, '_blank')
}

const isVideoFile = (filename) => {
  const videoExtensions = ['.mp4', '.avi', '.mov', '.wmv', '.flv', '.mkv']
  return videoExtensions.some((ext) => filename.toLowerCase().endsWith(ext))
}

const isImageFile = (filename) => {
  const imageExtensions = ['.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp']
  return imageExtensions.some((ext) => filename.toLowerCase().endsWith(ext))
}

onMounted(() => {
  loadMotionLibrary()
  if (appStore.materials.length === 0) {
    fetchMaterials()
  }
})

onBeforeUnmount(() => {
  if (previewDebounceTimer) clearTimeout(previewDebounceTimer)
})
</script>

<style lang="scss" scoped>
@use '@/styles/variables.scss' as *;

@keyframes rotate {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

.material-management {
  display: flex;
  flex-direction: column;
  gap: 18px;
}

.page-header-bar {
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
      font-size: 22px;
      font-weight: 700;
      color: #0f172a;
      margin: 0;
    }

    .vibe-badge {
      font-size: 11px;
      font-weight: 700;
      letter-spacing: 0.04em;
      padding: 3px 10px;
      border-radius: 999px;
      background: rgba(255, 90, 79, 0.1);
      color: #ff5a4f;
      border: 1px solid rgba(255, 90, 79, 0.25);
    }

    .subtitle {
      margin: 6px 0 0;
      font-size: 13px;
      color: #64748b;
    }
  }
}

.tab-switcher {
  display: inline-flex;
  gap: 6px;
  padding: 4px;
  background: #f1f5f9;
  border-radius: 12px;
  border: 1px solid #e2e8f0;

  .tab-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 8px 14px;
    border-radius: 9px;
    border: none;
    background: transparent;
    color: #475569;
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.18s ease;

    .tab-count {
      font-size: 11px;
      padding: 1px 7px;
      border-radius: 999px;
      background: rgba(100, 116, 139, 0.14);
      color: #475569;
    }

    &.active {
      background: #ffffff;
      color: #0f172a;
      box-shadow: 0 2px 8px rgba(15, 23, 42, 0.08);

      .tab-count {
        background: rgba(255, 90, 79, 0.14);
        color: #ff5a4f;
      }
    }
  }
}

.coral-btn {
  --el-button-bg-color: #ff5a4f;
  --el-button-border-color: #ff5a4f;
  --el-button-hover-bg-color: #ff6e64;
  --el-button-hover-border-color: #ff6e64;
  --el-button-active-bg-color: #e8483d;
  --el-button-active-border-color: #e8483d;
}

/* ---------- 动画素材库 ---------- */
.motion-section {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.motion-toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 14px;
  flex-wrap: wrap;
  padding: 14px 18px;
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 14px;

  .category-chips {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
  }

  .cat-chip {
    padding: 6px 12px;
    border-radius: 999px;
    border: 1px solid #e2e8f0;
    background: #f8fafc;
    color: #475569;
    font-size: 12px;
    font-weight: 600;
    cursor: pointer;
    transition: all 0.16s ease;

    &:hover {
      border-color: #cbd5e1;
      color: #0f172a;
    }

    &.active {
      background: #ff5a4f;
      border-color: #ff5a4f;
      color: #ffffff;
      box-shadow: 0 4px 12px rgba(255, 90, 79, 0.28);
    }
  }

  .toolbar-actions {
    display: flex;
    align-items: center;
    gap: 10px;
    flex-wrap: wrap;

    .motion-search-input {
      width: 240px;
    }
  }
}

.motion-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(340px, 1fr));
  gap: 18px;
}

.motion-card {
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition: transform 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;

  &:hover {
    transform: translateY(-2px);
    border-color: #d2deee;
    box-shadow: 0 12px 28px rgba(15, 23, 42, 0.08);

    .stage-hover-cta {
      opacity: 1;
    }
  }
}

.card-stage {
  position: relative;
  height: 244px;
  background:
    radial-gradient(circle at 50% 35%, rgba(56, 189, 248, 0.1), transparent 60%),
    linear-gradient(145deg, #0b101d 0%, #111827 100%);
  cursor: pointer;
  overflow: hidden;

  .stage-viewport {
    position: absolute;
    inset: 0;
    pointer-events: none;
  }

  .stage-iframe {
    position: absolute;
    left: 50%;
    top: 50%;
    border: none;
    transform-origin: center center;
    pointer-events: none;
    background: transparent;
  }

  .stage-overlay-top {
    position: absolute;
    top: 10px;
    left: 10px;
    right: 10px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    pointer-events: none;
  }

  .meta-pill {
    font-size: 11px;
    font-weight: 600;
    padding: 3px 9px;
    border-radius: 999px;
    backdrop-filter: blur(8px);

    &.dark {
      background: rgba(15, 23, 42, 0.72);
      color: #e2e8f0;
      border: 1px solid rgba(255, 255, 255, 0.14);
    }

    &.coral {
      background: rgba(255, 90, 79, 0.9);
      color: #ffffff;
    }
  }

  .stage-hover-cta {
    position: absolute;
    inset: 0;
    background: rgba(15, 23, 42, 0.36);
    display: flex;
    align-items: center;
    justify-content: center;
    opacity: 0;
    transition: opacity 0.18s ease;

    span {
      padding: 7px 16px;
      border-radius: 999px;
      background: rgba(255, 255, 255, 0.94);
      color: #0f172a;
      font-size: 12px;
      font-weight: 700;
      box-shadow: 0 8px 20px rgba(0, 0, 0, 0.25);
    }
  }
}

.card-body {
  padding: 15px 16px 16px;
  display: flex;
  flex-direction: column;
  gap: 9px;
  flex: 1;

  .card-title-row {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    gap: 8px;
  }

  .card-title {
    margin: 0;
    font-size: 15px;
    font-weight: 700;
    color: #0f172a;
    line-height: 1.35;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .cat-badge {
    flex-shrink: 0;
    font-size: 11px;
    font-weight: 600;
    padding: 2px 8px;
    border-radius: 6px;
    background: #f1f5f9;
    color: #475569;
  }

  .card-desc {
    margin: 0;
    font-size: 12.5px;
    line-height: 1.5;
    color: #64748b;
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
    min-height: 36px;
  }

  .card-tags {
    display: flex;
    flex-wrap: wrap;
    gap: 6px;
    margin-top: 2px;

    .tpl-tag {
      font-size: 11px;
      padding: 2px 8px;
      border-radius: 6px;
      background: rgba(255, 90, 79, 0.08);
      color: #e0483d;
      font-weight: 600;
    }

    .soft-tag {
      font-size: 11px;
      padding: 2px 7px;
      border-radius: 6px;
      background: #f8fafc;
      color: #64748b;
      border: 1px solid #e2e8f0;
    }
  }

  .card-actions {
    margin-top: auto;
    padding-top: 10px;
    border-top: 1px solid #f1f5f9;
    display: flex;
    align-items: center;
    gap: 6px;
  }
}

.empty-panel {
  background: #ffffff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  padding: 40px 20px;
}

/* ---------- 调参工作台弹窗 ---------- */
.studio-layout {
  display: grid;
  grid-template-columns: 468px 1fr;
  gap: 22px;
  padding: 0 20px;
}

.studio-stage-col {
  display: flex;
  flex-direction: column;
  gap: 10px;

  .stage-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 8px;

    .stage-dim-label {
      font-size: 12px;
      font-weight: 600;
      color: #64748b;
      font-variant-numeric: tabular-nums;
    }

    .backdrop-switch {
      display: inline-flex;
      gap: 4px;
      background: #f1f5f9;
      padding: 3px;
      border-radius: 8px;

      .bg-chip {
        border: none;
        background: transparent;
        padding: 4px 8px;
        border-radius: 6px;
        font-size: 11px;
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

  .studio-canvas-frame {
    position: relative;
    height: 520px;
    border-radius: 16px;
    overflow: hidden;
    border: 1px solid #dbe4f0;

    &.bg-dark {
      background: linear-gradient(155deg, #090d16 0%, #141c2c 100%);
    }

    &.bg-checker {
      background-color: #1e293b;
      background-image:
        linear-gradient(45deg, #334155 25%, transparent 25%),
        linear-gradient(-45deg, #334155 25%, transparent 25%),
        linear-gradient(45deg, transparent 75%, #334155 75%),
        linear-gradient(-45deg, transparent 75%, #334155 75%);
      background-size: 20px 20px;
      background-position: 0 0, 0 10px, 10px -10px, -10px 0;
    }

    &.bg-light {
      background: #f8fafc;
    }

    .studio-iframe {
      position: absolute;
      left: 50%;
      top: 50%;
      border: none;
      transform-origin: center center;
      pointer-events: none;
      background: transparent;
    }
  }

  .transport-bar {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 8px 12px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 12px;

    .transport-slider {
      flex: 1;
    }

    .timecode {
      font-size: 12px;
      font-weight: 600;
      color: #475569;
      font-variant-numeric: tabular-nums;
      min-width: 92px;
      text-align: right;
    }
  }
}

.studio-inspector-col {
  max-height: 600px;
  overflow-y: auto;
  padding-right: 6px;

  .form-row-2 {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
  }

  .spec-row {
    display: flex;
    align-items: flex-end;
    gap: 14px;
    flex-wrap: wrap;

    .ratio-chips {
      display: flex;
      gap: 6px;

      .ratio-chip {
        padding: 6px 10px;
        border-radius: 8px;
        border: 1px solid #dbe4f0;
        background: #f8fafc;
        color: #475569;
        font-size: 12px;
        font-weight: 600;
        cursor: pointer;

        &.active {
          border-color: #ff5a4f;
          background: rgba(255, 90, 79, 0.1);
          color: #e0483d;
        }
      }
    }
  }

  .inspector-divider {
    margin: 10px 0 14px;
    padding-bottom: 8px;
    border-bottom: 1px solid #e2e8f0;
    font-size: 12px;
    font-weight: 700;
    color: #334155;
    letter-spacing: 0.02em;
  }

  .params-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 0 12px;

    .span-2 {
      grid-column: span 2;
    }

    .color-field {
      display: flex;
      align-items: center;
      gap: 8px;
      width: 100%;
    }
  }

  .code-textarea :deep(textarea) {
    font-family: 'SF Mono', Menlo, Monaco, Consolas, monospace;
    font-size: 12px;
    line-height: 1.5;
  }

  .code-actions {
    margin-top: 8px;
  }
}

.studio-footer {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 0 20px;

  .footer-right {
    display: flex;
    gap: 10px;
  }
}

/* ---------- 导出到 OpenFilm 弹窗 ---------- */
.export-body {
  padding: 0 20px;

  .export-summary {
    display: flex;
    flex-direction: column;
    gap: 4px;
    padding: 12px 14px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    margin-bottom: 16px;

    strong {
      font-size: 14px;
      color: #0f172a;
    }

    span {
      font-size: 12px;
      color: #64748b;
    }

    code {
      padding: 1px 5px;
      border-radius: 4px;
      background: #e2e8f0;
      color: #0f172a;
    }
  }

  .recent-project-list {
    display: flex;
    flex-direction: column;
    gap: 8px;
    width: 100%;
    max-height: 190px;
    overflow-y: auto;
  }

  .recent-project-item {
    text-align: left;
    padding: 10px 12px;
    border-radius: 10px;
    border: 1px solid #e2e8f0;
    background: #ffffff;
    cursor: pointer;
    transition: all 0.15s ease;

    &:hover {
      border-color: #cbd5e1;
      background: #f8fafc;
    }

    &.active {
      border-color: #ff5a4f;
      background: rgba(255, 90, 79, 0.06);
    }

    .proj-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 8px;
    }

    .proj-name {
      font-size: 13px;
      font-weight: 700;
      color: #0f172a;
    }

    .proj-badge {
      font-size: 10.5px;
      padding: 1px 7px;
      border-radius: 999px;
      background: rgba(16, 185, 129, 0.12);
      color: #059669;
      font-weight: 600;
    }

    .proj-path {
      margin-top: 3px;
      font-size: 11.5px;
      color: #64748b;
      word-break: break-all;
    }
  }
}

/* ---------- 原有媒体文件列表 ---------- */
.material-list-container {
  background-color: #fff;
  border: 1px solid #e6ecf5;
  border-radius: 16px;
  box-shadow: 0 4px 18px rgba(15, 23, 42, 0.04);
  padding: 20px;

  .material-search {
    display: flex;
    justify-content: space-between;
    align-items: center;
    margin-bottom: 18px;
    gap: 12px;
    flex-wrap: wrap;

    .el-input {
      width: 300px;
    }

    .action-buttons {
      display: flex;
      gap: 10px;

      .is-loading {
        animation: rotate 1s linear infinite;
      }
    }
  }

  .empty-data {
    padding: 40px 0;
  }
}

.stage-empty {
  height: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  font-size: 13px;
}

.preview-container {
  display: flex;
  justify-content: center;
  align-items: center;
  flex-direction: column;
  padding: 0 20px;

  .file-info {
    text-align: center;
    margin-top: 20px;
  }
}

.upload-form {
  padding: 0 20px;

  .upload-demo {
    width: 100%;
  }
}

.dialog-footer {
  padding: 0 20px;
  display: flex;
  justify-content: flex-end;
  gap: 10px;
}

:deep(.el-dialog__body) {
  padding: 16px 0;
}

:deep(.el-dialog__header) {
  padding-left: 20px;
  padding-right: 20px;
  margin-right: 0;
}

:deep(.el-dialog__footer) {
  padding-top: 10px;
  padding-bottom: 16px;
}

@media (max-width: 960px) {
  .studio-layout {
    grid-template-columns: 1fr;
  }

  .studio-stage-col .studio-canvas-frame {
    height: 360px;
  }
}
</style>
