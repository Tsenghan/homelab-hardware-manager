<template>
  <header class="global-header">
    <div class="header-left">
      <h1 class="logo">
        <Computer theme="outline" size="24" stroke="currentColor" />
        HomeLab 硬件资产
      </h1>
    </div>
    <div class="header-center">
      <GlobalSearch @select="handleSearchSelect" />
    </div>
    <div class="header-right">
      <el-tooltip :content="isDark ? '切换到浅色模式' : '切换到深色模式'" placement="bottom">
        <el-button circle @click="toggleTheme" :aria-label="isDark ? '切换到浅色模式' : '切换到深色模式'">
          <el-icon>
            <Sunny v-if="isDark" />
            <Moon v-else />
          </el-icon>
        </el-button>
      </el-tooltip>
      <el-button
        v-if="store.state.authEnabled && store.state.authenticated"
        size="small"
        @click="handleLogout"
      >
        <el-icon style="margin-right: 4px"><SwitchButton /></el-icon>
        退出
      </el-button>
    </div>
  </header>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { Sunny, Moon, SwitchButton } from '@element-plus/icons-vue'
import { Computer } from '@icon-park/vue-next'
import { ElMessage } from 'element-plus'
import GlobalSearch from './GlobalSearch.vue'
import { useAppStore } from '../stores/app'

const THEME_KEY = 'homelab-theme'

const emit = defineEmits(['search'])
const store = useAppStore()
const isDark = ref(false)

const applyTheme = (theme) => {
  const normalized = theme === 'dark' ? 'dark' : 'light'
  isDark.value = normalized === 'dark'
  document.documentElement.dataset.theme = normalized
}

const toggleTheme = () => {
  const next = isDark.value ? 'light' : 'dark'
  localStorage.setItem(THEME_KEY, next)
  applyTheme(next)
}

const handleLogout = async () => {
  try {
    await store.logout()
    ElMessage.success('已退出登录')
  } catch {
    ElMessage.error('退出失败')
  }
}

const handleSearchSelect = (result) => {
  emit('search', result)
}

onMounted(() => {
  const saved = localStorage.getItem(THEME_KEY)
  if (saved) {
    applyTheme(saved)
  } else {
    applyTheme('light')
  }
})
</script>

<style scoped>
.global-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: 56px;
  padding: 0 20px;
  background: var(--bg-white);
  border-bottom: 1px solid var(--border-color);
}

.header-left {
  display: flex;
  align-items: center;
}

.logo {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 1rem;
  font-weight: 600;
  margin: 0;
  color: var(--text-primary);
}

.logo :deep(.i-icon) {
  display: flex;
  align-items: center;
  color: var(--primary-color);
}

.header-center {
  flex: 1;
  max-width: 500px;
  margin: 0 32px;
}

.header-right {
  display: flex;
  align-items: center;
  gap: 8px;
}

.header-right .el-button {
  background: transparent;
  border: 1px solid var(--border-color);
  color: var(--text-secondary);
}

.header-right .el-button:hover {
  background: var(--bg-gray-50);
  border-color: var(--bg-gray-300);
  color: var(--primary-color);
}
</style>
