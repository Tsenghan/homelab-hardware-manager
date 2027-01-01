<template>
  <div class="topology-view">
    <div class="view-header">
      <h2 class="page-title">拓扑视图</h2>
      <div class="header-actions">
        <el-input
          v-model="searchQuery"
          placeholder="搜索主机、系统、IP或服务..."
          clearable
          class="topology-search"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-button @click="expandAll">展开全部</el-button>
        <el-button @click="collapseAll">折叠全部</el-button>
      </div>
    </div>

    <!-- Compact Dashboard Overview Stats Bar -->
    <div class="overview-stats">
      <div class="stat-item">
        <span class="stat-value">{{ store.state.computers.length }}</span>
        <span class="stat-label">物理主机</span>
      </div>
      <div class="stat-divider" />
      <div class="stat-item">
        <span class="stat-value">{{ store.state.allOsInstances.length }}</span>
        <span class="stat-label">系统 / VM</span>
      </div>
      <div class="stat-divider" />
      <div class="stat-item">
        <span class="stat-value">{{ store.state.services.length }}</span>
        <span class="stat-label">运行服务</span>
      </div>
      <div class="stat-divider" />
      <div class="stat-item">
        <span class="stat-value">{{ store.totalCpuCores }} <small>核</small></span>
        <span class="stat-label">总 CPU</span>
      </div>
      <div class="stat-divider" />
      <div class="stat-item">
        <span class="stat-value">{{ formatCapacity(store.totalRam) }}</span>
        <span class="stat-label">总内存</span>
      </div>
      <div class="stat-divider" />
      <div class="stat-item">
        <span class="stat-value">{{ formatCapacity(store.totalDisk) }}</span>
        <span class="stat-label">总存储</span>
      </div>
      <div class="stat-divider" />
      <div class="stat-item" :class="{ 'has-idle': idleHardwareCount > 0 }">
        <span class="stat-value">{{ idleHardwareCount }}</span>
        <span class="stat-label">闲置硬件</span>
      </div>
      <div class="stat-divider" />
      <div class="stat-item">
        <span class="stat-value">{{ formatCost(store.totalCost) }}</span>
        <span class="stat-label">总成本 (¥)</span>
      </div>
      <div class="stat-divider" />
      <div class="stat-item">
        <span class="stat-value">{{ formatPower(store.totalPowerWatts) }}</span>
        <span class="stat-label">预估功耗 (W)</span>
      </div>
    </div>

    <div v-loading="store.state.loading" class="topology-container">
      <div
        v-for="hostBlock in visibleTree"
        :key="hostBlock.computer.id"
        class="host-block"
      >
        <!-- Host 节点 -->
        <div
          class="tree-node host-node"
          :class="{
            active: selectedId === hostBlock.computer.id && selectedType === 'computer',
            matched: isSearching && hostBlock.matched
          }"
          @click="selectNode('computer', hostBlock.computer)"
        >
          <div class="node-icon"><Computer theme="outline" size="16" stroke="currentColor" /></div>
          <div class="node-info">
            <div class="node-name">
              {{ hostBlock.computer.name }}
              <span v-if="hostBlock.computer.remarks" class="node-notes">{{ hostBlock.computer.remarks }}</span>
            </div>
            <div v-if="hostBlock.computer.location" class="node-meta">{{ hostBlock.computer.location }}</div>
          </div>
          <div
            v-if="hostBlock.hasChildren"
            class="node-expand"
            @click.stop="toggleExpand(`host-${hostBlock.computer.id}`)"
          >
            <el-icon v-if="!isHostExpanded(hostBlock.computer.id)"><ArrowRight /></el-icon>
            <el-icon v-else><ArrowDown /></el-icon>
          </div>
        </div>

        <!-- Flattened arbitrary-depth OS & Service rows -->
        <template v-if="isHostExpanded(hostBlock.computer.id)">
          <div
            v-for="row in hostBlock.rows"
            :key="row.key"
            class="tree-row"
          >
            <span
              v-for="lvl in row.depth"
              :key="lvl"
              class="tree-guide"
              :class="{ dashed: row.type === 'service' && lvl === row.depth }"
            />

            <!-- OS / VM / LXC node -->
            <div
              v-if="row.type === 'os_instance'"
              class="tree-node"
              :class="[
                row.depth === 1 ? 'os-node' : 'vm-node',
                {
                  'is-parent': row.hasChildren,
                  active: selectedId === row.data.id && selectedType === 'os_instance',
                  matched: isSearching && row.matched
                }
              ]"
              @click="selectNode('os_instance', row.data)"
            >
              <div class="node-icon">
                <DatabasePoint v-if="row.depth === 1 && !row.isOrphan" theme="outline" size="16" stroke="currentColor" />
                <DataServer v-else theme="outline" size="16" stroke="currentColor" />
              </div>
              <div class="node-info">
                <div class="node-name">
                  {{ row.data.name }}
                  <el-tag size="small" :style="getOsTypeStyle(row.data.type)">
                    {{ row.depth === 1 && !row.data.parentOsId ? '底层' : (row.data.type || '系统') }}
                  </el-tag>
                  <el-tag v-if="row.isOrphan" size="small" type="warning" effect="plain">
                    孤立节点
                  </el-tag>
                  <span v-if="row.data.notes" class="node-notes">{{ row.data.notes }}</span>
                </div>
                <div class="node-meta">{{ row.data.ipAddress || '无IP' }}</div>
              </div>
              <div
                v-if="row.hasChildren"
                class="node-expand"
                @click.stop="toggleExpand(`os-${row.data.id}`)"
              >
                <el-icon v-if="!isOsExpanded(row.data.id)"><ArrowRight /></el-icon>
                <el-icon v-else><ArrowDown /></el-icon>
              </div>
            </div>

            <!-- Service node -->
            <div
              v-else
              class="tree-node service-node"
              :class="{
                active: selectedId === row.data.id && selectedType === 'service',
                matched: isSearching && row.matched
              }"
              @click="selectNode('service', row.data)"
            >
              <div class="node-icon"><System theme="outline" size="14" stroke="currentColor" /></div>
              <div class="node-info">
                <div class="node-name">
                  <el-tooltip
                    v-if="getServiceStatus(row.data.id)"
                    :content="formatServiceStatusTooltip(getServiceStatus(row.data.id))"
                    placement="top"
                  >
                    <span
                      class="status-dot"
                      :class="getServiceStatus(row.data.id).online ? 'online' : 'offline'"
                    />
                  </el-tooltip>
                  {{ row.data.name }}
                  <el-tag v-if="row.data.type" size="small" :style="getServiceTypeStyle(row.data.type)">
                    {{ row.data.type }}
                  </el-tag>
                  <span v-if="row.data.description" class="node-notes">{{ row.data.description }}</span>
                </div>
                <div class="node-meta">
                  <el-tag size="small" :type="row.data.protocol === 'https' ? 'success' : 'info'">
                    {{ row.data.protocol?.toUpperCase() || 'TCP' }}
                  </el-tag>
                  {{ row.data.ip_address || row.data.ipAddress || '-' }}<span v-if="row.data.port">:{{ row.data.port }}</span>
                </div>
              </div>
            </div>
          </div>
        </template>
      </div>

      <el-empty
        v-if="!store.state.loading && store.state.computers.length === 0"
        description="暂无主机数据"
      />
      <el-empty
        v-else-if="!store.state.loading && visibleTree.length === 0"
        description="没有匹配的拓扑节点"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, computed, inject, watch, onMounted } from 'vue'
import { ArrowRight, ArrowDown, Search } from '@element-plus/icons-vue'
import { Computer, System, DatabasePoint, DataServer } from '@icon-park/vue-next'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const openDrawer = inject('openDrawer')

const expandedIds = ref([])
const hasInitialExpanded = ref(false)
const selectedId = ref(null)
const selectedType = ref(null)
const searchQuery = ref('')

const isSearching = computed(() => searchQuery.value.trim().length > 0)
const normalizedQuery = computed(() => searchQuery.value.trim().toLowerCase())

const formatCapacity = (gb) => {
  if (typeof store.formatCapacity === 'function') {
    return store.formatCapacity(gb)
  }
  const value = Number(gb) || 0
  if (value >= 1000) {
    const tb = value / 1000
    return `${Number.isInteger(tb) ? tb : tb.toFixed(1).replace(/\.0$/, '')} TB`
  }
  return `${value} GB`
}

const formatCost = (val) => {
  const num = Number(val)
  if (!num || Number.isNaN(num)) return '—'
  return `¥${Math.round(num).toLocaleString('zh-CN')}`
}

const formatPower = (val) => {
  const num = Number(val)
  if (!num || Number.isNaN(num)) return '—'
  return `${Math.round(num)} W`
}

const getServiceStatus = (svcId) => {
  return store.state.serviceStatuses?.[svcId] || null
}

const formatServiceStatusTooltip = (st) => {
  if (!st) return ''
  const parts = [st.online ? '在线' : '离线']
  if (st.latency_ms !== null && st.latency_ms !== undefined) {
    parts.push(`${st.latency_ms} ms`)
  }
  if (st.status_code !== null && st.status_code !== undefined) {
    parts.push(`HTTP ${st.status_code}`)
  }
  return parts.join(' · ')
}

const idleHardwareCount = computed(() => {
  const { cpus = [], rams = [], disks = [], pcieDevices = [] } = store.state.allHardware || {}
  return (
    cpus.filter(c => !c.computerId).length +
    rams.filter(r => !r.computerId).length +
    disks.filter(d => !d.computerId).length +
    pcieDevices.filter(p => !p.computerId).length
  )
})

const getOsTypeStyle = (typeName) => {
  const color = store.state.typeConfigs.find(t => t.category === 'os_type' && t.name === typeName)?.color || '#f59e0b'
  return {
    backgroundColor: `${color}15`,
    borderColor: color,
    color: color
  }
}

const getServiceTypeStyle = (typeName) => {
  const color = store.state.typeConfigs.find(t => t.category === 'service_type' && t.name === typeName)?.color || '#909399'
  return {
    backgroundColor: `${color}15`,
    borderColor: color,
    color: color
  }
}

const matchesComputer = (c, q) => {
  if (!q) return false
  return [c.name, c.location, c.remarks].some(v => v && String(v).toLowerCase().includes(q))
}

const matchesOs = (os, q) => {
  if (!q) return false
  return [os.name, os.type, os.ipAddress, os.ip_address, os.notes, os.remarks]
    .some(v => v && String(v).toLowerCase().includes(q))
}

const matchesService = (svc, q) => {
  if (!q) return false
  return [svc.name, svc.type, svc.protocol, svc.ip_address, svc.ipAddress, svc.port, svc.description]
    .some(v => v !== null && v !== undefined && String(v).toLowerCase().includes(q))
}

const isHostExpanded = (computerId) => {
  if (isSearching.value) return true
  return expandedIds.value.includes(`host-${computerId}`)
}

const isOsExpanded = (osId) => {
  if (isSearching.value) return true
  return expandedIds.value.includes(`os-${osId}`)
}

// Build arbitrary-depth tree per computer, promoting orphan / cyclic OS nodes to top level
const visibleTree = computed(() => {
  const q = normalizedQuery.value
  const allOs = store.state.allOsInstances || []
  const osById = new Map(allOs.map(os => [os.id, os]))
  const childrenByParent = new Map()
  allOs.forEach(os => {
    if (os.parentOsId && osById.has(os.parentOsId)) {
      const parent = osById.get(os.parentOsId)
      if (parent.computerId === os.computerId) {
        if (!childrenByParent.has(os.parentOsId)) childrenByParent.set(os.parentOsId, [])
        childrenByParent.get(os.parentOsId).push(os)
      }
    }
  })

  const buildHostTree = (computer) => {
    const hostOsList = allOs.filter(os => os.computerId === computer.id)
    const visited = new Set()

    // Identify roots: no parentOsId, or parentOsId missing (orphan), or parent on different computer
    const roots = []
    hostOsList.forEach(os => {
      if (!os.parentOsId) {
        roots.push({ os, isOrphan: false })
      } else {
        const parent = osById.get(os.parentOsId)
        if (!parent || parent.computerId !== os.computerId) {
          roots.push({ os, isOrphan: !parent })
        }
      }
    })

    // Recursive DFS returning tree nodes with match metadata
    const buildOsSubtree = (os, depth, isOrphan) => {
      if (visited.has(os.id)) return null
      visited.add(os.id)

      const childOsList = childrenByParent.get(os.id) || []
      const services = store.getOsServices(os.id) || []
      const childOsNodes = childOsList
        .map(child => buildOsSubtree(child, depth + 1, false))
        .filter(Boolean)

      const serviceNodes = services.map(svc => ({
        key: `svc-${svc.id}`,
        type: 'service',
        data: svc,
        depth: depth + 1,
        matched: matchesService(svc, q)
      }))

      const selfMatched = matchesOs(os, q)
      const descendantMatched =
        childOsNodes.some(n => n.matched || n.descendantMatched) ||
        serviceNodes.some(n => n.matched)

      return {
        key: `os-${os.id}`,
        type: 'os_instance',
        data: os,
        depth,
        isOrphan,
        hasChildren: childOsNodes.length > 0 || serviceNodes.length > 0,
        childOsNodes,
        serviceNodes,
        matched: selfMatched,
        descendantMatched
      }
    }

    const rootNodes = roots
      .map(({ os, isOrphan }) => buildOsSubtree(os, 1, isOrphan))
      .filter(Boolean)

    // Cycle safety: any remaining unvisited OS on this host becomes a top-level orphan node
    hostOsList.forEach(os => {
      if (!visited.has(os.id)) {
        const node = buildOsSubtree(os, 1, true)
        if (node) rootNodes.push(node)
      }
    })

    const hostMatched = matchesComputer(computer, q)
    const anyChildMatched = rootNodes.some(n => n.matched || n.descendantMatched)

    if (q && !hostMatched && !anyChildMatched) {
      return null
    }

    const rows = []
    const flatten = (node, forceShowAll) => {
      const showNode = !q || forceShowAll || node.matched || node.descendantMatched
      if (!showNode) return
      rows.push(node)

      if (isOsExpanded(node.data.id)) {
        const showAllChildren = forceShowAll || node.matched
        node.childOsNodes.forEach(child => flatten(child, showAllChildren))
        node.serviceNodes.forEach(svc => {
          if (!q || showAllChildren || svc.matched) {
            rows.push(svc)
          }
        })
      }
    }

    rootNodes.forEach(node => flatten(node, hostMatched))

    return {
      computer,
      matched: hostMatched,
      hasChildren: rootNodes.length > 0,
      rows
    }
  }

  return store.state.computers.map(buildHostTree).filter(Boolean)
})

const selectNode = (type, data) => {
  selectedType.value = type
  selectedId.value = data.id
  openDrawer(type, data)
}

const toggleExpand = (id) => {
  const idx = expandedIds.value.indexOf(id)
  if (idx > -1) {
    expandedIds.value.splice(idx, 1)
  } else {
    expandedIds.value.push(id)
  }
}

const expandAll = () => {
  const ids = []
  store.state.computers.forEach(c => {
    ids.push(`host-${c.id}`)
  })
  store.state.allOsInstances.forEach(os => {
    ids.push(`os-${os.id}`)
  })
  expandedIds.value = ids
}

const collapseAll = () => {
  expandedIds.value = []
}

// Only auto-expand once on initial data load so user's expand/collapse choices persist
watch(
  () => store.state.computers.length,
  (newLen) => {
    if (newLen > 0 && !hasInitialExpanded.value) {
      hasInitialExpanded.value = true
      expandAll()
    }
  },
  { immediate: true }
)

onMounted(() => {
  if (store.state.computers.length > 0 && !hasInitialExpanded.value) {
    hasInitialExpanded.value = true
    expandAll()
  }
})
</script>

<style scoped>
.topology-view {
  padding: 0;
}

.view-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 14px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.topology-search {
  width: 240px;
}

/* Compact Dashboard Overview Stats Bar */
.overview-stats {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  background: var(--bg-white, #ffffff);
  border: 1px solid var(--border-light, #e4e7ed);
  border-radius: var(--radius-lg, 8px);
  padding: 10px 16px;
  margin-bottom: 14px;
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.02);
}

.stat-item {
  flex: 1;
  min-width: 82px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
}

.stat-value {
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, monospace);
  font-size: 1rem;
  font-weight: 700;
  color: var(--text-primary);
  line-height: 1.2;
}

.stat-value small {
  font-size: 0.7rem;
  font-weight: 500;
  color: var(--text-secondary);
}

.stat-item.has-idle .stat-value {
  color: var(--warning-color, #d97706);
}

.stat-label {
  font-size: 0.72rem;
  color: var(--text-secondary);
}

.stat-divider {
  width: 1px;
  height: 26px;
  background: var(--border-light, #e4e7ed);
}

.topology-container {
  background: var(--bg-white, #ffffff);
  border: 1px solid var(--border-light, #e4e7ed);
  border-radius: var(--radius-lg, 8px);
  padding: 12px 16px;
  min-height: 180px;
  max-height: calc(100vh - 220px);
  overflow-y: auto;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.03);
}

.host-block {
  margin-bottom: 4px;
}

.tree-row {
  display: flex;
  align-items: stretch;
}

.tree-guide {
  width: 18px;
  margin-left: 16px;
  border-left: 1px solid var(--border-color);
  flex-shrink: 0;
}

.tree-guide.dashed {
  border-left-style: dashed;
}

.tree-node {
  flex: 1;
  display: flex;
  align-items: center;
  padding: 3px 8px;
  margin-bottom: 1px;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s ease;
  border: 1px solid transparent;
  min-width: 0;
}

.tree-node:hover {
  background: var(--bg-gray-50);
  border-color: var(--border-light);
}

.tree-node.matched {
  background: var(--primary-bg, #e0f2fe);
  border-color: var(--primary-lighter, #7dd3fc);
}

.tree-node.active {
  background: var(--primary-bg, #e0f2fe);
  border-color: var(--primary-lighter, #7dd3fc);
  box-shadow: inset 3px 0 0 var(--primary-color);
}

.node-info {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding-right: 4px;
  min-width: 0;
}

.node-name {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 4px;
  font-weight: 500;
  color: var(--text-primary);
  font-size: 0.8125rem;
}

.node-notes {
  font-weight: 400;
  color: var(--text-muted);
  font-size: 0.75rem;
  margin-left: 4px;
}

.node-meta {
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, monospace);
  font-size: 0.7rem;
  color: var(--text-secondary);
  background: var(--bg-gray-100);
  padding: 1px 5px;
  border-radius: 3px;
  white-space: nowrap;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.node-icon {
  width: 24px;
  height: 24px;
  border-radius: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 6px;
  flex-shrink: 0;
  background: #64748b;
  color: #fff;
}

.node-icon :deep(.i-icon) {
  display: flex;
  align-items: center;
}

.host-node .node-icon { background: #475569; }
.os-node .node-icon { background: #64748b; }
.os-node.is-parent .node-icon { background: #64748b; }
.vm-node .node-icon { background: #94a3b8; }

.service-node {
  padding: 2px 8px;
  margin-bottom: 0;
}

.service-node .node-icon {
  width: 24px;
  height: 24px;
  margin-right: 6px;
  background: transparent;
  color: #94a3b8;
  border-radius: 0;
  box-shadow: none;
  justify-content: center;
}

.node-expand {
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #94a3b8;
  flex-shrink: 0;
  border-radius: 4px;
  transition: background 0.15s;
}

.node-expand:hover {
  background: var(--bg-gray-100);
  color: var(--text-primary);
}

.status-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  display: inline-block;
  flex-shrink: 0;
  margin-right: 2px;
}

.status-dot.online {
  background: #10b981;
  box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.2);
}

.status-dot.offline {
  background: #ef4444;
  box-shadow: 0 0 0 2px rgba(239, 68, 68, 0.2);
}

:deep(.el-tag) {
  line-height: 1;
  display: inline-flex;
  align-items: center;
  padding: 1px 5px;
  height: auto;
}
</style>
