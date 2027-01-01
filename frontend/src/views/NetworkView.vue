<template>
  <div class="network-view" v-loading="store.state.loading">
    <div class="view-header">
      <h2 class="page-title">IP列表</h2>
      <div class="header-actions">
        <el-button @click="toggleExpandAll">
          {{ allExpanded ? '折叠全部' : '展开全部' }}
        </el-button>
        <el-button type="primary" @click="openAddGroupDialog">
          <el-icon><Plus /></el-icon>
          添加分组
        </el-button>
      </div>
    </div>

    <div class="filter-bar">
      <el-input v-model="ipFilter" placeholder="搜索IP或主机名..." clearable style="width: 220px">
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <el-select v-model="ipGroupFilter" placeholder="全部分组" clearable style="width: 200px">
        <el-option v-for="g in store.state.ipGroups" :key="g.id" :label="g.name + (g.subnet ? ' (' + g.subnet + ')' : '')" :value="g.id" />
        <el-option v-if="ungroupedGroup && ungroupedGroup.ips.length > 0" label="未分组 IP" value="__ungrouped__" />
      </el-select>
      <el-checkbox v-model="showIdleIps">显示空闲IP</el-checkbox>
    </div>

    <div class="ip-groups">
      <div v-for="group in filteredIpGroups" :key="group.id" class="ip-group">
        <div class="ip-group-header" :class="{ 'is-ungrouped': group.isUngrouped }" @click="toggleGroup(group.id)">
          <div class="ip-group-title">
            <FolderOpen theme="outline" size="16" stroke="currentColor" />
            <span>{{ group.name }}</span>
            <span v-if="!group.isUngrouped" class="ip-group-range">{{ group.startIp }} - {{ group.endIp }}</span>
            <el-tag v-if="group.vlanId" size="small" type="info" effect="plain">VLAN {{ group.vlanId }}</el-tag>
            <el-tag v-if="group.gateway" size="small" type="info" effect="plain">GW {{ group.gateway }}</el-tag>
            <el-tag v-if="group.dns" size="small" type="info" effect="plain">DNS {{ group.dns }}</el-tag>
            <span class="ip-group-count">
              {{ group.isUngrouped ? `${group.usedCount} 项` : `${group.usedCount}/${group.totalCount} 已用` }}
            </span>
            <div v-if="!group.isUngrouped && group.totalCount > 0" class="ip-group-progress" @click.stop>
              <el-progress
                :percentage="getGroupPercent(group)"
                :stroke-width="6"
                :color="getProgressColor(getGroupPercent(group))"
                style="width: 110px"
              />
            </div>
          </div>
          <div class="ip-group-actions" @click.stop>
            <template v-if="!group.isUngrouped">
              <el-button size="small" text @click="editGroup(group)"><el-icon><Edit /></el-icon></el-button>
              <el-button size="small" text type="danger" @click="confirmDeleteGroup(group)"><el-icon><Delete /></el-icon></el-button>
            </template>
            <el-icon v-if="!expandedGroups.includes(group.id)"><ArrowRight /></el-icon>
            <el-icon v-else><ArrowDown /></el-icon>
          </div>
        </div>

        <div v-if="expandedGroups.includes(group.id)">
          <div v-if="group.truncated" class="truncate-hint">
            该分组范围共 {{ group.totalCount }} 个 IP，为保证页面流畅仅展示前 {{ MAX_IPS_PER_GROUP }} 个（已用计数包含整个范围）。
          </div>
          <div class="ip-table-wrapper">
            <table class="ip-table">
              <thead>
                <tr>
                  <th style="width:140px">IP地址</th>
                  <th style="width:220px">主机/名称</th>
                  <th style="width:100px">类型</th>
                  <th>服务 (端口)</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="ip in group.ips" :key="ip.ip" :class="{ idle: !ip.occupied }">
                  <td>
                    <span class="ip-cell" :class="ip.occupied ? 'occupied' : 'idle'">{{ ip.ip }}</span>
                  </td>
                  <td>
                    <span v-if="ip.hostName" class="host-link" @click="navigateToIp(ip)">{{ ip.hostName }}</span>
                    <span v-else class="empty-dash">—</span>
                  </td>
                  <td><el-tag size="small" :type="ip.tagType">{{ ip.typeName }}</el-tag></td>
                  <td>
                    <div class="service-tags">
                      <span
                        v-for="svc in ip.services"
                        :key="svc.id"
                        class="service-tag"
                        :style="{ background: svc.bgColor }"
                        @click="openDrawer('service', svc)"
                      >
                        {{ svc.name }}:{{ svc.port }}
                      </span>
                      <span v-if="ip.occupied" class="add-service-btn" @click="openAddServiceForIp(ip)">+ 添加</span>
                    </div>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      </div>
      <el-empty v-if="filteredIpGroups.length === 0" description="暂无IP数据" />
    </div>

    <!-- IP Group Dialog -->
    <el-dialog v-model="showDialog" :title="editingGroup ? '编辑分组' : '添加分组'" width="500px">
      <el-form ref="groupFormRef" :model="form" :rules="groupFormRules" label-width="80px">
        <el-form-item label="分组名称" prop="name">
          <el-input v-model="form.name" placeholder="如 网络设备" />
        </el-form-item>
        <el-form-item label="子网" prop="subnet">
          <el-input v-model="form.subnet" placeholder="如 192.168.1.0/24" />
        </el-form-item>
        <el-form-item label="起始IP" prop="startIp">
          <el-input v-model="form.startIp" placeholder="如 192.168.1.1" />
        </el-form-item>
        <el-form-item label="结束IP" prop="endIp">
          <el-input v-model="form.endIp" placeholder="如 192.168.1.30" />
        </el-form-item>
        <el-form-item label="VLAN ID" prop="vlanId">
          <el-input v-model="form.vlanId" placeholder="如 10" />
        </el-form-item>
        <el-form-item label="网关" prop="gateway">
          <el-input v-model="form.gateway" placeholder="如 192.168.1.1" />
        </el-form-item>
        <el-form-item label="DNS" prop="dns">
          <el-input v-model="form.dns" placeholder="如 223.5.5.5, 114.114.114.114" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="saveGroup">保存</el-button>
      </template>
    </el-dialog>

    <!-- Add Service Dialog -->
    <el-dialog v-model="showServiceDialog" title="添加服务" width="520px">
      <el-form ref="serviceFormRef" :model="serviceForm" :rules="serviceFormRules" label-width="80px">
        <el-form-item label="服务名称" prop="name">
          <el-input v-model="serviceForm.name" placeholder="如 Nginx" />
        </el-form-item>
        <el-form-item label="服务类型" prop="type">
          <el-select v-model="serviceForm.type" placeholder="选择类型" style="width: 100%" clearable>
            <el-option v-for="t in serviceTypeOptions" :key="t?.name" :label="t?.name" :value="t?.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="所属系统" prop="osInstanceId">
          <el-select v-model="serviceForm.osInstanceId" placeholder="选择系统" style="width: 100%">
            <el-option
              v-for="os in store.state.allOsInstances"
              :key="os?.id"
              :label="os?.name + ' (' + os?.computerName + ')'"
              :value="os?.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="协议" prop="protocol">
          <el-select v-model="serviceForm.protocol" placeholder="选择协议" style="width: 100%" @change="handleServiceProtocolChange">
            <el-option v-for="p in protocolOptions" :key="p?.name" :label="p?.name?.toUpperCase()" :value="p?.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="IP地址" prop="ip_address">
          <div class="ip-input-row">
            <el-input v-model="serviceForm.ip_address" placeholder="如 192.168.1.1" style="flex: 1" />
            <el-popover v-model:visible="serviceIpPopoverVisible" placement="bottom-end" :width="240" trigger="click">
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
                    @click="assignFreeServiceIp(g.id)"
                  >
                    {{ g.name }} ({{ g.startIp }} - {{ g.endIp }})
                  </el-button>
                </template>
              </div>
            </el-popover>
          </div>
          <div v-if="serviceIpOccupiedWarning" class="ip-warning">
            注意：该 IP 已被「{{ serviceIpOccupiedWarning }}」使用
          </div>
        </el-form-item>
        <el-form-item label="端口" prop="port">
          <el-input-number v-model="serviceForm.port" :min="1" :max="65535" style="width: 100%" />
        </el-form-item>
        <el-form-item label="描述" prop="description">
          <el-input v-model="serviceForm.description" type="textarea" rows="2" placeholder="服务描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showServiceDialog = false">取消</el-button>
        <el-button type="primary" @click="saveService">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, inject, watch, nextTick } from 'vue'
import { Plus, Search, Edit, Delete, ArrowRight, ArrowDown } from '@element-plus/icons-vue'
import { FolderOpen } from '@icon-park/vue-next'
import { useAppStore } from '../stores/app'
import { ElMessage, ElMessageBox } from 'element-plus'

const store = useAppStore()
const openDrawer = inject('openDrawer')

const MAX_IPS_PER_GROUP = 1024

// 静态映射表，避免循环内重复创建
const OS_TYPE_TAG_MAP = { 'PVE': 'warning', 'LXC': 'info', 'VM': '', 'Linux': 'success', 'Windows': 'danger' }
const IP_TYPE_TAG_MAP = { computer: '', os_instance: 'success', service: 'warning', service_only: 'warning', idle: 'info' }

const getServiceTypeColor = (typeName) => {
  if (!typeName) return '#94a3b8'
  const config = store.state.typeConfigs.find(t => t.category === 'service_type' && t.name === typeName)
  if (config?.color) {
    return config.color
  }
  return '#94a3b8'
}

const ipFilter = ref('')
const ipGroupFilter = ref('')
const showIdleIps = ref(false)
const expandedGroups = ref([])
const userManuallyCollapsedAll = ref(false)
const showDialog = ref(false)
const editingGroup = ref(null)
const showServiceDialog = ref(false)
const serviceForm = ref({
  name: '',
  type: '',
  osInstanceId: null,
  protocol: 'http',
  ip_address: '',
  port: null,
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

const form = ref({
  name: '',
  subnet: '192.168.1.0/24',
  startIp: '',
  endIp: '',
  vlanId: '',
  gateway: '',
  dns: ''
})

const groupFormRef = ref(null)

const getGroupPercent = (group) => {
  if (!group?.totalCount) return 0
  return Math.min(100, Math.round((group.usedCount / group.totalCount) * 100))
}

const getProgressColor = (percent) => {
  if (percent >= 90) return '#ef4444'
  if (percent >= 70) return '#f59e0b'
  return '#036ea0'
}

const isValidIp = (ip) => {
  if (!ip || typeof ip !== 'string') return false
  const trimmed = ip.trim()
  if (!/^(\d{1,3}\.){3}\d{1,3}$/.test(trimmed)) return false
  return trimmed.split('.').every(p => {
    const num = Number(p)
    return num >= 0 && num <= 255
  })
}

const groupFormRules = {
  name: [{ required: true, message: '请输入分组名称', trigger: 'blur' }],
  startIp: [
    { required: true, message: '请输入起始 IP', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (!isValidIp(value)) {
          callback(new Error('请输入有效的 IPv4 地址'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ],
  endIp: [
    { required: true, message: '请输入结束 IP', trigger: 'blur' },
    {
      validator: (_rule, value, callback) => {
        if (!isValidIp(value)) {
          callback(new Error('请输入有效的 IPv4 地址'))
        } else if (isValidIp(form.value.startIp) && ipToNum(form.value.startIp) > ipToNum(value)) {
          callback(new Error('结束 IP 不能小于起始 IP'))
        } else {
          callback()
        }
      },
      trigger: 'blur'
    }
  ]
}

const ipToNum = (ip) => {
  if (!isValidIp(ip)) return NaN
  const parts = ip.trim().split('.').map(Number)
  return (((parts[0] << 24) >>> 0) + (parts[1] << 16) + (parts[2] << 8) + parts[3]) >>> 0
}

const numToIp = (num) => {
  return [
    (num >>> 24) & 255,
    (num >>> 16) & 255,
    (num >>> 8) & 255,
    num & 255
  ].join('.')
}

const ipMaps = computed(() => {
  const osInstanceByIp = new Map()
  const osInstanceById = new Map()
  const allOccupiedIps = new Set()

  store.state.allOsInstances.forEach(os => {
    osInstanceById.set(os.id, os)
    if (os.ipAddress) {
      const ip = os.ipAddress.trim()
      osInstanceByIp.set(ip, os)
      allOccupiedIps.add(ip)
    }
  })

  const servicesByIp = new Map()
  store.state.services.forEach(s => {
    if (s.ip_address) {
      const ip = s.ip_address.trim()
      if (!servicesByIp.has(ip)) {
        servicesByIp.set(ip, [])
      }
      servicesByIp.get(ip).push(s)
      allOccupiedIps.add(ip)
    }
  })

  return { osInstanceByIp, osInstanceById, servicesByIp, allOccupiedIps }
})

const buildIpEntry = (ipStr, osInstanceByIp, osInstanceById, servicesByIp) => {
  const osInstance = osInstanceByIp.get(ipStr)
  const ipServices = servicesByIp.get(ipStr) || []

  let hostName = osInstance?.name || ''
  if (!hostName && ipServices.length > 0) {
    const firstSvc = ipServices[0]
    const hostOs = osInstanceByIp.get(firstSvc.ip_address?.trim()) || osInstanceById.get(firstSvc.osInstanceId)
    hostName = hostOs?.computerName || hostOs?.name || firstSvc.name || ''
  }

  const isOs = !!osInstance
  const hasService = ipServices.length > 0
  const ipType = isOs ? 'os_instance' : (hasService ? 'service_only' : 'idle')

  let tagType = 'info'
  if (isOs && osInstance.type) {
    tagType = OS_TYPE_TAG_MAP[osInstance.type] || ''
  } else {
    tagType = IP_TYPE_TAG_MAP[ipType] || 'info'
  }

  const processedServices = ipServices.map(svc => ({
    ...svc,
    bgColor: getServiceTypeColor(svc.type)
  }))

  return {
    ip: ipStr,
    hostName,
    type: ipType,
    osType: osInstance?.type || '',
    refId: osInstance?.id || (hasService ? ipServices[0].osInstanceId : null),
    occupied: isOs || hasService,
    entity: osInstance || null,
    services: processedServices,
    typeName: isOs ? (osInstance.type || 'OS') : (hasService ? '服务' : '空闲'),
    tagType
  }
}

const ipGroupData = computed(() => {
  const { osInstanceByIp, osInstanceById, servicesByIp, allOccupiedIps } = ipMaps.value
  const validRanges = []

  const groups = store.state.ipGroups.map(group => {
    const startNum = ipToNum(group.startIp)
    const endNum = ipToNum(group.endIp)

    // Skip invalid IP ranges
    if (isNaN(startNum) || isNaN(endNum) || startNum > endNum) {
      return {
        ...group,
        ips: [],
        usedCount: 0,
        totalCount: 0,
        truncated: false
      }
    }

    validRanges.push({ startNum, endNum })
    const totalCount = endNum - startNum + 1
    const truncated = totalCount > MAX_IPS_PER_GROUP
    const renderEndNum = truncated ? startNum + MAX_IPS_PER_GROUP - 1 : endNum

    const ips = []
    for (let i = startNum; i <= renderEndNum; i++) {
      ips.push(buildIpEntry(numToIp(i), osInstanceByIp, osInstanceById, servicesByIp))
    }

    // Count occupied IPs across the entire range even if truncated
    let usedCount = 0
    if (truncated) {
      allOccupiedIps.forEach(ipStr => {
        const n = ipToNum(ipStr)
        if (!isNaN(n) && n >= startNum && n <= endNum) {
          usedCount++
        }
      })
    } else {
      usedCount = ips.filter(ip => ip.occupied).length
    }

    return {
      ...group,
      ips,
      usedCount,
      totalCount,
      truncated
    }
  })

  // Build ungrouped fallback section
  const ungroupedIps = []
  allOccupiedIps.forEach(ipStr => {
    const n = ipToNum(ipStr)
    const inAnyGroup = !isNaN(n) && validRanges.some(r => n >= r.startNum && n <= r.endNum)
    if (!inAnyGroup) {
      ungroupedIps.push(buildIpEntry(ipStr, osInstanceByIp, osInstanceById, servicesByIp))
    }
  })

  ungroupedIps.sort((a, b) => {
    const na = ipToNum(a.ip)
    const nb = ipToNum(b.ip)
    if (isNaN(na) && isNaN(nb)) return a.ip.localeCompare(b.ip)
    if (isNaN(na)) return 1
    if (isNaN(nb)) return -1
    return na - nb
  })

  const ungroupedGroup = {
    id: '__ungrouped__',
    name: '未分组 IP',
    isUngrouped: true,
    ips: ungroupedIps,
    usedCount: ungroupedIps.length,
    totalCount: ungroupedIps.length,
    truncated: false
  }

  return { groups, ungroupedGroup }
})

const ungroupedGroup = computed(() => ipGroupData.value.ungroupedGroup)

const allDisplayGroupIds = computed(() => {
  const ids = store.state.ipGroups.map(g => g.id)
  if (ungroupedGroup.value.ips.length > 0) {
    ids.push('__ungrouped__')
  }
  return ids
})

const filteredIpGroups = computed(() => {
  const { groups: baseGroups, ungroupedGroup: ungrouped } = ipGroupData.value
  let groups = ungrouped.ips.length > 0 ? [...baseGroups, ungrouped] : [...baseGroups]

  if (ipGroupFilter.value) {
    groups = groups.filter(g => g.id === ipGroupFilter.value)
  }
  if (!showIdleIps.value) {
    groups = groups.map(g => ({
      ...g,
      ips: g.ips.filter(ip => ip.occupied)
    })).filter(g => g.ips.length > 0)
  }
  if (ipFilter.value) {
    const q = ipFilter.value.toLowerCase()
    groups = groups.map(g => ({
      ...g,
      ips: g.ips.filter(ip => ip.ip.toLowerCase().includes(q) || (ip.hostName && ip.hostName.toLowerCase().includes(q)))
    })).filter(g => g.ips.length > 0)
  }
  return groups
})

const allExpanded = computed(() => {
  const ids = allDisplayGroupIds.value
  return ids.length > 0 && ids.every(id => expandedGroups.value.includes(id))
})

const toggleGroup = (id) => {
  const idx = expandedGroups.value.indexOf(id)
  if (idx > -1) {
    expandedGroups.value.splice(idx, 1)
    if (expandedGroups.value.length === 0) {
      userManuallyCollapsedAll.value = true
    }
  } else {
    expandedGroups.value.push(id)
    userManuallyCollapsedAll.value = false
  }
}

const toggleExpandAll = () => {
  if (allExpanded.value) {
    expandedGroups.value = []
    userManuallyCollapsedAll.value = true
  } else {
    expandedGroups.value = [...allDisplayGroupIds.value]
    userManuallyCollapsedAll.value = false
  }
}

const serviceFormRef = ref(null)
const serviceIpPopoverVisible = ref(false)

const serviceFormRules = {
  name: [{ required: true, message: '请输入服务名称', trigger: 'blur' }],
  osInstanceId: [{ required: true, message: '请选择所属系统', trigger: 'change' }],
  protocol: [{ required: true, message: '请选择协议', trigger: 'change' }],
  ip_address: [{ required: true, message: '请输入 IP 地址', trigger: 'blur' }],
  port: [
    { required: true, message: '请输入端口', trigger: 'change' },
    {
      validator: (_rule, value, callback) => {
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

const serviceIpOccupiedWarning = computed(() => {
  const ip = serviceForm.value.ip_address?.trim()
  if (!ip || typeof store.isIpOccupied !== 'function') return null
  return store.isIpOccupied(ip, 'service', null)
})

const assignFreeServiceIp = (groupId) => {
  if (typeof store.suggestNextFreeIp !== 'function') {
    ElMessage.warning('自动分配功能暂不可用')
    return
  }
  const ip = store.suggestNextFreeIp(groupId)
  if (ip) {
    serviceForm.value.ip_address = ip
    serviceIpPopoverVisible.value = false
    ElMessage.success(`已分配空闲 IP: ${ip}`)
  } else {
    ElMessage.warning('该分组内没有可用空闲 IP')
  }
}

const navigateToIp = (ip) => {
  if ((ip.type === 'os_instance' || ip.type === 'service_only') && ip.refId != null) {
    const os = store.getOsInstanceById(ip.refId)
    if (os) openDrawer('os_instance', os)
  }
}

const handleServiceProtocolChange = (protocol) => {
  if (typeof store.getDefaultPortForProtocol === 'function') {
    const defaultPort = store.getDefaultPortForProtocol(protocol)
    if (defaultPort != null) {
      serviceForm.value.port = defaultPort
    }
  }
}

const openAddServiceForIp = (ip) => {
  serviceForm.value = {
    name: '',
    type: '',
    osInstanceId: ip.refId || null,
    protocol: 'http',
    ip_address: ip.ip,
    port: typeof store.getDefaultPortForProtocol === 'function' ? (store.getDefaultPortForProtocol('http') ?? 80) : 80,
    description: ''
  }
  showServiceDialog.value = true
  nextTick(() => serviceFormRef.value?.clearValidate())
}

const saveService = async () => {
  if (serviceFormRef.value) {
    try {
      await serviceFormRef.value.validate()
    } catch {
      return
    }
  } else if (!serviceForm.value.name || !serviceForm.value.osInstanceId) {
    ElMessage.warning('请填写服务名称和选择系统')
    return
  }
  try {
    await store.saveService(serviceForm.value.osInstanceId, {
      name: serviceForm.value.name,
      type: serviceForm.value.type,
      protocol: serviceForm.value.protocol,
      ip_address: serviceForm.value.ip_address,
      port: serviceForm.value.port,
      description: serviceForm.value.description
    })
    showServiceDialog.value = false
    store.loadData()
    ElMessage.success('添加成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || e.message || '添加失败')
  }
}

const openAddGroupDialog = () => {
  editingGroup.value = null
  resetForm()
  showDialog.value = true
  nextTick(() => groupFormRef.value?.clearValidate())
}

const editGroup = (group) => {
  editingGroup.value = group
  form.value = {
    name: group.name,
    subnet: group.subnet || '',
    startIp: group.startIp,
    endIp: group.endIp,
    vlanId: group.vlanId || '',
    gateway: group.gateway || '',
    dns: group.dns || ''
  }
  showDialog.value = true
  nextTick(() => groupFormRef.value?.clearValidate())
}

const confirmDeleteGroup = (group) => {
  ElMessageBox.confirm(`确定要删除分组 "${group.name}" 吗?`, '确认删除', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await store.deleteIpGroup(group.id)
      ElMessage.success('删除成功')
    } catch (e) {
      ElMessage.error(e.response?.data?.error || e.message || '删除失败')
    }
  }).catch(() => {})
}

const saveGroup = async () => {
  if (groupFormRef.value) {
    try {
      await groupFormRef.value.validate()
    } catch {
      return
    }
  } else {
    if (!form.value.name?.trim() || !isValidIp(form.value.startIp) || !isValidIp(form.value.endIp)) {
      ElMessage.warning('请填写分组名称和有效的起始/结束 IPv4 地址')
      return
    }
    if (ipToNum(form.value.startIp) > ipToNum(form.value.endIp)) {
      ElMessage.warning('起始 IP 不能大于结束 IP')
      return
    }
  }
  try {
    await store.saveIpGroup(form.value, editingGroup.value?.id)
    showDialog.value = false
    editingGroup.value = null
    resetForm()
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || e.message || '保存失败')
  }
}

const resetForm = () => {
  form.value = {
    name: '',
    subnet: '192.168.1.0/24',
    startIp: '',
    endIp: '',
    vlanId: '',
    gateway: '',
    dns: ''
  }
}

// 异步加载完成后自动展开第一个分组（仅当未手动全部折叠时）
watch(
  () => store.state.ipGroups.length,
  (len) => {
    if (len > 0 && expandedGroups.value.length === 0 && !userManuallyCollapsedAll.value) {
      expandedGroups.value = [store.state.ipGroups[0].id]
    }
  },
  { immediate: true }
)
</script>

<style scoped>
.network-view {
  padding: 0;
}

.view-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 16px;
  flex-wrap: wrap;
  gap: 12px;
}

.page-title {
  margin: 0;
  display: flex;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 10px;
  align-items: center;
}

.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 16px;
  align-items: center;
}

.ip-groups {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.ip-group {
  background: var(--bg-white, #ffffff);
  border: 1px solid var(--border-light, #e4e7ed);
  border-radius: var(--radius-lg, 8px);
  overflow: hidden;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.03);
  transition: box-shadow 0.3s ease;
}

.ip-group:hover {
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.06);
}

.ip-group-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  background: var(--bg-gray-50);
  color: var(--text-primary);
  border-left: 4px solid var(--primary-color, #036ea0);
  border-bottom: 1px solid var(--border-light);
  cursor: pointer;
  transition: background-color 0.2s;
}

.ip-group-header.is-ungrouped {
  border-left-color: var(--text-muted);
}

.ip-group-header:hover {
  background: var(--bg-gray-100);
}

.ip-group-title {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  font-weight: 600;
  font-size: 0.9rem;
  color: var(--text-primary);
}

.ip-group-range {
  opacity: 0.7;
  font-size: 12px;
  font-weight: 400;
}

.ip-group-title :deep(.i-icon) {
  display: flex;
  align-items: center;
}

.ip-group-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}

.ip-group-count {
  background: var(--bg-gray-200);
  color: var(--text-secondary);
  padding: 2px 8px;
  border-radius: 12px;
  font-size: 0.75rem;
  font-weight: 500;
}

.ip-group-progress {
  display: inline-flex;
  align-items: center;
  margin-left: 4px;
}

.truncate-hint {
  padding: 8px 16px;
  font-size: 12px;
  color: var(--warning-color);
  background: var(--warning-bg);
  border-bottom: 1px solid var(--warning-border);
}

.ip-table-wrapper {
  overflow-x: auto;
}

.ip-table {
  width: 100%;
  min-width: 640px;
  border-collapse: collapse;
  table-layout: fixed;
}

.ip-table th,
.ip-table td {
  padding: 10px 16px;
  text-align: left;
  border-bottom: 1px solid var(--border-light);
  font-size: 0.8125rem;
}

.ip-table th {
  background: var(--bg-white);
  font-weight: 500;
  font-size: 0.75rem;
  color: var(--text-muted);
}

.ip-table tr:hover td {
  background: var(--bg-gray-50);
}

.ip-table tr:last-child td {
  border-bottom: none;
}

.empty-dash {
  color: var(--text-muted);
}

.header-actions :deep(.i-icon) {
  display: flex;
  align-items: center;
}

.ip-cell {
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Consolas, monospace);
  font-size: 0.8125rem;
}

.ip-cell.occupied {
  color: var(--text-secondary);
  background-color: var(--bg-gray-100);
  padding: 3px 6px;
  border-radius: 4px;
  border: 1px solid var(--border-color);
  display: inline-block;
  line-height: 1;
}

.ip-cell.idle {
  color: var(--text-muted);
}

.host-link {
  color: var(--text-primary);
  cursor: pointer;
  font-weight: 500;
}

.host-link:hover {
  color: var(--primary-color);
  text-decoration: underline;
}

.service-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  align-items: center;
}

.service-tag {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  color: white;
  cursor: pointer;
  font-weight: 500;
  line-height: 1;
  box-sizing: border-box;
}

.service-tag:hover {
  opacity: 0.85;
  transform: translateY(-1px);
}

.add-service-btn {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  background: var(--bg-gray-50);
  color: var(--text-muted);
  border: 1px dashed var(--border-color);
  cursor: pointer;
  line-height: 1;
  transition: all 0.2s;
}

.add-service-btn:hover {
  background: var(--primary-bg);
  color: var(--primary-color, #036ea0);
  border-color: var(--primary-color, #036ea0);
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

.ip-warning {
  font-size: 12px;
  color: #e6a23c;
  margin-top: 4px;
  line-height: 1.4;
}
</style>