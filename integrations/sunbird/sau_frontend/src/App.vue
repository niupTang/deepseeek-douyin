<template>
  <router-view v-if="isLoginPage" />
  <div v-else class="app-shell">
    <header class="app-header">
      <div class="header-top">
        <button type="button" class="brand" @click="router.push('/')">
          <span class="brand-mark">↗</span>
          <span class="brand-copy">
            <strong>Sunbird OS</strong>
            <small>本地内容运营工作台</small>
          </span>
        </button>

        <div class="header-motto">
          <span class="motto-dot"></span>
          <span>本周重点：把每条内容变成下一条的证据</span>
        </div>

        <div class="topbar-actions">
          <el-button class="sync-button" text :icon="Refresh" :loading="syncingData" @click="syncData">
            同步数据
          </el-button>
          <el-button class="new-button" type="primary" size="small" :icon="Plus" @click="router.push('/own-content-review')">
            新建复盘
          </el-button>
          <el-dropdown trigger="click" @command="handleUserCommand">
            <button type="button" class="profile">
              <span class="profile-avatar"><el-icon><User /></el-icon></span>
              <span class="profile-name">{{ displayUserName }}</span>
              <el-icon class="profile-caret"><ArrowDown /></el-icon>
            </button>
            <template #dropdown>
              <el-dropdown-menu>
                <el-dropdown-item command="accounts">账号管理</el-dropdown-item>
                <el-dropdown-item command="logout" divided>解绑当前设备</el-dropdown-item>
              </el-dropdown-menu>
            </template>
          </el-dropdown>
        </div>
      </div>

      <nav ref="tabsNavRef" class="top-tabs" aria-label="主导航">
        <button
          v-for="item in navItems"
          :key="item.path"
          type="button"
          class="top-tab"
          :class="{ 'is-active': activeMenu === item.path }"
          :data-path="item.path"
          @click="router.push(item.path)"
        >
          <el-icon class="tab-icon"><component :is="item.icon" /></el-icon>
          <span class="tab-label">{{ item.label }}</span>
        </button>
      </nav>
    </header>

    <main class="app-main">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { computed, nextTick, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { useUserStore } from '@/stores'
import { ownContentApi } from '@/api/ownContent'
import { useDownloadDirectory } from '@/composables/useDownloadDirectory'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Aim,
  ArrowDown,
  DataAnalysis,
  Film,
  Picture,
  PieChart,
  Plus,
  Refresh,
  Search,
  TrendCharts,
  Upload,
  User,
} from '@element-plus/icons-vue'

const route = useRoute()
const router = useRouter()
const userStore = useUserStore()
const syncingData = ref(false)
const tabsNavRef = ref(null)
const { ensureDownloadDirectory } = useDownloadDirectory()

const navItems = [
  { path: '/', label: '增长总览', icon: DataAnalysis },
  { path: '/benchmark-management', label: '对标', icon: Aim },
  { path: '/benchmark-search', label: '抖音搜索', icon: Search },
  { path: '/idea-radar', label: '爆款拆解', icon: DataAnalysis },
  { path: '/own-content-review', label: '作品复盘', icon: TrendCharts },
  { path: '/account-diagnosis', label: '账号诊断', icon: Aim },
  { path: '/material-management', label: '素材资产', icon: Picture },
  { path: '/video-projects', label: '剪辑成片', icon: Film },
  { path: '/publish-center', label: '发布中心', icon: Upload },
  { path: '/account-management', label: '账号管理', icon: User },
  { path: '/data', label: '数据中心', icon: PieChart },
]

const activeMenu = computed(() => route.path)
const isLoginPage = computed(() => route.path === '/login')
const displayUserName = computed(() => userStore.user?.name || userStore.user?.username || '用户')

watch(
  () => route.path,
  async (path) => {
    await nextTick()
    const nav = tabsNavRef.value
    if (!nav) return
    const activeEl = nav.querySelector(`.top-tab[data-path="${path}"]`)
    if (activeEl && typeof activeEl.scrollIntoView === 'function') {
      activeEl.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' })
    }
  },
  { immediate: true }
)

const handleUserCommand = (command) => {
  if (command === 'accounts') {
    router.push('/account-management')
  } else if (command === 'logout') {
    logout()
  }
}

const syncData = async () => {
  if (syncingData.value) return
  syncingData.value = true
  try {
    window.dispatchEvent(new CustomEvent('sunbird:sync-data'))
    const res = await ownContentApi.listDouyinAccounts()
    const activeAccounts = (res?.data || []).filter((item) => Number(item.status) === 1)
    if (!activeAccounts.length) {
      ElMessage.info('已刷新当前页面；如需同步抖音作品数据，请先在「账号管理」绑定有效抖音账号')
      return
    }
    if (!(await ensureDownloadDirectory())) return
    let started = 0
    let running = 0
    for (const acc of activeAccounts) {
      try {
        await ownContentApi.runExport(acc.id)
        started += 1
      } catch (err) {
        const status = err?.response?.status
        const msg = err?.response?.data?.msg || err?.message || ''
        if (status === 409 || msg.includes('正在')) {
          running += 1
        } else {
          ElMessage.error(`同步账号「${acc.userName || acc.id}」失败：${msg || '请检查登录态'}`)
        }
      }
    }
    if (started > 0) {
      ElMessage.success(`已开始同步 ${started} 个抖音账号数据，同步完成后可在「作品复盘」查看最新指标`)
    } else if (running > 0) {
      ElMessage.info('抖音数据同步任务正在进行中，请稍候刷新')
    }
  } catch (err) {
    ElMessage.error(err?.response?.data?.msg || err?.message || '同步数据失败')
  } finally {
    syncingData.value = false
  }
}

const logout = async () => {
  try {
    await ElMessageBox.confirm('解绑后本机将退出授权，卡密可用于重新激活其他电脑。是否继续？', '解绑当前设备', { type: 'warning' })
    if (window.sunbirdDesktop?.deactivateLicense) await window.sunbirdDesktop.deactivateLicense()
    userStore.logout()
    router.replace('/login')
  } catch (error) {
    if (error !== 'cancel' && error !== 'close') ElMessage.error(error?.message || '解绑失败')
  }
}
</script>

<style lang="scss" scoped>
.app-shell {
  min-height: 100vh;
  display: flex;
  flex-direction: column;
  background:
    radial-gradient(ellipse 70% 55% at 0% 0%, #ffe4e0 0%, #fff8f7 36%, transparent 68%),
    radial-gradient(ellipse 75% 65% at 100% 100%, #dceaff 0%, #f3f7ff 42%, transparent 75%),
    linear-gradient(145deg, #ffffff 0%, #f6f9ff 100%);
}

.app-header {
  position: sticky;
  top: 0;
  z-index: 40;
  border-bottom: 1px solid #e4ebf5;
  background: rgba(255, 255, 255, 0.88);
  backdrop-filter: blur(16px);
}

.header-top {
  height: 56px;
  padding: 0 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  border-bottom: 1px solid #eef3f9;
}

.brand {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  padding: 0;
  border: 0;
  background: transparent;
  cursor: pointer;
  flex: 0 0 auto;
  text-align: left;
}

.brand-mark {
  width: 34px;
  height: 34px;
  border-radius: 11px 11px 11px 4px;
  display: grid;
  place-items: center;
  flex: 0 0 auto;
  background: linear-gradient(145deg, #ff6d59, #ef3d40);
  color: #ffffff;
  font-size: 18px;
  font-weight: 800;
  transform: rotate(-28deg);
}

.brand-copy {
  display: flex;
  align-items: baseline;
  gap: 8px;

  strong {
    color: #14171f;
    font-size: 15px;
    font-weight: 700;
    letter-spacing: -0.01em;
  }

  small {
    color: #7a8493;
    font-size: 12px;
  }
}

.header-motto {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 5px 12px;
  border: 1px solid #eceff5;
  border-radius: 999px;
  background: #f8fafc;
  color: #526177;
  font-size: 12px;
  white-space: nowrap;
}

.motto-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #ff6557;
}

.topbar-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-left: auto;
}

.sync-button {
  color: #607089;
  font-size: 13px;
}

.new-button {
  border-radius: 9px;
  background: #ff6859;
  border-color: #ff6859;
  font-weight: 600;
}

.profile {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 4px 8px 4px 10px;
  border: 0;
  border-left: 1px solid #e7edf5;
  background: transparent;
  color: #293a56;
  font-size: 13px;
  cursor: pointer;
}

.profile-avatar {
  width: 28px;
  height: 28px;
  display: grid;
  place-items: center;
  border-radius: 50%;
  background: linear-gradient(145deg, #303944, #151b28);
  color: #fff;
  font-size: 12px;
}

.profile-caret {
  color: #657792;
  font-size: 12px;
}

.top-tabs {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 8px 24px;
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: none;

  &::-webkit-scrollbar {
    display: none;
  }
}

.top-tab {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 34px;
  padding: 0 13px;
  border: 1px solid transparent;
  border-radius: 999px;
  background: transparent;
  color: #5b6b84;
  font-size: 13.5px;
  font-weight: 500;
  white-space: nowrap;
  flex: 0 0 auto;
  cursor: pointer;
  transition: background 0.18s ease, color 0.18s ease, box-shadow 0.18s ease, border-color 0.18s ease;

  &:hover {
    background: rgba(255, 104, 89, 0.08);
    color: #1f2937;
  }

  &.is-active {
    background: linear-gradient(100deg, #ff6557, #ff8470);
    color: #ffffff;
    font-weight: 600;
    box-shadow: 0 4px 12px rgba(255, 101, 87, 0.24);
  }
}

.tab-icon {
  font-size: 15px;
}

.app-main {
  flex: 1 1 auto;
  min-width: 0;
  padding: 22px 26px 28px;
  background: transparent;
}

@media (max-width: 1120px) {
  .header-motto {
    display: none;
  }
}

@media (max-width: 860px) {
  .header-top {
    padding: 0 14px;
    gap: 8px;
  }

  .brand-copy small {
    display: none;
  }

  .top-tabs {
    padding: 8px 14px;
  }

  .sync-button,
  .profile-name {
    display: none;
  }

  .app-main {
    padding: 16px 14px 24px;
  }
}
</style>
