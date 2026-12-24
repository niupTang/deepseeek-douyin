<template>
  <el-dialog
    :model-value="modelValue"
    width="820px"
    top="6vh"
    destroy-on-close
    class="douyin-player-dialog"
    :title="video?.title ? '原作品预览' : '视频播放'"
    @update:model-value="emit('update:modelValue', $event)"
  >
    <div v-if="video" class="player-layout">
      <!-- 左侧 9:16 播放舞台 -->
      <div class="player-stage">
        <video
          v-if="streamFullUrl && !loading"
          ref="videoRef"
          :key="streamFullUrl"
          :src="streamFullUrl"
          :poster="video.cover_url || ''"
          controls
          autoplay
          playsinline
          class="native-video"
        />

        <div v-else class="stage-overlay">
          <img v-if="video.cover_url" :src="video.cover_url" class="stage-poster-bg" alt="" />
          <div class="stage-scrim">
            <template v-if="loading">
              <div class="spinner-ring" />
              <strong>正在解析并缓存原视频…</strong>
              <span>首次加载约需 3–8 秒，缓存后再次打开秒播</span>
            </template>
            <template v-else-if="errorMsg">
              <el-icon class="err-icon"><WarningFilled /></el-icon>
              <strong>工作台内加载失败</strong>
              <span class="err-detail">{{ errorMsg }}</span>
              <div class="err-actions">
                <el-button size="small" type="primary" class="coral-btn" @click="loadMedia">
                  重试加载
                </el-button>
                <el-button size="small" @click="openExternal">
                  在外部窗口打开
                </el-button>
              </div>
            </template>
          </div>
        </div>
      </div>

      <!-- 右侧信息与操作栏 -->
      <div class="player-sidebar">
        <div class="meta-badges">
          <span v-if="authorName" class="author-pill">@{{ authorName }}</span>
          <span v-if="video.like_count" class="like-pill">♥ {{ video.like_count }}</span>
          <span v-if="mediaInfo" class="cache-pill" :class="{ hit: mediaInfo.cached }">
            {{ mediaInfo.cached ? '本地已缓存 · 秒播' : '已缓存到本地' }}
            <template v-if="mediaInfo.sizeBytes"> · {{ formatMB(mediaInfo.sizeBytes) }}</template>
          </span>
        </div>

        <h3 class="video-title">{{ video.title || '无标题作品' }}</h3>

        <div class="meta-hint">
          支持原生进度拖拽、倍速播放与画中画；所有缓存视频均存放在本地工作目录，无需跳出工作台即可复盘拉片。
        </div>

        <div class="sidebar-actions">
          <el-button
            v-if="showAnalyze"
            type="primary"
            class="coral-btn full-btn"
            @click="handleAnalyzeClick"
          >
            <el-icon><MagicStick /></el-icon>
            <span>深度拆解这条作品</span>
          </el-button>

          <el-button
            v-if="streamFullUrl"
            class="full-btn"
            @click="downloadVideo"
          >
            <el-icon><Download /></el-icon>
            <span>下载 MP4 到本地</span>
          </el-button>

          <el-button class="full-btn" text @click="openExternal">
            <el-icon><TopRight /></el-icon>
            <span>打开抖音原页（查看评论区）</span>
          </el-button>
        </div>
      </div>
    </div>
  </el-dialog>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { Download, TopRight, MagicStick, WarningFilled } from '@element-plus/icons-vue'
import { benchmarkApi } from '@/api/benchmark'
import { useDouyinPreview } from '@/composables/useDouyinPreview'

const props = defineProps({
  modelValue: { type: Boolean, default: false },
  video: { type: Object, default: null },
  authorName: { type: String, default: '' },
  showAnalyze: { type: Boolean, default: true }
})

const emit = defineEmits(['update:modelValue', 'analyze'])

const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:5409').replace(/\/$/, '')
const { openDouyinPreview } = useDouyinPreview()

const loading = ref(false)
const errorMsg = ref('')
const mediaInfo = ref(null)
const videoRef = ref(null)

const streamFullUrl = computed(() => {
  const path = mediaInfo.value?.streamUrl
  if (!path) return ''
  return path.startsWith('http') ? path : `${apiBaseUrl}${path}`
})

const formatMB = (bytes) => `${((Number(bytes) || 0) / (1024 * 1024)).toFixed(1)} MB`

const loadMedia = async () => {
  if (!props.video) return
  loading.value = true
  errorMsg.value = ''
  mediaInfo.value = null
  try {
    const res = await benchmarkApi.resolveDouyinVideoMedia({
      videoId: props.video.id,
      videoUrl: props.video.video_url
    })
    if (res.code === 200 && res.data?.streamUrl) {
      mediaInfo.value = res.data
    } else {
      errorMsg.value = res.msg || '未能解析到可播放的视频流'
    }
  } catch (error) {
    errorMsg.value = error?.response?.data?.msg || error?.message || '解析视频失败，请检查抖音登录会话'
  } finally {
    loading.value = false
  }
}

watch(
  () => [props.modelValue, props.video?.id, props.video?.video_url],
  ([open]) => {
    if (open && props.video) {
      loadMedia()
    } else if (!open) {
      mediaInfo.value = null
      errorMsg.value = ''
    }
  },
  { immediate: true }
)

const downloadVideo = () => {
  if (!streamFullUrl.value) return
  const link = document.createElement('a')
  link.href = `${streamFullUrl.value}?download=1`
  link.download = mediaInfo.value?.filename || 'douyin_video.mp4'
  document.body.appendChild(link)
  link.click()
  document.body.removeChild(link)
}

const openExternal = () => {
  if (props.video?.video_url) {
    openDouyinPreview(props.video.video_url)
  }
}

const handleAnalyzeClick = () => {
  emit('update:modelValue', false)
  emit('analyze', props.video)
}
</script>

<style lang="scss" scoped>
.coral-btn {
  --el-button-bg-color: #ff5a4f;
  --el-button-border-color: #ff5a4f;
  --el-button-hover-bg-color: #ff6e64;
  --el-button-hover-border-color: #ff6e64;
  --el-button-active-bg-color: #e8483d;
  --el-button-active-border-color: #e8483d;
}

.player-layout {
  display: grid;
  grid-template-columns: 340px minmax(0, 1fr);
  gap: 22px;
  align-items: stretch;
}

.player-stage {
  position: relative;
  height: 560px;
  border-radius: 18px;
  overflow: hidden;
  background: #080b12;
  border: 1px solid #1e293b;
  box-shadow: 0 20px 44px rgba(15, 23, 42, 0.22);

  .native-video {
    width: 100%;
    height: 100%;
    object-fit: contain;
    background: #000;
  }

  .stage-overlay {
    position: relative;
    width: 100%;
    height: 100%;
  }

  .stage-poster-bg {
    width: 100%;
    height: 100%;
    object-fit: cover;
    filter: blur(12px) brightness(0.45);
    transform: scale(1.08);
  }

  .stage-scrim {
    position: absolute;
    inset: 0;
    padding: 24px;
    display: flex;
    flex-direction: column;
    align-items: center;
    justify-content: center;
    text-align: center;
    gap: 10px;
    color: #f8fafc;

    strong {
      font-size: 15px;
    }

    span {
      font-size: 12.5px;
      color: #cbd5e1;
      line-height: 1.5;
    }
  }

  .spinner-ring {
    width: 40px;
    height: 40px;
    border-radius: 50%;
    border: 3px solid rgba(255, 255, 255, 0.2);
    border-top-color: #ff5a4f;
    animation: spin 0.85s linear infinite;
  }

  .err-icon {
    font-size: 34px;
    color: #f59e0b;
  }

  .err-detail {
    max-height: 80px;
    overflow-y: auto;
    word-break: break-word;
  }

  .err-actions {
    margin-top: 8px;
    display: flex;
    gap: 8px;
  }
}

.player-sidebar {
  display: flex;
  flex-direction: column;
  gap: 14px;
  padding: 6px 2px;

  .meta-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 7px;
  }

  .author-pill {
    font-size: 12px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 999px;
    background: #0f172a;
    color: #ffffff;
  }

  .like-pill {
    font-size: 12px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 999px;
    background: rgba(255, 90, 79, 0.1);
    color: #ff5a4f;
  }

  .cache-pill {
    font-size: 11.5px;
    font-weight: 600;
    padding: 3px 10px;
    border-radius: 999px;
    background: #f1f5f9;
    color: #475569;

    &.hit {
      background: rgba(16, 185, 129, 0.12);
      color: #059669;
    }
  }

  .video-title {
    margin: 0;
    font-size: 16px;
    font-weight: 700;
    line-height: 1.55;
    color: #0f172a;
    word-break: break-word;
  }

  .meta-hint {
    padding: 12px 14px;
    border-radius: 12px;
    background: #f8fafc;
    border: 1px solid #e6ecf5;
    font-size: 12.5px;
    line-height: 1.65;
    color: #64748b;
  }

  .sidebar-actions {
    margin-top: auto;
    display: flex;
    flex-direction: column;
    gap: 9px;

    .full-btn {
      width: 100%;
      margin-left: 0;
    }
  }
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

@media (max-width: 780px) {
  .player-layout {
    grid-template-columns: 1fr;
  }

  .player-stage {
    height: 400px;
  }
}
</style>
