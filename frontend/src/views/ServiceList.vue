<template>
  <div class="service-list">
    <div class="view-header">
      <h2 class="page-title">
        服务列表
        <el-input v-model="filterText" placeholder="搜索服务..." clearable style="width: 200px; margin-left: 16px">
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
      </h2>
      <div class="header-actions">
        <el-button :loading="checkingStatus" @click="handleCheckStatus">
          <el-icon v-if="!checkingStatus"><Refresh /></el-icon>
          检测状态
        </el-button>
        <el-button type="primary" @click="openAddDialog">
          <el-icon><Plus /></el-icon>
          添加服务
        </el-button>
      </div>
    </div>

    <div class="service-table" v-loading="store.state.loading">
      <el-table :data="filteredServices" stripe style="width: 100%" @row-click="handleRowClick">
        <template #empty>
           <el-empty description="暂无服务" />
        </template>
        <el-table-column label="服务名" min-width="120">
          <template #header>
            <span class="th-sortable" @click="handleSort('name')">
              服务名 <span class="th-sort-icon">{{ sortState.prop === 'name' ? (sortState.order === 'asc' ? '↑' : '↓') : '' }}</span>
            </span>
          </template>
          <template #default="{ row }">
            {{ row.name }}
          </template>
        </el-table-column>
        <el-table-column label="类型" width="100" align="center">
          <template #header>
            <span class="th-sortable" @click="handleSort('type')">
              类型 <span class="th-sort-icon">{{ sortState.prop === 'type' ? (sortState.order === 'asc' ? '↑' : '↓') : '' }}</span>
            </span>
          </template>
          <template #default="{ row }">
            <el-tag v-if="row.type" size="small" :style="getServiceTypeStyle(row.type)">
              {{ row.type }}
            </el-tag>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="协议" width="110" align="center">
          <template #header>
            <span class="th-sortable" @click="handleSort('protocol')">
              协议 <span class="th-sort-icon">{{ sortState.prop === 'protocol' ? (sortState.order === 'asc' ? '↑' : '↓') : '' }}</span>
            </span>
          </template>
          <template #default="{ row }">
            <el-tag size="small" :style="getProtocolStyle(row.protocol)">
              {{ row.protocol?.toUpperCase() }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="地址" min-width="140">
          <template #header>
            <span class="th-sortable" @click="handleSort('ip_address')">
              地址 <span class="th-sort-icon">{{ sortState.prop === 'ip_address' ? (sortState.order === 'asc' ? '↑' : '↓') : '' }}</span>
            </span>
          </template>
          <template #default="{ row }">
            <span class="mono">{{ row.ip_address }}{{ row.port ? ':' + row.port : '' }}</span>
          </template>
        </el-table-column>
        <el-table-column label="宿主系统" min-width="120">
          <template #header>
            <span class="th-sortable" @click="handleSort('osInstanceId')">
              宿主系统 <span class="th-sort-icon">{{ sortState.prop === 'osInstanceId' ? (sortState.order === 'asc' ? '↑' : '↓') : '' }}</span>
            </span>
          </template>
          <template #default="{ row }">
            {{ osInstanceNameCache[row.osInstanceId] || '未知' }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="110" align="center">
          <template #default="{ row }">
            <template v-if="getServiceStatus(row.id)">
              <el-tooltip
                :content="getStatusTooltip(getServiceStatus(row.id))"
                placement="top"
              >
                <span class="status-cell">
                  <span
                    class="status-dot"
                    :class="getServiceStatus(row.id).online ? 'online' : 'offline'"
                  />
                  <span class="status-text">
                    {{ getServiceStatus(row.id).online
                      ? (getServiceStatus(row.id).latency_ms != null ? `${getServiceStatus(row.id).latency_ms}ms` : '在线')
                      : '离线' }}
                  </span>
                </span>
              </el-tooltip>
            </template>
            <span v-else class="status-unknown">—</span>
          </template>
        </el-table-column>
        <el-table-column label="描述" min-width="150">
          <template #header>
            <span class="th-sortable" @click="handleSort('description')">
              描述 <span class="th-sort-icon">{{ sortState.prop === 'description' ? (sortState.order === 'asc' ? '↑' : '↓') : '' }}</span>
            </span>
          </template>
          <template #default="{ row }">
            {{ row.description || ' ' }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="140" align="center" fixed="right">
          <template #default="{ row }">
            <div class="action-btns" @click.stop>
              <el-tooltip :content="getSmartAction(row).label" placement="top">
                <el-button
                  size="small"
                  text
                  type="primary"
                  @click="handleSmartAction(row)"
                >
                  <el-icon><Link v-if="getSmartAction(row).mode === 'open'" /><CopyDocument v-else /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="复制地址" placement="top">
                <el-button
                  size="small"
                  text
                  @click="copyAddress(row)"
                >
                  <el-icon><DocumentCopy /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="编辑" placement="top">
                <el-button
                  size="small"
                  text
                  @click="editService(row)"
                >
                  <el-icon><Edit /></el-icon>
                </el-button>
              </el-tooltip>
              <el-tooltip content="删除" placement="top">
                <el-button
                  size="small"
                  text
                  type="danger"
                  @click="confirmDelete(row)"
                >
                  <el-icon><Delete /></el-icon>
                </el-button>
              </el-tooltip>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <!-- Service Dialog -->
    <el-dialog v-model="showDialog" :title="editingService ? '编辑服务' : '添加服务'" width="520px">
      <el-form ref="formRef" :model="form" :rules="formRules" label-width="80px">
        <el-form-item label="服务名" prop="name">
          <el-input v-model="form.name" placeholder="如 HomeAssistant" />
        </el-form-item>
        <el-form-item label="类型" prop="type">
          <el-select v-model="form.type" placeholder="选择类型" style="width:100%" clearable>
            <el-option v-for="t in serviceTypeOptions" :key="t?.name" :label="t?.name" :value="t?.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="协议" prop="protocol">
          <el-select v-model="form.protocol" placeholder="选择协议" style="width:100%" @change="handleProtocolChange">
            <el-option v-for="p in protocolOptions" :key="p?.name" :label="p?.name?.toUpperCase()" :value="p?.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="宿主" prop="osInstanceId">
          <el-select v-model="form.osInstanceId" placeholder="选择宿主系统" style="width:100%" @change="handleOsChange">
            <el-option v-for="os in store.state.allOsInstances" :key="os?.id" :label="os?.name + ' (' + os?.computerName + ')'" :value="os?.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="IP地址" prop="ip_address">
          <div class="ip-input-row">
            <el-input v-model="form.ip_address" placeholder="如 192.168.1.50" style="flex: 1" />
            <el-popover v-model:visible="ipPopoverVisible" placement="bottom-end" :width="240" trigger="click">
              <template #reference>
                <el-button size="default" plain>分配空闲IP</el-button>
              </template>
              <div class="ip-suggest-popover">
                <div class="ip-suggest-title">选择 IP 分组</div>
                <div v-if="store.state.ipGroups.length === 0" class="ip-suggest-empty">
                  暂无配置的 IP 分组
                </div>
                <template v-else>
                  <el-button
                    v-for="g in store.state.ipGroups"
                    :key="g.id"
                    size="small"
                    text
                    class="ip-suggest-item"
                    @click="assignFreeIp(g.id)"
                  >
                    {{ g.name }} ({{ g.startIp }} - {{ g.endIp }})
                  </el-button>
                </template>
              </div>
            </el-popover>
          </div>
          <div v-if="ipOccupiedWarning" class="ip-warning">
            注意：该 IP 已被「{{ ipOccupiedWarning }}」使用
          </div>
        </el-form-item>
        <el-form-item label="端口" prop="port">
          <el-input-number v-model="form.port" :min="1" :max="65535" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="form.description" type="textarea" rows="2" placeholder="服务描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="saveService">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, inject, nextTick } from 'vue'
import { Plus, Search, Refresh, Link, CopyDocument, DocumentCopy, Edit, Delete } from '@element-plus/icons-vue'
import { useAppStore } from '../stores/app'
import { ElMessage, ElMessageBox } from 'element-plus'

const store = useAppStore()
const openDrawer = inject('openDrawer')

const filterText = ref('')
const showDialog = ref(false)
const editingService = ref(null)
const formRef = ref(null)
const checkingStatus = ref(false)
const ipPopoverVisible = ref(false)

const formRules = {
  name: [{ required: true, message: '请输入服务名', trigger: 'blur' }],
  osInstanceId: [{ required: true, message: '请选择宿主系统', trigger: 'change' }],
  port: [
    {
      validator: (_rule, value, callback) => {
        if (value == null || value === '') return callback()
        const n = Number(value)
        if (!Number.isInteger(n) || n < 1 || n > 65535) {
          callback(new Error('端口范围需在 1 - 65535 之间'))
        } else {
          callback()
        }
      },
      trigger: 'change'
    }
  ]
}

const getServiceStatus = (id) => {
  return store.state.serviceStatuses?.[id] || store.state.serviceStatuses?.[String(id)] || null
}

const getStatusTooltip = (st) => {
  if (!st) return ''
  const parts = [st.online ? '在线' : '离线']
  if (st.latency_ms != null) parts.push(`延迟 ${st.latency_ms}ms`)
  if (st.status_code != null) parts.push(`HTTP ${st.status_code}`)
  return parts.join(' · ')
}

const handleCheckStatus = async () => {
  if (typeof store.checkServices !== 'function') {
    ElMessage.warning('状态检测功能暂不可用')
    return
  }
  checkingStatus.value = true
  try {
    await store.checkServices()
    ElMessage.success('状态检测完成')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || e.message || '状态检测失败')
  } finally {
    checkingStatus.value = false
  }
}

const assignFreeIp = (groupId) => {
  if (typeof store.suggestNextFreeIp !== 'function') {
    ElMessage.warning('自动分配功能暂不可用')
    return
  }
  const ip = store.suggestNextFreeIp(groupId)
  if (ip) {
    form.value.ip_address = ip
    ipPopoverVisible.value = false
    ElMessage.success(`已分配空闲 IP: ${ip}`)
  } else {
    ElMessage.warning('该分组内没有可用空闲 IP')
  }
}

// 排序状态
const sortState = ref({ prop: 'name', order: 'asc' })

const isValidIp = (ip) => {
  if (!ip || typeof ip !== 'string') return false
  const trimmed = ip.trim()
  if (!/^(\d{1,3}\.){3}\d{1,3}$/.test(trimmed)) return false
  return trimmed.split('.').every(p => {
    const num = Number(p)
    return num >= 0 && num <= 255
  })
}

const ipToNum = (ip) => {
  if (!isValidIp(ip)) return -1
  const parts = ip.trim().split('.').map(Number)
  return (((parts[0] << 24) >>> 0) + (parts[1] << 16) + (parts[2] << 8) + parts[3]) >>> 0
}

// 排序处理
const handleSort = (prop) => {
  if (sortState.value.prop === prop) {
    sortState.value.order = sortState.value.order === 'asc' ? 'desc' : 'asc'
  } else {
    sortState.value.prop = prop
    sortState.value.order = 'asc'
  }
}

const form = ref({
  id: null,
  name: '',
  type: '',
  protocol: 'http',
  ip_address: '',
  port: 80,
  osInstanceId: null,
  description: ''
})

const protocolOptions = computed(() => {
  const configs = store.protocolConfigs
  if (!configs) return []
  return Array.isArray(configs) ? configs : (configs.value || [])
})

const serviceTypeOptions = computed(() => {
  const configs = store.serviceTypeConfigs
  if (!configs) return []
  return Array.isArray(configs) ? configs : (configs.value || [])
})

const ipOccupiedWarning = computed(() => {
  const ip = form.value.ip_address?.trim()
  if (!ip || typeof store.isIpOccupied !== 'function') return null
  return store.isIpOccupied(ip, 'service', editingService.value?.id)
})

const handleOsChange = (osId) => {
  if (!osId || form.value.ip_address?.trim()) return
  const os = store.state.allOsInstances.find(o => o.id === osId)
  if (os?.ipAddress) {
    form.value.ip_address = os.ipAddress
  }
}

const handleProtocolChange = (protocol) => {
  if (typeof store.getDefaultPortForProtocol === 'function') {
    const defaultPort = store.getDefaultPortForProtocol(protocol)
    if (defaultPort != null) {
      form.value.port = defaultPort
    }
  }
}

// 服务类型样式
const getServiceTypeStyle = (typeName) => {
  const color = store.state.typeConfigs.find(t => t.category === 'service_type' && t.name === typeName)?.color || '#909399'
  return {
    backgroundColor: `${color}15`,
    borderColor: color,
    color: color
  }
}

// 服务协议样式
const getProtocolStyle = (protocol) => {
  const color = store.state.typeConfigs.find(t => t.category === 'protocol' && t.name === protocol)?.color || '#036ea0'
  return {
    backgroundColor: `${color}15`,
    borderColor: color,
    color: color
  }
}

// 宿主系统名称缓存，用普通对象避免响应式开销
const osInstanceNameCache = computed(() => {
  const cache = {}
  store.state.allOsInstances.forEach(os => {
    cache[os.id] = os.name || '未知'
  })
  return cache
})

const filteredServices = computed(() => {
  let result = store.state.services || []
  const osCache = osInstanceNameCache.value

  // 过滤
  if (filterText.value) {
    const q = filterText.value.toLowerCase()
    result = result.filter(s =>
      s.name?.toLowerCase().includes(q) ||
      (s.ip_address && s.ip_address.includes(q)) ||
      (s.type && s.type.toLowerCase().includes(q)) ||
      (s.protocol && s.protocol.toLowerCase().includes(q))
    )
  }

  // 排序：预处理 sortValue，避免在比较器中重复计算
  const { prop, order } = sortState.value
  if (prop && order) {
    const isAsc = order === 'asc'

    const mapped = result.map(item => {
      let sortValue = item[prop] || ''

      if (prop === 'osInstanceId') {
        sortValue = osCache[item.osInstanceId] || ''
      } else if (prop === 'ip_address') {
        sortValue = ipToNum(item.ip_address)
      }

      if (typeof sortValue === 'string') {
        sortValue = sortValue.toLowerCase()
      }

      return { original: item, sortValue }
    })

    mapped.sort((a, b) => {
      if (a.sortValue < b.sortValue) return isAsc ? -1 : 1
      if (a.sortValue > b.sortValue) return isAsc ? 1 : -1
      return 0
    })

    result = mapped.map(item => item.original)
  }

  return result
})

const getSmartAction = (s) => {
  if (typeof store.getSmartServiceAction === 'function') {
    return store.getSmartServiceAction(s)
  }
  const proto = (s?.protocol || '').toLowerCase()
  const addr = s?.ip_address ? (s.port ? `${s.ip_address}:${s.port}` : s.ip_address) : ''
  if (proto === 'http' || proto === 'https') {
    return { mode: 'open', label: '打开链接', value: `${proto}://${addr}` }
  }
  if (proto === 'ssh') {
    return { mode: 'copy', label: '复制 SSH 命令', value: `ssh root@${s.ip_address}${s.port ? ` -p ${s.port}` : ''}` }
  }
  return { mode: 'copy', label: '复制地址', value: addr }
}

const handleSmartAction = async (s) => {
  if (!s?.ip_address) {
    ElMessage.warning('服务地址信息不完整')
    return
  }
  const action = getSmartAction(s)
  if (!action?.value) {
    ElMessage.warning('服务地址信息不完整')
    return
  }
  if (action.mode === 'open') {
    window.open(action.value, '_blank')
  } else {
    const ok = await store.copyToClipboard(action.value)
    if (ok !== false) {
      ElMessage.success(`已复制: ${action.value}`)
    } else {
      ElMessage.error('复制失败')
    }
  }
}

const copyAddress = async (s) => {
  if (!s?.ip_address) {
    ElMessage.warning('服务地址信息不完整')
    return
  }
  const addr = s.port ? `${s.ip_address}:${s.port}` : s.ip_address
  const ok = await store.copyToClipboard(addr)
  if (ok !== false) {
    ElMessage.success(`已复制地址: ${addr}`)
  } else {
    ElMessage.error('复制失败')
  }
}

const handleRowClick = (row) => {
  openDrawer('service', row)
}

const openAddDialog = () => {
  editingService.value = null
  form.value = {
    id: null,
    name: '',
    type: '',
    protocol: 'http',
    ip_address: '',
    port: typeof store.getDefaultPortForProtocol === 'function' ? (store.getDefaultPortForProtocol('http') ?? 80) : 80,
    osInstanceId: null,
    description: ''
  }
  showDialog.value = true
  nextTick(() => formRef.value?.clearValidate())
}

const editService = (s) => {
  editingService.value = s
  form.value = {
    id: s.id,
    name: s.name,
    type: s.type || '',
    protocol: s.protocol || 'http',
    ip_address: s.ip_address || '',
    port: s.port || 80,
    osInstanceId: s.osInstanceId,
    description: s.description || ''
  }
  showDialog.value = true
  nextTick(() => formRef.value?.clearValidate())
}

const saveService = async () => {
  if (formRef.value) {
    try {
      await formRef.value.validate()
    } catch {
      return
    }
  } else if (!form.value.name || !form.value.osInstanceId) {
    ElMessage.warning('请填写服务名和选择宿主系统')
    return
  }
  try {
    await store.saveService(form.value.osInstanceId, form.value, editingService.value?.id)
    showDialog.value = false
    editingService.value = null
    store.loadData()
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || e.message || '保存失败')
  }
}

const confirmDelete = (s) => {
  ElMessageBox.confirm(`确定要删除服务 "${s.name}" 吗?`, '确认删除', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await store.deleteService(s.id)
      store.loadData()
      ElMessage.success('删除成功')
    } catch (e) {
      ElMessage.error(e.response?.data?.error || e.message || '删除失败')
    }
  }).catch(() => {})
}
</script>

<style scoped>
.service-list {
  padding: 0;
}

.view-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  flex-wrap: wrap;
  gap: 12px;
}

.header-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.status-cell {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
}

.status-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  display: inline-block;
}

.status-dot.online {
  background-color: #22c55e;
  box-shadow: 0 0 0 2px rgba(34, 197, 94, 0.2);
}

.status-dot.offline {
  background-color: #ef4444;
  box-shadow: 0 0 0 2px rgba(239, 68, 68, 0.2);
}

.status-text {
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Consolas, monospace);
  color: var(--text-secondary);
}

.status-unknown {
  color: var(--text-muted);
}

.ip-input-row {
  display: flex;
  width: 100%;
  gap: 8px;
  align-items: center;
}

.ip-suggest-popover {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.ip-suggest-title {
  font-size: 12px;
  font-weight: 600;
  color: var(--text-secondary);
  margin-bottom: 4px;
}

.ip-suggest-empty {
  font-size: 12px;
  color: var(--text-muted);
  padding: 6px 0;
}

.ip-suggest-item {
  justify-content: flex-start;
  margin-left: 0 !important;
  width: 100%;
}

.page-title {
  display: flex;
  align-items: center;
}

.service-table {
  background: var(--bg-white);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-sm);
  overflow: hidden;
}

:deep(.el-table) {
  --el-table-border-color: var(--border-light);
  --el-table-header-bg-color: var(--bg-gray-50);
  --el-table-tr-bg-color: var(--bg-white);
  --el-table-row-hover-bg-color: var(--bg-gray-50);
}

:deep(.el-table::before) {
  display: none;
}

:deep(.el-table--striped .el-table__body tr.el-table__row--striped td.el-table__cell) {
  background-color: var(--bg-gray-50);
}

.mono {
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Consolas, monospace);
  font-size: 0.8125rem;
  color: var(--text-secondary);
  background-color: var(--bg-gray-100);
  padding: 3px 6px;
  border-radius: 4px;
  border: 1px solid var(--border-color);
}

.th-sortable {
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 4px;
}

.th-sortable:hover {
  color: var(--primary-color, #036ea0);
}

.th-sort-icon {
  font-size: 10px;
}

.ip-warning {
  font-size: 12px;
  color: #e6a23c;
  margin-top: 4px;
  line-height: 1.4;
}

.action-btns {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 2px;
}

.action-btns .el-button + .el-button {
  margin-left: 0 !important;
}

.action-btns .el-button {
  padding: 4px 6px;
}
</style>