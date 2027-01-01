<template>
  <div v-if="!store.state.authChecked" class="auth-loading" v-loading="true" />

  <div v-else-if="store.state.authEnabled && !store.state.authenticated" class="login-screen">
    <div class="login-card">
      <div class="login-brand">
        <Computer theme="outline" size="28" stroke="currentColor" />
        <h1>HomeLab 硬件资产</h1>
      </div>
      <p class="login-subtitle">请输入访问密码以继续</p>
      <el-form @submit.prevent="handleLogin">
        <el-form-item>
          <el-input
            v-model="loginPassword"
            type="password"
            show-password
            placeholder="访问密码"
            size="large"
            autofocus
          />
        </el-form-item>
        <div v-if="loginError" class="login-error">{{ loginError }}</div>
        <el-button
          type="primary"
          size="large"
          :loading="loginLoading"
          style="width: 100%; margin-top: 8px"
          @click="handleLogin"
        >
          登录
        </el-button>
      </el-form>
    </div>
  </div>

  <div v-else class="app-layout">
    <GlobalHeader @search="handleSearch" />
    <div class="app-body">
      <SideNav />
      <main class="main-content">
        <router-view v-slot="{ Component }">
          <component :is="Component" />
        </router-view>
      </main>
    </div>
    <DetailDrawer
      v-model="drawerVisible"
      :type="drawerType"
      :data="drawerData"
      @refresh="handleRefresh"
      @open-add-os="openAddOsDialog"
      @open-edit-os="openEditOsDialog"
      @open-add-service="openAddServiceDialog"
      @open-edit-service="openEditServiceDialog"
    />

    <!-- 添加系统对话框 -->
    <el-dialog v-model="showAddOsDialog" title="添加系统" width="520px">
      <el-form label-width="90px">
        <el-form-item label="系统名称" required>
          <el-input v-model="osForm.name" placeholder="如 OpenWrt-主路由" />
        </el-form-item>
        <el-form-item label="系统类型" required>
          <el-select v-model="osForm.os_type" placeholder="选择类型" style="width: 100%">
            <el-option v-for="t in osTypeOptions" :key="t?.name || t?.id" :label="t?.name || '未知'" :value="t?.name || ''" />
          </el-select>
        </el-form-item>
        <el-form-item label="父系统">
          <el-select v-model="osForm.parent_os_id" placeholder="无（顶级系统）" clearable style="width: 100%">
            <el-option v-for="h in hostOptions" :key="h.id" :label="h.name + (h.parentOsId ? '' : ' (Host)')" :value="h.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="IP地址">
          <div class="ip-input-row">
            <el-input v-model="osForm.ip_address" placeholder="如 192.168.1.1" />
            <el-button
              v-if="store.state.ipGroups.length > 0"
              size="small"
              @click="assignFreeIp(osForm)"
            >
              自动分配空闲IP
            </el-button>
          </div>
          <div v-if="addOsIpWarning" class="ip-warning">该 IP 已被 {{ addOsIpWarning }} 占用</div>
        </el-form-item>
        <el-form-item label="端口">
          <el-input-number v-model="osForm.port" :min="1" :max="65535" placeholder="可选" style="width: 100%" />
        </el-form-item>
        <el-form-item label="MAC地址">
          <el-input v-model="osForm.mac_address" placeholder="如 00:00:00:00:00:00" />
        </el-form-item>
        <el-form-item label="PCIe直通">
          <el-input v-model="osForm.pcie_passthrough" placeholder="如 RTX 3060, HBA卡" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="osForm.notes" type="textarea" rows="2" placeholder="备注信息" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showAddOsDialog = false">取消</el-button>
        <el-button type="primary" @click="saveOsInstance">保存</el-button>
      </template>
    </el-dialog>

    <!-- 编辑系统对话框 -->
    <el-dialog v-model="showEditOsDialog" title="编辑系统" width="520px">
      <el-form label-width="90px">
        <el-form-item label="系统名称" required>
          <el-input v-model="editOsForm.name" placeholder="如 OpenWrt-主路由" />
        </el-form-item>
        <el-form-item label="系统类型" required>
          <el-select v-model="editOsForm.os_type" placeholder="选择类型" style="width: 100%">
            <el-option v-for="t in osTypeOptions" :key="t?.name || t?.id" :label="t?.name || '未知'" :value="t?.name || ''" />
          </el-select>
        </el-form-item>
        <el-form-item label="父系统">
          <el-select v-model="editOsForm.parent_os_id" placeholder="无（顶级系统）" clearable style="width: 100%">
            <el-option v-for="h in editHostOptions" :key="h.id" :label="h.name + (h.parentOsId ? '' : ' (Host)')" :value="h.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="IP地址">
          <div class="ip-input-row">
            <el-input v-model="editOsForm.ip_address" placeholder="如 192.168.1.1" />
            <el-button
              v-if="store.state.ipGroups.length > 0"
              size="small"
              @click="assignFreeIp(editOsForm)"
            >
              自动分配空闲IP
            </el-button>
          </div>
          <div v-if="editOsIpWarning" class="ip-warning">该 IP 已被 {{ editOsIpWarning }} 占用</div>
        </el-form-item>
        <el-form-item label="端口">
          <el-input-number v-model="editOsForm.port" :min="1" :max="65535" placeholder="可选" style="width: 100%" />
        </el-form-item>
        <el-form-item label="MAC地址">
          <el-input v-model="editOsForm.mac_address" placeholder="如 00:00:00:00:00:00" />
        </el-form-item>
        <el-form-item label="PCIe直通">
          <el-input v-model="editOsForm.pcie_passthrough" placeholder="如 RTX 3060, HBA卡" />
        </el-form-item>
        <el-form-item label="备注">
          <el-input v-model="editOsForm.notes" type="textarea" rows="2" placeholder="备注信息" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showEditOsDialog = false">取消</el-button>
        <el-button type="primary" @click="saveEditOsInstance">保存</el-button>
      </template>
    </el-dialog>

    <!-- 添加/编辑服务对话框 -->
    <el-dialog v-model="showServiceDialog" :title="serviceForm.id ? '编辑服务' : '添加服务'" width="520px">
      <el-form label-width="80px">
        <el-form-item label="服务名" required>
          <el-input v-model="serviceForm.name" placeholder="如 HomeAssistant" />
        </el-form-item>
        <el-form-item label="类型">
          <el-select v-model="serviceForm.type" placeholder="选择类型" style="width:100%" clearable>
            <el-option v-for="t in serviceTypeOptions" :key="t?.name" :label="t?.name" :value="t?.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="协议">
          <el-select v-model="serviceForm.protocol" placeholder="选择协议" style="width:100%" @change="handleServiceProtocolChange">
            <el-option v-for="p in protocolOptions" :key="p?.name" :label="p?.name?.toUpperCase()" :value="p?.name" />
          </el-select>
        </el-form-item>
        <el-form-item label="宿主" required>
          <el-select v-model="serviceForm.osInstanceId" placeholder="选择宿主系统" style="width:100%" @change="handleServiceHostChange">
            <el-option v-for="os in store.state.allOsInstances" :key="os?.id" :label="os?.name + ' (' + os?.computerName + ')'" :value="os?.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="IP地址">
          <div class="ip-input-row">
            <el-input v-model="serviceForm.ip_address" placeholder="如 192.168.1.50" />
            <el-button
              v-if="store.state.ipGroups.length > 0"
              size="small"
              @click="assignFreeIp(serviceForm)"
            >
              自动分配空闲IP
            </el-button>
          </div>
          <div v-if="serviceIpWarning" class="ip-warning">该 IP 已被 {{ serviceIpWarning }} 占用</div>
        </el-form-item>
        <el-form-item label="端口">
          <el-input-number v-model="serviceForm.port" :min="1" :max="65535" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="serviceForm.description" type="textarea" rows="2" placeholder="服务描述" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showServiceDialog = false">取消</el-button>
        <el-button type="primary" @click="saveServiceForm">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, watch, provide, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Computer } from '@icon-park/vue-next'
import GlobalHeader from './components/GlobalHeader.vue'
import SideNav from './components/SideNav.vue'
import DetailDrawer from './components/DetailDrawer.vue'
import { createAppStore } from './stores/app'

const store = createAppStore()

// Apply saved theme immediately to avoid flash
if (typeof document !== 'undefined') {
  const savedTheme = localStorage.getItem('homelab-theme')
  if (savedTheme === 'dark' || savedTheme === 'light') {
    document.documentElement.dataset.theme = savedTheme
  }
}

// Login state
const loginPassword = ref('')
const loginError = ref('')
const loginLoading = ref(false)

onMounted(async () => {
  await store.checkAuth()
  if (!store.state.authEnabled || store.state.authenticated) {
    await store.loadData()
  }
})

const handleLogin = async () => {
  if (!loginPassword.value) {
    loginError.value = '请输入密码'
    return
  }
  loginLoading.value = true
  loginError.value = ''
  try {
    await store.login(loginPassword.value)
    loginPassword.value = ''
    ElMessage.success('登录成功')
  } catch (e) {
    loginError.value = e.response?.data?.error || '密码错误'
  } finally {
    loginLoading.value = false
  }
}

// Drawer state (reactively derived from latest store state)
const drawerVisible = ref(false)
const drawerType = ref('')
const drawerId = ref(null)

const drawerData = computed(() => {
  if (!drawerType.value || drawerId.value == null) return null
  if (drawerType.value === 'computer') {
    return store.state.computers.find(c => c.id === drawerId.value) || null
  }
  if (drawerType.value === 'os_instance') {
    return store.getOsInstanceById(drawerId.value) || null
  }
  if (drawerType.value === 'service') {
    return store.state.services.find(s => s.id === drawerId.value) || null
  }
  return null
})

watch(drawerData, (val) => {
  if (drawerVisible.value && !val) {
    drawerVisible.value = false
  }
})

// 添加系统对话框状态
const showAddOsDialog = ref(false)
const osForm = ref({
  name: '',
  os_type: '',
  parent_os_id: null,
  ip_address: '',
  port: null,
  mac_address: '',
  pcie_passthrough: '',
  notes: ''
})
const addOsTargetComputerId = ref(null)

// 编辑系统对话框状态
const showEditOsDialog = ref(false)
const editOsForm = ref({
  id: null,
  name: '',
  os_type: '',
  parent_os_id: null,
  ip_address: '',
  port: null,
  mac_address: '',
  pcie_passthrough: '',
  notes: ''
})
const editOsTargetComputerId = ref(null)

// 添加/编辑服务对话框状态
const showServiceDialog = ref(false)
const serviceForm = ref({
  id: null,
  name: '',
  type: '',
  protocol: 'http',
  ip_address: '',
  port: 80,
  osInstanceId: null,
  description: ''
})

const osTypeOptions = computed(() => {
  const configs = store.osTypeConfigs
  if (Array.isArray(configs)) return configs
  if (configs?.value && Array.isArray(configs.value)) return configs.value
  return []
})

const hostOptions = computed(() => {
  if (!addOsTargetComputerId.value) return []
  return store.getComputerOsInstances(addOsTargetComputerId.value)
})

const editHostOptions = computed(() => {
  if (!editOsTargetComputerId.value) return []
  const excluded = new Set()
  if (editOsForm.value.id != null) {
    const collectDescendants = (id) => {
      excluded.add(id)
      store.state.allOsInstances
        .filter(o => o.parentOsId === id)
        .forEach(child => {
          if (!excluded.has(child.id)) collectDescendants(child.id)
        })
    }
    collectDescendants(editOsForm.value.id)
  }
  return store.getComputerOsInstances(editOsTargetComputerId.value)
    .filter(os => !excluded.has(os.id))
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

const addOsIpWarning = computed(() => store.isIpOccupied(osForm.value.ip_address))
const editOsIpWarning = computed(() => store.isIpOccupied(editOsForm.value.ip_address, 'os_instance', editOsForm.value.id))
const serviceIpWarning = computed(() => store.isIpOccupied(serviceForm.value.ip_address, 'service', serviceForm.value.id))

const assignFreeIp = (targetForm) => {
  let freeIp = null
  for (const g of store.state.ipGroups) {
    const candidate = store.suggestNextFreeIp(g.id)
    if (candidate) {
      freeIp = candidate
      break
    }
  }
  if (freeIp) {
    targetForm.ip_address = freeIp
    ElMessage.success(`已分配空闲 IP: ${freeIp}`)
  } else {
    ElMessage.warning('当前 IP 分组内没有可用空闲 IP')
  }
}

const openDrawer = (type, data) => {
  drawerType.value = type
  drawerId.value = data?.id ?? null
  drawerVisible.value = true
}

const handleRefresh = () => {
  store.loadData()
}

const handleSearch = ({ type, data }) => {
  if (type === 'computer') {
    openDrawer('computer', store.state.computers.find(c => c.id === data.id) || data)
  } else if (type === 'os_instance') {
    openDrawer('os_instance', store.getOsInstanceById(data.id) || data)
  } else if (type === 'service') {
    openDrawer('service', store.state.services.find(s => s.id === data.id) || data)
  } else if (type === 'cpu' || type === 'ram' || type === 'disk' || type === 'pcie') {
    if (data.computerId) {
      openDrawer('computer', store.state.computers.find(c => c.id === data.computerId) || { id: data.computerId })
    } else {
      ElMessage.info(type === 'pcie' ? '该PCIe设备未分配到任何主机' : '该硬件未分配到任何主机')
    }
  }
}

const openAddOsDialog = (payload) => {
  const computerId = typeof payload === 'object' && payload !== null ? payload.computerId : payload
  const parentOsId = typeof payload === 'object' && payload !== null ? (payload.parentOsId ?? null) : null
  addOsTargetComputerId.value = computerId
  osForm.value = {
    name: '',
    os_type: osTypeOptions.value[0]?.name || 'Linux',
    parent_os_id: parentOsId,
    ip_address: '',
    port: null,
    mac_address: '',
    pcie_passthrough: '',
    notes: ''
  }
  showAddOsDialog.value = true
}

const openEditOsDialog = (osData) => {
  editOsTargetComputerId.value = osData.computerId
  editOsForm.value = {
    id: osData.id,
    name: osData.name,
    os_type: osData.type,
    parent_os_id: osData.parentOsId,
    ip_address: osData.ipAddress || '',
    port: osData.port ?? null,
    mac_address: osData.macAddress || '',
    pcie_passthrough: osData.pciePassthrough || '',
    notes: osData.notes || ''
  }
  showEditOsDialog.value = true
}

const openAddServiceDialog = (osInstanceId = null) => {
  const hostOs = osInstanceId ? store.getOsInstanceById(osInstanceId) : null
  serviceForm.value = {
    id: null,
    name: '',
    type: '',
    protocol: 'http',
    ip_address: hostOs?.ipAddress || '',
    port: store.getDefaultPortForProtocol('http'),
    osInstanceId: osInstanceId ?? null,
    description: ''
  }
  showServiceDialog.value = true
}

const openEditServiceDialog = (serviceData) => {
  serviceForm.value = {
    id: serviceData.id,
    name: serviceData.name,
    type: serviceData.type || '',
    protocol: serviceData.protocol || 'http',
    ip_address: serviceData.ip_address || '',
    port: serviceData.port || store.getDefaultPortForProtocol(serviceData.protocol),
    osInstanceId: serviceData.osInstanceId,
    description: serviceData.description || ''
  }
  showServiceDialog.value = true
}

const handleServiceProtocolChange = (protocol) => {
  serviceForm.value.port = store.getDefaultPortForProtocol(protocol)
}

const handleServiceHostChange = (osId) => {
  if (!serviceForm.value.ip_address && osId) {
    const hostOs = store.getOsInstanceById(osId)
    if (hostOs?.ipAddress) {
      serviceForm.value.ip_address = hostOs.ipAddress
    }
  }
}

const saveOsInstance = async () => {
  if (!osForm.value.name || !osForm.value.os_type) {
    ElMessage.warning('请填写名称和类型')
    return
  }
  if (!addOsTargetComputerId.value) {
    ElMessage.error('未指定主机')
    return
  }
  try {
    await store.saveOsInstance(addOsTargetComputerId.value, osForm.value)
    showAddOsDialog.value = false
    ElMessage.success('添加成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '添加失败')
  }
}

const saveEditOsInstance = async () => {
  if (!editOsForm.value.name || !editOsForm.value.os_type) {
    ElMessage.warning('请填写名称和类型')
    return
  }
  try {
    await store.updateOsInstance(editOsForm.value.id, editOsForm.value)
    showEditOsDialog.value = false
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || '保存失败')
  }
}

const saveServiceForm = async () => {
  if (!serviceForm.value.name || !serviceForm.value.osInstanceId) {
    ElMessage.warning('请填写服务名和选择宿主系统')
    return
  }
  try {
    const payload = {
      name: serviceForm.value.name,
      type: serviceForm.value.type,
      protocol: serviceForm.value.protocol,
      ip_address: serviceForm.value.ip_address,
      port: serviceForm.value.port,
      osInstanceId: serviceForm.value.osInstanceId,
      description: serviceForm.value.description
    }
    await store.saveService(serviceForm.value.osInstanceId, payload, serviceForm.value.id)
    showServiceDialog.value = false
    ElMessage.success(serviceForm.value.id ? '保存成功' : '添加成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || (serviceForm.value.id ? '保存失败' : '添加失败'))
  }
}

provide('openDrawer', openDrawer)
</script>

<style>
html, body {
  height: 100%;
  width: 100%;
  margin: 0;
  padding: 0;
}

#app {
  height: 100%;
  width: 100%;
}

* {
  box-sizing: border-box;
}

body {
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', Arial, sans-serif;
  background-color: var(--bg-base, #f5f7fa);
  color: var(--text-primary, #0f172a);
}
</style>

<style scoped>
.auth-loading {
  height: 100vh;
  width: 100%;
  background: var(--bg-base);
}

.login-screen {
  height: 100vh;
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: var(--bg-base);
  padding: 24px;
}

.login-card {
  width: 100%;
  max-width: 380px;
  background: var(--bg-white);
  border: 1px solid var(--border-color);
  border-radius: var(--radius-xl);
  padding: 36px 32px;
  box-shadow: var(--shadow-lg);
}

.login-brand {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  color: var(--primary-color);
}

.login-brand h1 {
  font-size: 1.25rem;
  margin: 0;
  color: var(--text-primary);
}

.login-subtitle {
  text-align: center;
  font-size: 0.875rem;
  color: var(--text-muted);
  margin: 10px 0 24px;
}

.login-error {
  font-size: 0.8125rem;
  color: var(--danger-color);
  margin: -8px 0 8px;
}

.app-layout {
  display: flex;
  flex-direction: column;
  height: 100vh;
  width: 100%;
  overflow: hidden;
}

.app-body {
  display: flex;
  flex: 1;
  overflow: hidden;
  min-height: 0;
}

.main-content {
  flex: 1 1 auto;
  overflow-y: auto;
  overflow-x: hidden;
  background: var(--bg-base, #f5f7fa);
  padding: 20px;
  min-width: 0;
}

.ip-input-row {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.ip-warning {
  font-size: 0.75rem;
  color: var(--warning-color, #d97706);
  margin-top: 4px;
  line-height: 1.3;
}
</style>
