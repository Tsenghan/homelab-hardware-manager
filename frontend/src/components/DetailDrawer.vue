<template>
  <el-drawer
    :model-value="modelValue"
    :title="drawerTitle"
    :size="drawerSize"
    direction="rtl"
    class="detail-drawer"
    @close="handleClose"
  >
    <div v-if="type && data" class="drawer-content">
      <!-- 物理主机详情 -->
      <template v-if="type === 'computer'">
        <div class="detail-container">
          <div class="section-title"><el-icon><InfoFilled /></el-icon> 基本信息</div>
          <div class="info-section">
            <div class="info-row"><span class="label">名称</span><span class="value">{{ data.name }}</span></div>
            <div class="info-row"><span class="label">位置</span><span class="value">{{ data.location || '-' }}</span></div>
            <div v-if="data.ipmiUrl" class="info-row">
              <span class="label">IPMI</span>
              <span class="value">
                <a v-if="isHttpUrl(data.ipmiUrl)" :href="data.ipmiUrl" target="_blank" rel="noopener noreferrer" class="mono-link">{{ data.ipmiUrl }}</a>
                <span v-else class="mono">{{ data.ipmiUrl }}</span>
              </span>
            </div>
            <div v-if="data.powerWatts" class="info-row"><span class="label">功耗</span><span class="value mono">{{ data.powerWatts }} W</span></div>
            <div v-if="data.remarks" class="info-row"><span class="label">备注</span><span class="value">{{ data.remarks }}</span></div>
          </div>

          <div class="section-title" style="margin-top:20px;"><Cpu theme="outline" size="14" stroke="currentColor" /> CPU</div>
          <div v-for="cpu in getComputerCpus(data.id)" :key="cpu.id" class="hardware-item col-item">
            <div class="item-name">{{ cpu.model }}</div>
            <div class="item-meta">{{ cpu.cores }}核 @ {{ cpu.clockSpeed }}GHz</div>
          </div>
          <div v-if="getComputerCpus(data.id).length === 0" class="empty-text">暂无CPU</div>

          <div class="section-title" style="margin-top:16px;"><MemoryOne theme="outline" size="14" stroke="currentColor" /> 内存</div>
          <div v-for="ram in getComputerRams(data.id)" :key="ram.id" class="hardware-item col-item">
            <div class="item-name">{{ ram.brand }} {{ ram.model }}</div>
            <div class="item-meta">{{ store.formatCapacity(ram.capacity) }} {{ ram.type }}</div>
          </div>
          <div v-if="getComputerRams(data.id).length === 0" class="empty-text">暂无内存</div>

          <div class="section-title" style="margin-top:16px;"><HardDisk theme="outline" size="14" stroke="currentColor" /> 硬盘</div>
          <div v-for="disk in getComputerDisks(data.id)" :key="disk.id" class="hardware-item col-item">
            <div class="item-name">{{ disk.brand }} {{ disk.model }}</div>
            <div class="item-meta">{{ store.formatCapacity(disk.capacity) }} {{ disk.interface }}</div>
          </div>
          <div v-if="getComputerDisks(data.id).length === 0" class="empty-text">暂无硬盘</div>

          <div class="section-title" style="margin-top:16px;"><Chip theme="outline" size="14" stroke="currentColor" /> PCIe设备</div>
          <div v-for="pcie in getComputerPcieDevices(data.id)" :key="pcie.id" class="hardware-item col-item">
            <div class="item-name">{{ pcie.name || pcie.model }}</div>
            <div class="item-meta">{{ [pcie.deviceType, pcie.model].filter(Boolean).join(' · ') || '-' }}</div>
          </div>
          <div v-if="getComputerPcieDevices(data.id).length === 0" class="empty-text">暂无PCIe设备</div>

          <div class="section-title" style="margin-top:16px;">
            <ComputerOne theme="outline" size="14" stroke="currentColor" /> 系统
            <el-button size="small" type="primary" @click="emit('open-add-os', data.id)" style="margin-left:8px">+ 添加</el-button>
          </div>
          <div v-for="os in getComputerOsInstances(data.id)" :key="os.id" class="hardware-item">
            <div class="item-content" @click="selectNode('os_instance', os)">
              <div class="item-name">
                <el-tag size="small" :style="getOsTypeStyle(os.type)">
                  {{ os.parentOsId ? os.type : '底层' }}
                </el-tag>
                {{ os.name }}
              </div>
              <div class="item-meta">{{ os.ipAddress || '无IP' }}</div>
            </div>
            <el-button size="small" type="danger" text @click.stop="confirmDeleteOs(os)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
          <div v-if="getComputerOsInstances(data.id).length === 0" class="empty-text">暂无系统</div>
        </div>
      </template>

      <!-- 系统/虚拟机详情 -->
      <template v-else-if="type === 'os_instance'">
        <div class="detail-container">
          <div class="info-section">
            <div class="info-row"><span class="label">名称</span><span class="value">{{ data.name }}</span></div>
            <div class="info-row"><span class="label">类型</span><span class="value"><el-tag size="small" :style="getOsTypeStyle(data.type)">{{ data.type }}</el-tag></span></div>
            <div class="info-row"><span class="label">IP</span><span class="value ip">{{ data.ipAddress || '未分配' }}</span></div>
            <div v-if="data.port" class="info-row"><span class="label">端口</span><span class="value mono">{{ data.port }}</span></div>
            <div v-if="data.macAddress" class="info-row"><span class="label">MAC</span><span class="value mono">{{ data.macAddress }}</span></div>
            <div v-if="data.pciePassthrough" class="info-row"><span class="label">PCIe直通</span><span class="value">{{ data.pciePassthrough }}</span></div>
            <div class="info-row"><span class="label">宿主</span><span class="value">{{ data.computerName }}</span></div>
            <div v-if="data.notes" class="info-row"><span class="label">备注</span><span class="value">{{ data.notes }}</span></div>
          </div>

          <div class="os-actions">
            <el-button type="primary" size="small" @click="openEditOsDialog"><el-icon><Edit /></el-icon> 编辑配置</el-button>
            <el-button size="small" @click="emit('open-add-service', data.id)">+ 添加服务</el-button>
            <el-button size="small" @click="emit('open-add-os', { computerId: data.computerId, parentOsId: data.id })">+ 添加子系统</el-button>
          </div>

          <div class="section-title" style="margin-top:20px;"><System theme="outline" size="14" stroke="currentColor" /> 运行服务</div>
          <div v-for="svc in getOsServices(data.id)" :key="svc.id" class="hardware-item service-item" @click="selectNode('service', svc)">
            <div class="item-name">{{ svc.name }}</div>
            <div class="item-meta">{{ svc.protocol }}://{{ svc.ip_address }}:{{ svc.port }}</div>
          </div>
          <el-empty v-if="getOsServices(data.id).length === 0" description="暂无服务" />
        </div>
      </template>

      <!-- 服务详情 -->
      <template v-else-if="type === 'service'">
        <div class="detail-container">
          <div class="info-section">
            <div class="info-row"><span class="label">服务名</span><span class="value">{{ data.name }}</span></div>
            <div v-if="data.type" class="info-row"><span class="label">类型</span><span class="value"><el-tag size="small" :style="getServiceTypeStyle(data.type)">{{ data.type }}</el-tag></span></div>
            <div class="info-row"><span class="label">协议</span><span class="value"><el-tag size="small">{{ data.protocol?.toUpperCase() }}</el-tag></span></div>
            <div class="info-row"><span class="label">地址</span><span class="value mono">{{ data.ip_address }}:{{ data.port }}</span></div>
            <div class="info-row"><span class="label">宿主</span><span class="value">{{ getOsInstanceName(data.osInstanceId) }}</span></div>
            <div v-if="data.description" class="info-row"><span class="label">描述</span><span class="value">{{ data.description }}</span></div>
          </div>
          <div class="service-actions">
            <el-button type="primary" @click="handleSmartAction">
              <el-icon><Link v-if="smartAction.mode === 'open'" /><CopyDocument v-else /></el-icon>
              {{ smartAction.label }}
            </el-button>
            <el-button @click="copyServiceUrl"><el-icon><CopyDocument /></el-icon> 复制</el-button>
            <el-button @click="openEditServiceDialog"><el-icon><Edit /></el-icon> 编辑</el-button>
            <el-button type="danger" @click="confirmDeleteService"><el-icon><Delete /></el-icon> 删除</el-button>
          </div>
        </div>
      </template>
    </div>
  </el-drawer>
</template>

<script setup>
import { computed, inject } from 'vue'
import { Link, CopyDocument, Delete, InfoFilled, Edit } from '@element-plus/icons-vue'
import { Cpu, MemoryOne, HardDisk, ComputerOne, System, Chip } from '@icon-park/vue-next'
import { useAppStore } from '../stores/app'
import { ElMessage, ElMessageBox } from 'element-plus'

const props = defineProps({
  modelValue: Boolean,
  type: String,
  data: Object
})

const emit = defineEmits(['update:modelValue', 'refresh', 'open-add-os', 'open-edit-os', 'open-add-service', 'open-edit-service'])
const store = useAppStore()
const openDrawer = inject('openDrawer')

const drawerTitle = computed(() => {
  const titles = {
    computer: '物理主机详情',
    os_instance: '系统详情',
    service: '服务详情'
  }
  return titles[props.type] || '详情'
})

const drawerSize = computed(() => {
  return props.type === 'os_instance' ? '480px' : '400px'
})

const smartAction = computed(() => store.getSmartServiceAction(props.data))

const handleClose = () => {
  emit('update:modelValue', false)
}

const getComputerCpus = (cid) => store.getComputerCpus(cid)
const getComputerRams = (cid) => store.getComputerRams(cid)
const getComputerDisks = (cid) => store.getComputerDisks(cid)
const getComputerPcieDevices = (cid) => store.getComputerPcieDevices(cid)
const getComputerOsInstances = (cid) => store.getComputerOsInstances(cid)
const getOsServices = (osId) => store.getOsServices(osId)
const getOsInstanceName = (id) => store.getOsInstanceName(id)
const isHttpUrl = (url) => /^https?:\/\//i.test(String(url || '').trim())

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

const selectNode = (type, data) => {
  openDrawer(type, data)
}

const confirmDeleteOs = (os) => {
  ElMessageBox.confirm(`确定要删除系统 "${os.name}" 吗?`, '确认删除', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await store.deleteOsInstance(os.id)
      emit('refresh')
      ElMessage.success('删除成功')
    } catch (e) {
      ElMessage.error('删除失败')
    }
  }).catch(() => {})
}

const handleSmartAction = async () => {
  if (!props.data) return
  const action = smartAction.value
  if (action.mode === 'open') {
    window.open(action.value, '_blank')
    return
  }
  try {
    await store.copyToClipboard(action.value)
    ElMessage.success(`已复制: ${action.value}`)
  } catch {
    ElMessage.error('复制失败')
  }
}

const copyServiceUrl = async () => {
  if (!props.data) return
  const action = store.getSmartServiceAction(props.data)
  const value = action.value || `${props.data.ip_address}:${props.data.port}`
  try {
    await store.copyToClipboard(value)
    ElMessage.success('已复制')
  } catch {
    ElMessage.error('复制失败')
  }
}

const openEditOsDialog = () => {
  emit('open-edit-os', props.data)
}

const openEditServiceDialog = () => {
  emit('open-edit-service', props.data)
}

const confirmDeleteService = () => {
  ElMessageBox.confirm(`确定要删除服务 "${props.data.name}" 吗?`, '确认删除', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await store.deleteService(props.data.id)
      emit('refresh')
      emit('update:modelValue', false)
      ElMessage.success('删除成功')
    } catch (e) {
      ElMessage.error('删除失败')
    }
  }).catch(() => {})
}
</script>

<style scoped>
.detail-container {
  padding: 16px;
}

.info-section {
  display: flex;
  flex-direction: column;
  gap: 6px;
}

.info-row {
  display: flex;
  padding: 8px 12px;
  background: var(--bg-gray-50);
  border-radius: var(--radius-md);
}

.info-row .label {
  width: 70px;
  color: var(--text-secondary);
  font-size: 0.8125rem;
  flex-shrink: 0;
}

.info-row .value {
  flex: 1;
  color: var(--text-primary);
  font-size: 0.8125rem;
}

.info-row .value.ip {
  font-family: var(--font-mono);
  color: var(--primary-color);
}

.section-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-muted);
  margin-bottom: 10px;
  padding-bottom: 8px;
  border-bottom: 1px solid var(--border-light);
}

.section-title .el-button {
  margin-left: auto;
}

.section-title :deep(.i-icon) {
  display: flex;
  align-items: center;
}

.hardware-item {
  display: flex;
  align-items: center;
  padding: 8px 12px;
  background: var(--bg-gray-50);
  border-radius: var(--radius-md);
  transition: background 0.15s;
  margin-bottom: 4px;
}

.hardware-item:hover {
  background: var(--primary-bg, #f0f9ff);
}

.item-content {
  flex: 1;
  cursor: pointer;
}

.item-name {
  font-weight: 500;
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.8125rem;
  color: var(--text-primary);
}

.item-meta {
  font-size: 0.75rem;
  color: var(--text-muted);
  margin-top: 2px;
}

.service-item {
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
  cursor: pointer;
}

.service-item .item-name {
  width: 100%;
}

.service-item .item-meta {
  margin-top: 0;
  padding-left: 0;
}

.col-item {
  flex-direction: column;
  align-items: flex-start;
  gap: 4px;
}

.col-item .item-meta {
  margin-top: 0;
  padding-left: 0;
}

.empty-text {
  padding: 16px;
  text-align: center;
  color: var(--text-muted);
  font-size: 0.8125rem;
}

.os-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
}

.service-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
  padding-top: 16px;
  border-top: 1px solid var(--border-light);
}

.service-actions .el-button {
  border-radius: 6px;
  font-size: 0.8125rem;
}

.service-actions .el-button .el-icon {
  margin-right: 2px;
}

.value.mono {
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Consolas, monospace);
  font-weight: 500;
  color: var(--text-secondary);
  background: var(--bg-gray-100);
  padding: 2px 6px;
  border-radius: 4px;
}

.mono-link {
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Consolas, monospace);
  color: var(--primary-color);
  word-break: break-all;
}
</style>
