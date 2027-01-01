<template>
  <div class="computer-list">
    <div class="view-header">
      <h2 class="page-title">物理主机</h2>
      <el-button type="primary" @click="openAddDialog">
        <el-icon><Plus /></el-icon>
        添加主机
      </el-button>
    </div>

    <div class="filter-toolbar">
      <el-input
        v-model="filterText"
        placeholder="搜索主机、位置、备注..."
        clearable
        style="width: 220px"
      >
        <template #prefix><el-icon><Search /></el-icon></template>
      </el-input>
      <el-radio-group v-model="statusFilter" size="default">
        <el-radio-button value="all">全部</el-radio-button>
        <el-radio-button value="online">在线</el-radio-button>
        <el-radio-button value="offline">离线</el-radio-button>
      </el-radio-group>
      <el-select
        v-model="locationFilter"
        placeholder="物理位置"
        clearable
        style="width: 150px"
      >
        <el-option v-for="loc in locationOptions" :key="loc" :label="loc" :value="loc" />
      </el-select>
      <el-select v-model="sortBy" placeholder="排序" style="width: 130px">
        <el-option label="按名称" value="name" />
        <el-option label="按内存" value="ram" />
        <el-option label="按磁盘" value="disk" />
        <el-option label="按功耗" value="power" />
      </el-select>
    </div>

    <div v-loading="store.state.loading" class="computer-list-body">
      <div v-if="filteredComputers.length > 0" class="computer-grid">
        <div
          v-for="computer in filteredComputers"
          :key="computer.id"
          class="computer-card"
          @click="openDrawer('computer', computer)"
        >
          <div class="card-header">
            <div class="computer-icon">
              <Computer theme="outline" size="28" stroke="currentColor" />
            </div>
            <div class="computer-info">
              <div class="computer-name-row">
                <span class="computer-name">{{ computer.name }}</span>
                <el-tag
                  size="small"
                  :type="(computer.status || 'online') === 'online' ? 'success' : 'info'"
                  effect="plain"
                >
                  {{ (computer.status || 'online') === 'online' ? '在线' : '离线' }}
                </el-tag>
                <span v-if="computer.location" class="computer-location">{{ computer.location }}</span>
              </div>
              <div v-if="computer.remarks" class="computer-remarks">{{ computer.remarks }}</div>
            </div>
          </div>

          <div class="card-body">
            <div class="info-row">
              <span class="label">CPU</span>
              <span class="value">{{ getComputerCpuName(computer.id) }}</span>
            </div>
            <div class="info-row">
              <span class="label">内存</span>
              <span class="value">{{ getComputerTotalRam(computer.id) }}</span>
            </div>
            <div class="info-row">
              <span class="label">硬盘</span>
              <span class="value">{{ getComputerTotalDisk(computer.id) }}</span>
            </div>
            <div class="info-row">
              <span class="label">系统实例</span>
              <span class="value">{{ getComputerOsCount(computer.id) }} 个</span>
            </div>
            <div v-if="getComputerPowerWatts(computer) > 0" class="info-row">
              <span class="label">预估功耗</span>
              <span class="value">{{ Math.round(getComputerPowerWatts(computer)) }} W</span>
            </div>
            <div v-if="computer.ipmiUrl" class="info-row">
              <span class="label">IPMI/BMC</span>
              <span class="value">
                <a
                  v-if="isHttpUrl(computer.ipmiUrl)"
                  :href="computer.ipmiUrl"
                  target="_blank"
                  rel="noopener noreferrer"
                  class="ipmi-link"
                  @click.stop
                >
                  {{ computer.ipmiUrl }}
                </a>
                <span v-else class="ipmi-text">{{ computer.ipmiUrl }}</span>
              </span>
            </div>
          </div>

          <div class="card-footer">
            <el-button size="small" @click.stop="editComputer(computer)">
              <el-icon><Edit /></el-icon>
            </el-button>
            <el-button size="small" type="danger" @click.stop="confirmDelete(computer)">
              <el-icon><Delete /></el-icon>
            </el-button>
          </div>
        </div>
      </div>

      <el-empty v-if="!store.state.loading && store.state.computers.length === 0" description="暂无主机数据" />
      <el-empty v-else-if="!store.state.loading && filteredComputers.length === 0" description="没有匹配的主机" />
    </div>

    <!-- Computer Dialog -->
    <el-dialog v-model="showDialog" :title="editingComputer ? '编辑主机' : '添加主机'" width="820px">
      <el-form ref="hostFormRef" :model="form" :rules="hostRules" label-width="100px">
        <el-row :gutter="16">
          <el-col :span="12">
            <el-form-item label="主机名称" prop="name">
              <el-input v-model="form.name" placeholder="如 PVE-Server-1" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="状态" prop="status">
              <el-select v-model="form.status" style="width: 100%">
                <el-option label="在线 (online)" value="online" />
                <el-option label="离线 (offline)" value="offline" />
              </el-select>
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="物理位置">
              <el-input v-model="form.location" placeholder="如 机柜A-3U" />
            </el-form-item>
          </el-col>
          <el-col :span="12">
            <el-form-item label="预估功耗 (W)">
              <el-input-number v-model="form.powerWatts" :min="0" :max="10000" :precision="1" style="width: 100%" placeholder="主机本身功耗" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="IPMI/BMC">
              <el-input v-model="form.ipmiUrl" placeholder="如 https://192.168.1.50 或 192.168.1.50" />
            </el-form-item>
          </el-col>
          <el-col :span="24">
            <el-form-item label="备注">
              <el-input v-model="form.remarks" type="textarea" :rows="2" placeholder="备注信息" />
            </el-form-item>
          </el-col>
        </el-row>

        <el-divider>选择 CPU</el-divider>
        <div class="checkbox-grid">
          <div
            v-for="cpu in store.state.allHardware.cpus"
            :key="cpu.id"
            class="checkbox-item"
            :class="{ selected: form.cpuIds.includes(cpu.id), assigned: cpu.computerId && cpu.computerId !== editingComputer?.id }"
            @click="toggleHardwareSelection('cpu', cpu.id, cpu.computerId)"
          >
            <div style="display:flex;justify-content:space-between;align-items:center">
              <div>
                <div>{{ cpu.model }}</div>
                <div class="selector-sub">{{ cpu.cores }}核 @ {{ cpu.clockSpeed || '-' }}GHz</div>
              </div>
              <el-button size="small" text @click.stop="openHardwareEdit('cpu', cpu)">
                <el-icon><Edit /></el-icon>
              </el-button>
            </div>
            <el-tag v-if="cpu.computerId && cpu.computerId === editingComputer?.id" size="small" type="warning" style="margin-top:4px">已占用</el-tag>
            <el-tag v-else-if="cpu.computerId" size="small" type="info" style="margin-top:4px">已分配</el-tag>
            <el-tag v-else size="small" type="success" style="margin-top:4px">空闲</el-tag>
          </div>
        </div>

        <el-divider>选择 内存</el-divider>
        <div class="checkbox-grid">
          <div
            v-for="ram in store.state.allHardware.rams"
            :key="ram.id"
            class="checkbox-item"
            :class="{ selected: form.ramIds.includes(ram.id), assigned: ram.computerId && ram.computerId !== editingComputer?.id }"
            @click="toggleHardwareSelection('ram', ram.id, ram.computerId)"
          >
            <div style="display:flex;justify-content:space-between;align-items:center">
              <div>
                <div>{{ ram.brand }} {{ ram.model }}</div>
                <div class="selector-sub">{{ ram.capacity }}GB {{ ram.type }}</div>
              </div>
              <el-button size="small" text @click.stop="openHardwareEdit('ram', ram)">
                <el-icon><Edit /></el-icon>
              </el-button>
            </div>
            <el-tag v-if="ram.computerId && ram.computerId === editingComputer?.id" size="small" type="warning" style="margin-top:4px">已占用</el-tag>
            <el-tag v-else-if="ram.computerId" size="small" type="info" style="margin-top:4px">已分配</el-tag>
            <el-tag v-else size="small" type="success" style="margin-top:4px">空闲</el-tag>
          </div>
        </div>

        <el-divider>选择 硬盘</el-divider>
        <div class="checkbox-grid">
          <div
            v-for="disk in store.state.allHardware.disks"
            :key="disk.id"
            class="checkbox-item"
            :class="{ selected: form.diskIds.includes(disk.id), assigned: disk.computerId && disk.computerId !== editingComputer?.id }"
            @click="toggleHardwareSelection('disk', disk.id, disk.computerId)"
          >
            <div style="display:flex;justify-content:space-between;align-items:center">
              <div>
                <div>{{ disk.brand }} {{ disk.model }}</div>
                <div class="selector-sub">{{ formatCapacity(disk.capacity) }} {{ disk.interface }} {{ disk.isBootDisk ? '(启动盘)' : '' }}</div>
              </div>
              <el-button size="small" text @click.stop="openHardwareEdit('disk', disk)">
                <el-icon><Edit /></el-icon>
              </el-button>
            </div>
            <el-tag v-if="disk.computerId && disk.computerId === editingComputer?.id" size="small" type="warning" style="margin-top:4px">已占用</el-tag>
            <el-tag v-else-if="disk.computerId" size="small" type="info" style="margin-top:4px">已分配</el-tag>
            <el-tag v-else size="small" type="success" style="margin-top:4px">空闲</el-tag>
          </div>
        </div>

        <el-divider>选择 PCIe 设备</el-divider>
        <div v-if="(store.state.allHardware.pcieDevices || []).length" class="checkbox-grid">
          <div
            v-for="pcie in store.state.allHardware.pcieDevices"
            :key="pcie.id"
            class="checkbox-item"
            :class="{ selected: form.pcieDeviceIds.includes(pcie.id), assigned: pcie.computerId && pcie.computerId !== editingComputer?.id }"
            @click="toggleHardwareSelection('pcie', pcie.id, pcie.computerId)"
          >
            <div style="display:flex;justify-content:space-between;align-items:center">
              <div>
                <div>{{ pcie.name }}</div>
                <div class="selector-sub">{{ pcie.deviceType || 'PCIe' }} · {{ pcie.model || '-' }}</div>
              </div>
              <el-button size="small" text @click.stop="openHardwareEdit('pcie', pcie)">
                <el-icon><Edit /></el-icon>
              </el-button>
            </div>
            <el-tag v-if="pcie.computerId && pcie.computerId === editingComputer?.id" size="small" type="warning" style="margin-top:4px">已占用</el-tag>
            <el-tag v-else-if="pcie.computerId" size="small" type="info" style="margin-top:4px">已分配</el-tag>
            <el-tag v-else size="small" type="success" style="margin-top:4px">空闲</el-tag>
          </div>
        </div>
        <div v-else class="empty-inline-hint">暂无 PCIe 设备，可在「硬件库」中添加</div>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="saveComputer">保存</el-button>
      </template>
    </el-dialog>

    <!-- Hardware Edit Dialog -->
    <el-dialog v-model="showHardwareEditDialog" :title="hardwareEditTitle" width="500px">
      <el-form label-width="100px">
        <template v-if="editingHardware.type === 'cpu'">
          <el-form-item label="型号">
            <el-input v-model="hardwareEditForm.model" placeholder="如 Intel i9-13900K" />
          </el-form-item>
          <el-form-item label="核心数">
            <el-input-number v-model="hardwareEditForm.cores" :min="1" />
          </el-form-item>
          <el-form-item label="频率 (GHz)">
            <el-input-number v-model="hardwareEditForm.clockSpeed" :min="0" :precision="2" />
          </el-form-item>
          <el-form-item label="购买日期">
            <el-date-picker v-model="hardwareEditForm.purchaseDate" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="hardwareEditForm.remarks" type="textarea" :rows="2" />
          </el-form-item>
        </template>
        <template v-else-if="editingHardware.type === 'ram'">
          <el-form-item label="品牌">
            <el-input v-model="hardwareEditForm.brand" placeholder="如 Kingston" />
          </el-form-item>
          <el-form-item label="型号">
            <el-input v-model="hardwareEditForm.model" placeholder="如 DDR4-3200" />
          </el-form-item>
          <el-form-item label="容量 (GB)">
            <el-input-number v-model="hardwareEditForm.capacity" :min="1" />
          </el-form-item>
          <el-form-item label="类型">
            <el-input v-model="hardwareEditForm.type" placeholder="如 DDR4" />
          </el-form-item>
          <el-form-item label="购买日期">
            <el-date-picker v-model="hardwareEditForm.purchaseDate" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="hardwareEditForm.remarks" type="textarea" :rows="2" />
          </el-form-item>
        </template>
        <template v-else-if="editingHardware.type === 'pcie'">
          <el-form-item label="名称">
            <el-input v-model="hardwareEditForm.name" placeholder="如 RTX 4090" />
          </el-form-item>
          <el-form-item label="设备类型">
            <el-input v-model="hardwareEditForm.deviceType" placeholder="如 GPU / HBA / 万兆网卡" />
          </el-form-item>
          <el-form-item label="型号">
            <el-input v-model="hardwareEditForm.model" />
          </el-form-item>
          <el-form-item label="功耗 (W)">
            <el-input-number v-model="hardwareEditForm.powerWatts" :min="0" :precision="1" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="hardwareEditForm.remarks" type="textarea" :rows="2" />
          </el-form-item>
        </template>
        <template v-else>
          <el-form-item label="品牌">
            <el-input v-model="hardwareEditForm.brand" placeholder="如 Samsung" />
          </el-form-item>
          <el-form-item label="型号">
            <el-input v-model="hardwareEditForm.model" placeholder="如 980 PRO" />
          </el-form-item>
          <el-form-item label="容量 (GB)">
            <el-input-number v-model="hardwareEditForm.capacity" :min="1" />
          </el-form-item>
          <el-form-item label="物理接口">
            <el-select v-model="hardwareEditForm.interface" placeholder="选择物理接口" style="width:100%" allow-create filterable>
              <el-option v-for="opt in diskInterfaceOptions" :key="opt" :label="opt" :value="opt" />
            </el-select>
          </el-form-item>
          <el-form-item label="文件系统">
            <el-select v-model="hardwareEditForm.fileSystem" placeholder="选择文件系统" style="width:100%" allow-create filterable>
              <el-option v-for="opt in diskFileSystemOptions" :key="opt" :label="opt" :value="opt" />
            </el-select>
          </el-form-item>
          <el-form-item label="挂载方式">
            <el-select v-model="hardwareEditForm.mountMethod" placeholder="选择挂载方式" style="width:100%" allow-create filterable>
              <el-option v-for="opt in diskMountMethodOptions" :key="opt" :label="opt" :value="opt" />
            </el-select>
          </el-form-item>
          <el-form-item label="用途">
            <el-input v-model="hardwareEditForm.purpose" placeholder="如 数据存储" />
          </el-form-item>
          <el-form-item label="启动盘">
            <el-switch v-model="hardwareEditForm.isBootDisk" />
          </el-form-item>
          <el-form-item label="购买日期">
            <el-date-picker v-model="hardwareEditForm.purchaseDate" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width: 100%" />
          </el-form-item>
          <el-form-item label="备注">
            <el-input v-model="hardwareEditForm.remarks" type="textarea" :rows="2" />
          </el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="showHardwareEditDialog = false">取消</el-button>
        <el-button type="primary" @click="saveHardwareEdit">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, inject, nextTick } from 'vue'
import { Plus, Search, Edit, Delete } from '@element-plus/icons-vue'
import { Computer } from '@icon-park/vue-next'
import { ElMessage, ElMessageBox } from 'element-plus'
import { useAppStore } from '../stores/app'

const store = useAppStore()
const openDrawer = inject('openDrawer')

const diskInterfaceOptions = computed(() =>
  store.state.typeConfigs.filter(t => t.category === 'disk_interface').map(t => t.name)
)
const diskFileSystemOptions = computed(() =>
  store.state.typeConfigs.filter(t => t.category === 'disk_file_system').map(t => t.name)
)
const diskMountMethodOptions = computed(() =>
  store.state.typeConfigs.filter(t => t.category === 'disk_mount_method').map(t => t.name)
)

const filterText = ref('')
const statusFilter = ref('all')
const locationFilter = ref('')
const sortBy = ref('name')

const showDialog = ref(false)
const editingComputer = ref(null)
const hostFormRef = ref(null)

const hostRules = {
  name: [{ required: true, message: '请输入主机名称', trigger: 'blur' }]
}

// Hardware edit dialog
const showHardwareEditDialog = ref(false)
const editingHardware = ref({ type: '', data: null })
const hardwareEditForm = ref({})

const hardwareEditTitle = computed(() => {
  const map = { cpu: '编辑 CPU', ram: '编辑 内存', disk: '编辑 硬盘', pcie: '编辑 PCIe 设备' }
  return map[editingHardware.value.type] || '编辑硬件'
})

const form = ref({
  name: '',
  location: '',
  status: 'online',
  ipmiUrl: '',
  powerWatts: null,
  remarks: '',
  cpuIds: [],
  ramIds: [],
  diskIds: [],
  pcieDeviceIds: []
})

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

const isHttpUrl = (val) => typeof val === 'string' && /^https?:\/\//i.test(val.trim())

const locationOptions = computed(() => {
  const set = new Set()
  store.state.computers.forEach(c => {
    if (c.location) set.add(c.location)
  })
  return Array.from(set).sort((a, b) => a.localeCompare(b, 'zh-CN'))
})

const getRamBytes = (cid) =>
  store.getComputerRams(cid).reduce((sum, r) => sum + (Number(r.capacity) || 0), 0)

const getDiskBytes = (cid) =>
  store.getComputerDisks(cid).reduce((sum, d) => sum + (Number(d.capacity) || 0), 0)

const getComputerPowerWatts = (computer) => {
  const own = Number(computer.powerWatts ?? computer.power_watts) || 0
  const cpus = store.getComputerCpus(computer.id).reduce((s, x) => s + (Number(x.powerWatts) || 0), 0)
  const rams = store.getComputerRams(computer.id).reduce((s, x) => s + (Number(x.powerWatts) || 0), 0)
  const disks = store.getComputerDisks(computer.id).reduce((s, x) => s + (Number(x.powerWatts) || 0), 0)
  const pcies = (store.state.allHardware.pcieDevices || [])
    .filter(p => p.computerId === computer.id)
    .reduce((s, x) => s + (Number(x.powerWatts) || 0), 0)
  return own + cpus + rams + disks + pcies
}

const filteredComputers = computed(() => {
  const q = filterText.value.trim().toLowerCase()
  let list = store.state.computers.filter(c => {
    if (statusFilter.value !== 'all' && (c.status || 'online') !== statusFilter.value) {
      return false
    }
    if (locationFilter.value && c.location !== locationFilter.value) {
      return false
    }
    if (q) {
      return (
        c.name.toLowerCase().includes(q) ||
        (c.location && c.location.toLowerCase().includes(q)) ||
        (c.remarks && c.remarks.toLowerCase().includes(q)) ||
        (c.ipmiUrl && c.ipmiUrl.toLowerCase().includes(q))
      )
    }
    return true
  })

  list = [...list]
  if (sortBy.value === 'ram') {
    list.sort((a, b) => getRamBytes(b.id) - getRamBytes(a.id))
  } else if (sortBy.value === 'disk') {
    list.sort((a, b) => getDiskBytes(b.id) - getDiskBytes(a.id))
  } else if (sortBy.value === 'power') {
    list.sort((a, b) => getComputerPowerWatts(b) - getComputerPowerWatts(a))
  } else {
    list.sort((a, b) => a.name.localeCompare(b.name, 'zh-CN'))
  }
  return list
})

const toggleHardwareSelection = (type, id, computerId) => {
  if (computerId && computerId !== editingComputer.value?.id) return
  const keyMap = { cpu: 'cpuIds', ram: 'ramIds', disk: 'diskIds', pcie: 'pcieDeviceIds' }
  const key = keyMap[type]
  const idx = form.value[key].indexOf(id)
  if (idx > -1) form.value[key].splice(idx, 1)
  else form.value[key].push(id)
}

const getComputerCpuName = (cid) => {
  const cpus = store.getComputerCpus(cid)
  if (cpus.length === 0) return '无'
  return cpus.map(c => c.model).join(', ') || '无'
}

const getComputerTotalRam = (cid) => {
  const total = getRamBytes(cid)
  if (total === 0) return '无'
  return formatCapacity(total)
}

const getComputerTotalDisk = (cid) => {
  const total = getDiskBytes(cid)
  if (total === 0) return '无'
  return formatCapacity(total)
}

const getComputerOsCount = (cid) => {
  return store.state.allOsInstances.filter(os => os.computerId === cid).length
}

const openAddDialog = () => {
  editingComputer.value = null
  resetForm()
  showDialog.value = true
  nextTick(() => hostFormRef.value?.clearValidate())
}

const editComputer = (c) => {
  editingComputer.value = c
  const assignedPcieIds = (store.state.allHardware.pcieDevices || [])
    .filter(p => p.computerId === c.id)
    .map(p => p.id)
  form.value = {
    id: c.id,
    name: c.name,
    location: c.location || '',
    status: c.status || 'online',
    ipmiUrl: c.ipmiUrl || '',
    powerWatts: c.powerWatts ?? null,
    remarks: c.remarks || '',
    cpuIds: [...(c.cpuIds || [])],
    ramIds: [...(c.ramIds || [])],
    diskIds: [...(c.diskIds || [])],
    pcieDeviceIds: [...assignedPcieIds]
  }
  showDialog.value = true
  nextTick(() => hostFormRef.value?.clearValidate())
}

const saveComputer = async () => {
  if (hostFormRef.value) {
    try {
      await hostFormRef.value.validate()
    } catch {
      return
    }
  }
  try {
    await store.saveComputer(form.value, editingComputer.value?.id)
    showDialog.value = false
    editingComputer.value = null
    resetForm()
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || e.message || '保存失败')
  }
}

const confirmDelete = (computer) => {
  ElMessageBox.confirm(`确定要删除主机 "${computer.name}" 吗?`, '确认删除', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      await store.deleteComputer(computer.id)
      ElMessage.success('删除成功')
    } catch (e) {
      ElMessage.error(e.response?.data?.error || e.message || '删除失败')
    }
  }).catch(() => {})
}

// Hardware edit
const openHardwareEdit = (type, hardware) => {
  editingHardware.value = { type, data: hardware }
  if (type === 'cpu') {
    hardwareEditForm.value = {
      model: hardware.model,
      cores: hardware.cores,
      clockSpeed: hardware.clockSpeed,
      purchaseDate: hardware.purchaseDate,
      remarks: hardware.remarks
    }
  } else if (type === 'ram') {
    hardwareEditForm.value = {
      brand: hardware.brand,
      model: hardware.model,
      capacity: hardware.capacity,
      type: hardware.type,
      purchaseDate: hardware.purchaseDate,
      remarks: hardware.remarks
    }
  } else if (type === 'pcie') {
    hardwareEditForm.value = {
      name: hardware.name,
      deviceType: hardware.deviceType,
      model: hardware.model,
      powerWatts: hardware.powerWatts ?? null,
      remarks: hardware.remarks
    }
  } else {
    hardwareEditForm.value = {
      brand: hardware.brand,
      model: hardware.model,
      capacity: hardware.capacity,
      interface: hardware.interface,
      fileSystem: hardware.fileSystem,
      mountMethod: hardware.mountMethod,
      purpose: hardware.purpose,
      isBootDisk: hardware.isBootDisk,
      purchaseDate: hardware.purchaseDate,
      remarks: hardware.remarks
    }
  }
  showHardwareEditDialog.value = true
}

const saveHardwareEdit = async () => {
  try {
    if (editingHardware.value.type === 'pcie') {
      await store.updatePcieDevice(editingHardware.value.data.id, hardwareEditForm.value)
    } else {
      await store.updateHardware(editingHardware.value.type, editingHardware.value.data.id, hardwareEditForm.value)
    }
    showHardwareEditDialog.value = false
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || e.message || '保存失败')
  }
}

const resetForm = () => {
  form.value = {
    name: '',
    location: '',
    status: 'online',
    ipmiUrl: '',
    powerWatts: null,
    remarks: '',
    cpuIds: [],
    ramIds: [],
    diskIds: [],
    pcieDeviceIds: []
  }
}
</script>

<style scoped>
.computer-list {
  padding: 0;
}

.view-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 14px;
}

.filter-toolbar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 18px;
}

.page-title {
  display: flex;
  align-items: center;
}

.computer-list-body {
  min-height: 180px;
}

.computer-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
  gap: 20px;
}

.computer-card {
  background: var(--bg-white, #ffffff);
  border: 1px solid var(--border-light, #e4e7ed);
  border-radius: var(--radius-lg, 12px);
  padding: 20px;
  cursor: pointer;
  transition: all 0.25s cubic-bezier(0.4, 0, 0.2, 1);
  box-shadow: 0 2px 8px rgba(0, 0, 0, 0.02);
  display: flex;
  flex-direction: column;
}

.computer-card:hover {
  border-color: var(--primary-color);
  transform: translateY(-2px);
  box-shadow: 0 8px 16px rgba(0, 0, 0, 0.06);
}

.card-header {
  display: flex;
  align-items: center;
  gap: 16px;
  margin-bottom: 16px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--border-light, #ebeef5);
}

.computer-icon {
  width: 48px;
  height: 48px;
  background: linear-gradient(135deg, var(--primary-color), var(--primary-light, #0284c7));
  border-radius: 12px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 24px;
  box-shadow: 0 4px 10px rgba(3, 110, 160, 0.2);
}

.computer-icon :deep(.i-icon) {
  display: flex;
  align-items: center;
}

.computer-info {
  flex: 1;
  overflow: hidden;
}

.computer-name-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}

.computer-name {
  font-size: 1.05rem;
  font-weight: 600;
  color: var(--text-primary, #1e293b);
}

.computer-location {
  font-size: 0.72rem;
  color: var(--text-secondary);
  background: var(--bg-gray-100);
  padding: 2px 6px;
  border-radius: 4px;
  border: 1px solid var(--border-color);
}

.computer-remarks {
  font-size: 0.72rem;
  color: var(--text-muted, #94a3b8);
  margin-top: 4px;
}

.card-body {
  display: flex;
  flex-direction: column;
  gap: 8px;
  flex: 1;
}

.info-row {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  font-size: 0.8125rem;
  border-bottom: 1px dashed var(--border-light, #e2e8f0);
  padding-bottom: 3px;
}

.info-row .label {
  color: var(--text-secondary, #64748b);
  padding-right: 8px;
  white-space: nowrap;
}

.info-row .value {
  color: var(--text-primary, #1e293b);
  font-weight: 500;
  text-align: right;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  max-width: 190px;
}

.ipmi-link {
  color: var(--primary-color);
  text-decoration: none;
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, monospace);
  font-size: 0.75rem;
}

.ipmi-link:hover {
  text-decoration: underline;
}

.ipmi-text {
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, monospace);
  font-size: 0.75rem;
}

.card-footer {
  margin-top: 14px;
  padding-top: 8px;
  display: flex;
  justify-content: flex-end;
  gap: 4px;
}

.card-footer .el-button {
  padding: 6px 8px;
  border-radius: 6px;
}

.checkbox-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(160px, 1fr));
  gap: 12px;
}

.checkbox-item {
  padding: 10px 12px;
  background: var(--bg-gray-50);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s;
  border: 1px solid var(--border-color);
}

.selector-sub {
  font-size: 12px;
  color: var(--text-secondary);
}

.checkbox-item:hover {
  border-color: var(--primary-lighter);
}

.checkbox-item.selected {
  border-color: var(--primary-color);
  background: var(--primary-bg, #e0f2fe);
  box-shadow: 0 0 0 1px var(--primary-color) inset;
}

.checkbox-item.assigned {
  opacity: 0.5;
  cursor: not-allowed;
  filter: grayscale(1);
}

.empty-inline-hint {
  font-size: 0.8125rem;
  color: var(--text-muted, #94a3b8);
  text-align: center;
  padding: 10px 0;
}
</style>
