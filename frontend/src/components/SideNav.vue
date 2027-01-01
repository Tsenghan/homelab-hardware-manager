<template>
  <nav class="side-nav" :class="{ 'is-collapsed': isCollapsed }">
    <el-menu
      :default-active="currentRoute"
      :collapse="isCollapsed"
      :collapse-transition="false"
      router
      class="nav-menu"
    >
      <el-menu-item index="/">
        <span class="nav-icon"><TreeList theme="outline" size="20" stroke="currentColor" /></span>
        <template #title>拓扑视图</template>
      </el-menu-item>
      <el-menu-item index="/computers">
        <span class="nav-icon"><Computer theme="outline" size="20" stroke="currentColor" /></span>
        <template #title>物理主机</template>
      </el-menu-item>
      <el-menu-item index="/hardware">
        <span class="nav-icon"><Cpu theme="outline" size="20" stroke="currentColor" /></span>
        <template #title>硬件库</template>
      </el-menu-item>
      <el-menu-item index="/services">
        <span class="nav-icon"><System theme="outline" size="20" stroke="currentColor" /></span>
        <template #title>服务列表</template>
      </el-menu-item>
      <el-menu-item index="/network">
        <span class="nav-icon"><NetworkTree theme="outline" size="20" stroke="currentColor" /></span>
        <template #title>IP地址列表</template>
      </el-menu-item>
      <el-menu-item index="/settings">
        <span class="nav-icon"><SettingConfig theme="outline" size="20" stroke="currentColor" /></span>
        <template #title>配置管理</template>
      </el-menu-item>
    </el-menu>

    <div class="nav-footer">
      <div class="db-status" :class="dbConnected ? 'is-connected' : 'is-disconnected'">
        <el-icon>
          <SuccessFilled v-if="dbConnected" />
          <CircleCloseFilled v-else />
        </el-icon>
        <span v-if="!isCollapsed">{{ dbConnected ? '数据库已连接' : '后端未连接' }}</span>
      </div>
      <button
        type="button"
        class="collapse-btn"
        :title="isCollapsed ? '展开侧边栏' : '收起侧边栏'"
        @click="isCollapsed = !isCollapsed"
      >
        <el-icon>
          <Expand v-if="isCollapsed" />
          <Fold v-else />
        </el-icon>
      </button>
    </div>
  </nav>
</template>

<script setup>
import { ref, computed } from 'vue'
import { useRoute } from 'vue-router'
import { SuccessFilled, CircleCloseFilled, Fold, Expand } from '@element-plus/icons-vue'
import { TreeList, Computer, Cpu, NetworkTree, System, SettingConfig } from '@icon-park/vue-next'
import { useAppStore } from '../stores/app'

const route = useRoute()
const store = useAppStore()
const currentRoute = computed(() => route.path)
const dbConnected = computed(() => store.state.dbConnected)
const isCollapsed = ref(false)
</script>

<style scoped>
.side-nav {
  width: 200px;
  background: var(--bg-white);
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
  height: calc(100vh - 56px);
  transition: width 0.2s ease;
  flex-shrink: 0;
}

.side-nav.is-collapsed {
  width: 64px;
}

.nav-menu {
  flex: 1;
  border-right: none;
  padding: 8px;
}

.nav-menu:not(.el-menu--collapse) {
  width: 200px;
}

.nav-footer {
  padding: 12px 14px;
  border-top: 1px solid var(--border-light);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
}

.side-nav.is-collapsed .nav-footer {
  flex-direction: column;
  padding: 10px 6px;
}

.db-status {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.75rem;
  white-space: nowrap;
}

.db-status.is-connected {
  color: var(--success-color);
}

.db-status.is-disconnected {
  color: var(--danger-color);
}

.collapse-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 26px;
  height: 26px;
  border: 1px solid var(--border-color);
  border-radius: var(--radius-sm);
  background: var(--bg-white);
  color: var(--text-secondary);
  cursor: pointer;
  flex-shrink: 0;
  transition: all 0.15s;
}

.collapse-btn:hover {
  background: var(--bg-gray-100);
  color: var(--primary-color);
}

.nav-icon {
  display: inline-flex;
  align-items: center;
  margin-right: 6px;
}

.side-nav.is-collapsed .nav-icon {
  margin-right: 0;
}

.nav-icon :deep(.i-icon) {
  display: flex;
  align-items: center;
}
</style>
