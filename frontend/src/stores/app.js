import { reactive, computed, provide, inject } from 'vue'
import * as api from '../api'

const STORE_KEY = 'appStore'

const DEFAULT_PORTS = {
  http: 80,
  https: 443,
  ssh: 22,
  sftp: 22,
  ftp: 21,
  rdp: 3389,
  vnc: 5900,
  smb: 445,
  nfs: 2049,
  mysql: 3306,
  postgres: 5432,
  postgresql: 5432,
  redis: 6379,
  mqtt: 1883,
  dns: 53,
  tcp: 80,
  udp: 53
}

function ipToInt(ip) {
  if (!ip || typeof ip !== 'string') return null
  const parts = ip.trim().split('.')
  if (parts.length !== 4) return null
  let num = 0
  for (const part of parts) {
    if (!/^\d{1,3}$/.test(part)) return null
    const n = Number(part)
    if (!Number.isInteger(n) || n < 0 || n > 255) return null
    num = (num << 8) + n
  }
  return num >>> 0
}

function intToIp(num) {
  return [
    (num >>> 24) & 255,
    (num >>> 16) & 255,
    (num >>> 8) & 255,
    num & 255
  ].join('.')
}

function triggerBlobDownload(blob, filename) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  a.click()
  URL.revokeObjectURL(url)
}

function mapCpu(c) {
  return {
    id: c.id,
    computerId: c.computer_id,
    model: c.model,
    cores: c.cores,
    clockSpeed: c.clock_speed,
    purchaseDate: c.purchase_date,
    serialNumber: c.serial_number ?? c.serialNumber ?? null,
    price: c.price ?? null,
    warrantyUntil: c.warranty_until ?? c.warrantyUntil ?? null,
    vendor: c.vendor ?? null,
    powerWatts: c.power_watts ?? c.powerWatts ?? null,
    remarks: c.remarks
  }
}

function mapRam(r) {
  return {
    id: r.id,
    computerId: r.computer_id,
    brand: r.brand,
    model: r.model,
    capacity: r.capacity_gb,
    type: r.ram_type,
    purchaseDate: r.purchase_date,
    serialNumber: r.serial_number ?? r.serialNumber ?? null,
    price: r.price ?? null,
    warrantyUntil: r.warranty_until ?? r.warrantyUntil ?? null,
    vendor: r.vendor ?? null,
    powerWatts: r.power_watts ?? r.powerWatts ?? null,
    remarks: r.remarks
  }
}

function mapDisk(d) {
  return {
    id: d.id,
    computerId: d.computer_id,
    brand: d.brand,
    model: d.model,
    capacity: d.capacity_gb,
    interface: d.interface,
    fileSystem: d.file_system,
    mountMethod: d.mount_method,
    purpose: d.purpose,
    isBootDisk: d.is_boot_disk,
    purchaseDate: d.purchase_date,
    serialNumber: d.serial_number ?? d.serialNumber ?? null,
    price: d.price ?? null,
    warrantyUntil: d.warranty_until ?? d.warrantyUntil ?? null,
    vendor: d.vendor ?? null,
    powerWatts: d.power_watts ?? d.powerWatts ?? null,
    remarks: d.remarks
  }
}

function mapPcieDevice(p) {
  return {
    id: p.id,
    computerId: p.computer_id,
    name: p.name,
    deviceType: p.device_type ?? p.deviceType ?? '',
    model: p.model,
    serialNumber: p.serial_number ?? p.serialNumber ?? null,
    price: p.price ?? null,
    warrantyUntil: p.warranty_until ?? p.warrantyUntil ?? null,
    vendor: p.vendor ?? null,
    powerWatts: p.power_watts ?? p.powerWatts ?? null,
    purchaseDate: p.purchase_date ?? p.purchaseDate ?? null,
    remarks: p.remarks
  }
}

function mapComputer(c) {
  return {
    ...c,
    ipmiUrl: c.ipmi_url ?? c.ipmiUrl ?? null,
    powerWatts: c.power_watts ?? c.powerWatts ?? null,
    pcieDeviceIds: c.pcieDeviceIds || (c.pcie_devices || []).map(p => p.id)
  }
}

function mapIpGroup(g) {
  return {
    id: g.id,
    name: g.name,
    subnet: g.subnet,
    startIp: g.startIp ?? g.start_ip,
    endIp: g.endIp ?? g.end_ip,
    vlanId: g.vlanId ?? g.vlan_id ?? null,
    gateway: g.gateway ?? null,
    dns: g.dns ?? null
  }
}

export function formatCapacity(gb) {
  const value = Number(gb)
  if (!Number.isFinite(value) || value <= 0) return '0 GB'
  if (value >= 1000) {
    const tb = value / 1000
    const formatted = tb % 1 === 0 ? tb.toFixed(0) : tb.toFixed(2).replace(/\.?0+$/, '')
    return `${formatted} TB`
  }
  return `${value % 1 === 0 ? value.toFixed(0) : value.toFixed(1)} GB`
}

export async function copyToClipboard(text) {
  const value = String(text ?? '')
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(value)
    return true
  }
  const textarea = document.createElement('textarea')
  textarea.value = value
  textarea.setAttribute('readonly', '')
  textarea.style.position = 'fixed'
  textarea.style.left = '-9999px'
  textarea.style.top = '0'
  document.body.appendChild(textarea)
  textarea.focus()
  textarea.select()
  let copied = false
  try {
    copied = document.execCommand('copy')
  } finally {
    document.body.removeChild(textarea)
  }
  if (!copied) {
    throw new Error('复制失败')
  }
  return true
}

export function getDefaultPortForProtocol(protocol) {
  if (!protocol) return 80
  return DEFAULT_PORTS[String(protocol).toLowerCase()] || 80
}

export function getSmartServiceAction(svc) {
  if (!svc) return { mode: 'copy', label: '复制地址', value: '' }
  const protocol = String(svc.protocol || 'http').toLowerCase()
  const ip = svc.ip_address || ''
  const port = svc.port

  if (protocol === 'http' || protocol === 'https') {
    const url = port ? `${protocol}://${ip}:${port}` : `${protocol}://${ip}`
    return { mode: 'open', label: '访问', value: url }
  }
  if (protocol === 'ssh') {
    const cmd = `ssh root@${ip} -p ${port || 22}`
    return { mode: 'copy', label: '复制SSH', value: cmd }
  }
  const addr = port ? `${ip}:${port}` : ip
  return { mode: 'copy', label: '复制地址', value: addr }
}

export function createAppStore() {
  const state = reactive({
    // Data stores
    computers: [],
    allHardware: { cpus: [], rams: [], disks: [], pcieDevices: [] },
    allOsInstances: [],
    services: [],
    typeConfigs: [],
    ipGroups: [],
    auditLogs: [],
    serviceStatuses: {},

    // Auth state
    authEnabled: false,
    authenticated: true,
    authChecked: false,

    // UI state
    loading: false,
    error: null,
    dbConnected: true
  })

  api.setUnauthorizedHandler(() => {
    state.authEnabled = true
    state.authenticated = false
  })

  // ==================== Computed ====================
  const totalCpuCores = computed(() =>
    state.allHardware.cpus.reduce((sum, c) => sum + (c.cores || 0), 0)
  )

  const totalRam = computed(() =>
    state.allHardware.rams.reduce((sum, r) => sum + (r.capacity ?? 0), 0)
  )

  const totalDisk = computed(() =>
    state.allHardware.disks.reduce((sum, d) => sum + (d.capacity ?? 0), 0)
  )

  const totalCost = computed(() => {
    const sumPrice = (list) => list.reduce((sum, item) => sum + (Number(item.price) || 0), 0)
    return (
      sumPrice(state.allHardware.cpus) +
      sumPrice(state.allHardware.rams) +
      sumPrice(state.allHardware.disks) +
      sumPrice(state.allHardware.pcieDevices)
    )
  })

  const totalPowerWatts = computed(() => {
    let total = 0
    const sumWatts = (list) => list.reduce((sum, item) => sum + (Number(item.powerWatts) || 0), 0)
    const assignedComputerIds = new Set(state.computers.map(c => c.id))
    state.computers.forEach(c => {
      const hostWatts = Number(c.powerWatts) || 0
      if (hostWatts > 0) {
        total += hostWatts
      } else {
        total +=
          sumWatts(state.allHardware.cpus.filter(h => h.computerId === c.id)) +
          sumWatts(state.allHardware.rams.filter(h => h.computerId === c.id)) +
          sumWatts(state.allHardware.disks.filter(h => h.computerId === c.id)) +
          sumWatts(state.allHardware.pcieDevices.filter(h => h.computerId === c.id))
      }
    })
    // Include unassigned hardware
    const isUnassigned = (h) => !h.computerId || !assignedComputerIds.has(h.computerId)
    total +=
      sumWatts(state.allHardware.cpus.filter(isUnassigned)) +
      sumWatts(state.allHardware.rams.filter(isUnassigned)) +
      sumWatts(state.allHardware.disks.filter(isUnassigned)) +
      sumWatts(state.allHardware.pcieDevices.filter(isUnassigned))
    return total
  })

  const totalVms = computed(() =>
    state.allOsInstances.filter(os => os.parentOsId !== null && os.parentOsId !== undefined).length
  )

  const recentVms = computed(() =>
    state.allOsInstances.filter(os => os.parentOsId !== null && os.parentOsId !== undefined).slice(0, 8)
  )

  const osTypeConfigs = computed(() =>
    state.typeConfigs.filter(t => t.category === 'os_type')
  )

  const protocolConfigs = computed(() =>
    state.typeConfigs.filter(t => t.category === 'protocol')
  )

  const serviceTypeConfigs = computed(() =>
    state.typeConfigs.filter(t => t.category === 'service_type')
  )

  const ipUtilization = computed(() => {
    const usedIps = new Set()
    state.allOsInstances.forEach(os => {
      if (os.ipAddress) usedIps.add(os.ipAddress.trim())
    })
    state.services.forEach(s => {
      if (s.ip_address) usedIps.add(s.ip_address.trim())
    })

    let total = 0
    let usedInGroups = 0
    const groups = state.ipGroups.map(g => {
      const start = ipToInt(g.startIp)
      const end = ipToInt(g.endIp)
      const count = start !== null && end !== null && end >= start ? end - start + 1 : 0
      let groupUsed = 0
      if (count > 0) {
        usedIps.forEach(ip => {
          const val = ipToInt(ip)
          if (val !== null && val >= start && val <= end) groupUsed += 1
        })
      }
      total += count
      usedInGroups += groupUsed
      return {
        id: g.id,
        name: g.name,
        used: groupUsed,
        total: count,
        percent: count > 0 ? Math.round((groupUsed / count) * 100) : 0
      }
    })

    const used = total > 0 ? usedInGroups : usedIps.size
    return {
      used,
      total,
      percent: total > 0 ? Math.round((used / total) * 100) : 0,
      groups
    }
  })

  // ==================== Auth ====================
  async function checkAuth() {
    try {
      const res = await api.getAuthStatus()
      state.authEnabled = Boolean(res?.enabled)
      state.authenticated = Boolean(res?.authenticated)
    } catch {
      // Fallback gracefully if backend does not implement auth endpoint
      state.authEnabled = false
      state.authenticated = true
    } finally {
      state.authChecked = true
    }
  }

  async function login(password) {
    const res = await api.loginApi(password)
    state.authenticated = true
    await loadData()
    return res
  }

  async function logout() {
    try {
      await api.logoutApi()
    } finally {
      if (state.authEnabled) {
        state.authenticated = false
      }
    }
  }

  // ==================== Data Loading ====================
  async function loadData() {
    state.loading = true
    state.error = null
    try {
      const healthPromise = api.checkHealth()
        .then(res => {
          state.dbConnected = res?.status === 'ok' && res?.db === 'connected'
        })
        .catch(() => {
          state.dbConnected = false
        })

      const pciePromise = api.getAllPcieDevices().catch(() => [])

      const [compRes, cpuRes, ramRes, diskRes, pcieRes, ipGroupRes, typeConfigRes] = await Promise.all([
        api.getComputers(),
        api.getAllCpus(),
        api.getAllRams(),
        api.getAllDisks(),
        pciePromise,
        api.getIpGroups(),
        api.getTypeConfigs(),
        healthPromise
      ])

      state.computers = (compRes || []).map(mapComputer)
      state.ipGroups = (ipGroupRes || []).map(mapIpGroup)
      state.typeConfigs = typeConfigRes || []

      state.allHardware.cpus = (cpuRes || []).map(mapCpu)
      state.allHardware.rams = (ramRes || []).map(mapRam)
      state.allHardware.disks = (diskRes || []).map(mapDisk)
      state.allHardware.pcieDevices = (pcieRes || []).map(mapPcieDevice)

      // Build OS instances and extract nested services from computers
      const osList = []
      const svcList = []
      let hasNestedServices = true

      state.computers.forEach(c => {
        if (c.os_instances) {
          c.os_instances.forEach(os => {
            osList.push({
              id: os.id,
              computerId: c.id,
              computerName: c.name,
              name: os.name,
              type: os.os_type,
              ipAddress: os.ip_address,
              macAddress: os.mac_address,
              port: os.port,
              pciePassthrough: os.pcie_passthrough,
              parentOsId: os.parent_os_id,
              notes: os.notes,
              childVmIds: (os.children || []).map(child => child.id)
            })
            if (Array.isArray(os.services)) {
              os.services.forEach(s => {
                svcList.push({ ...s, osInstanceId: s.os_instance_id ?? os.id })
              })
            } else {
              hasNestedServices = false
            }
          })
        }
      })
      state.allOsInstances = osList

      // Fallback to single GET /api/services if nested services were missing
      if (hasNestedServices) {
        state.services = svcList
      } else {
        const allServices = await api.getAllServices()
        state.services = (allServices || []).map(s => ({
          ...s,
          osInstanceId: s.os_instance_id ?? s.osInstanceId
        }))
      }
    } catch (e) {
      state.error = e.message
      if (e?.response?.status !== 401) {
        state.dbConnected = false
      }
      console.error('Failed to load data:', e)
    } finally {
      state.loading = false
    }
  }

  // ==================== Audit & Service Probe ====================
  async function loadAuditLogs(limit = 100) {
    const res = await api.getAuditLogs(limit)
    state.auditLogs = Array.isArray(res) ? res : (res?.logs || [])
    return state.auditLogs
  }

  async function checkServices(ids = null) {
    const res = await api.checkServicesApi(ids)
    const results = res?.results || {}
    state.serviceStatuses = { ...state.serviceStatuses, ...results }
    return results
  }

  // ==================== Helper Methods ====================
  function getComputerCpus(cid) {
    return state.allHardware.cpus.filter(c => c.computerId === cid)
  }

  function getComputerRams(cid) {
    return state.allHardware.rams.filter(r => r.computerId === cid)
  }

  function getComputerDisks(cid) {
    return state.allHardware.disks.filter(d => d.computerId === cid)
  }

  function getComputerPcieDevices(cid) {
    return state.allHardware.pcieDevices.filter(p => p.computerId === cid)
  }

  function getComputerOsInstances(cid) {
    return state.allOsInstances.filter(os => os.computerId === cid)
  }

  function getHostOsInstances(cid) {
    return state.allOsInstances.filter(os => os.computerId === cid && !os.parentOsId)
  }

  function getOsInstanceById(id) {
    return state.allOsInstances.find(os => os.id === id)
  }

  function getOsInstanceName(id) {
    return getOsInstanceById(id)?.name || '未知'
  }

  function getOsServices(osId) {
    return state.services.filter(s => s.osInstanceId === osId)
  }

  function isIpOccupied(ip, excludeType = null, excludeId = null) {
    const target = ip?.trim()
    if (!target) return null
    const matchingOs = state.allOsInstances.find(os =>
      os.ipAddress?.trim() === target &&
      !(excludeType === 'os_instance' && os.id === excludeId)
    )
    if (matchingOs) return matchingOs.name
    const matchingService = state.services.find(s =>
      s.ip_address?.trim() === target &&
      !(excludeType === 'service' && s.id === excludeId)
    )
    if (matchingService) return matchingService.name
    return null
  }

  function suggestNextFreeIp(groupId = null) {
    const group = groupId != null
      ? state.ipGroups.find(g => g.id === groupId)
      : state.ipGroups[0]
    if (!group) return null
    const start = ipToInt(group.startIp)
    const end = ipToInt(group.endIp)
    if (start === null || end === null || end < start) return null

    const usedIps = new Set()
    state.allOsInstances.forEach(os => {
      if (os.ipAddress) usedIps.add(os.ipAddress.trim())
    })
    state.services.forEach(s => {
      if (s.ip_address) usedIps.add(s.ip_address.trim())
    })

    const maxScan = Math.min(end, start + 4095)
    for (let current = start; current <= maxScan; current += 1) {
      const candidate = intToIp(current)
      if (!usedIps.has(candidate)) return candidate
    }
    return null
  }

  function getProtocolColor(p) {
    const config = state.typeConfigs.find(t => t.category === 'protocol' && t.name === p)
    if (config) return `linear-gradient(135deg, ${config.color}, ${config.color})`
    return ({
      https: 'linear-gradient(135deg, #67C23A, #5da934)',
      http: 'linear-gradient(135deg, #036ea0, #0284c7)',
      ssh: 'linear-gradient(135deg, #909399, #7a7a7a)',
      tcp: 'linear-gradient(135deg, #E6A23C, #d4922e)'
    }[p] || 'linear-gradient(135deg, #036ea0, #0284c7)')
  }

  function getVmTagType(type) {
    const config = state.typeConfigs.find(t => t.category === 'os_type' && t.name === type)
    if (config) {
      const colorMap = { '#67C23A': 'success', '#409EFF': '', '#E6A23C': 'warning', '#F56C6C': 'danger', '#909399': 'info' }
      return colorMap[config.color] || ''
    }
    return ({ PVE: '', LXC: 'warning', VM: 'info', Linux: '', Windows: '' }[type] || '')
  }

  // ==================== Computer CRUD ====================
  async function syncHardwareAssignment(list, oldIds, newIds, computerId, updater) {
    for (const id of oldIds.filter(id => !newIds.includes(id))) {
      await updater(id, { computer_id: null })
      const item = list.find(x => x.id === id)
      if (item) item.computerId = null
    }
    for (const id of newIds.filter(id => !oldIds.includes(id))) {
      await updater(id, { computer_id: computerId })
      const item = list.find(x => x.id === id)
      if (item) item.computerId = computerId
    }
  }

  async function saveComputer(form, editingId = null) {
    const basePayload = {
      name: form.name,
      location: form.location,
      remarks: form.remarks,
      ipmi_url: form.ipmiUrl ?? form.ipmi_url ?? null,
      power_watts: form.powerWatts ?? form.power_watts ?? null
    }
    if (form.status !== undefined) {
      basePayload.status = form.status
    }

    if (editingId) {
      await api.updateComputer(editingId, basePayload)

      const oldComputer = state.computers.find(c => c.id === editingId)
      if (oldComputer) {
        await syncHardwareAssignment(state.allHardware.cpus, oldComputer.cpuIds || [], form.cpuIds || [], editingId, api.updateCpu)
        await syncHardwareAssignment(state.allHardware.rams, oldComputer.ramIds || [], form.ramIds || [], editingId, api.updateRam)
        await syncHardwareAssignment(state.allHardware.disks, oldComputer.diskIds || [], form.diskIds || [], editingId, api.updateDisk)
        if (form.pcieDeviceIds !== undefined) {
          await syncHardwareAssignment(
            state.allHardware.pcieDevices,
            oldComputer.pcieDeviceIds || [],
            form.pcieDeviceIds || [],
            editingId,
            api.updatePcieDevice
          )
        }
      }

      const fullRes = mapComputer(await api.getComputer(editingId))
      const idx = state.computers.findIndex(c => c.id === editingId)
      if (idx >= 0) state.computers[idx] = fullRes
    } else {
      const res = await api.createComputer(basePayload)
      const newId = res.id

      await syncHardwareAssignment(state.allHardware.cpus, [], form.cpuIds || [], newId, api.updateCpu)
      await syncHardwareAssignment(state.allHardware.rams, [], form.ramIds || [], newId, api.updateRam)
      await syncHardwareAssignment(state.allHardware.disks, [], form.diskIds || [], newId, api.updateDisk)
      if (form.pcieDeviceIds !== undefined) {
        await syncHardwareAssignment(state.allHardware.pcieDevices, [], form.pcieDeviceIds || [], newId, api.updatePcieDevice)
      }

      const fullRes = mapComputer(await api.getComputer(newId))
      state.computers.push(fullRes)

      if (fullRes.os_instances) {
        fullRes.os_instances.forEach(os => {
          const exists = state.allOsInstances.find(o => o.id === os.id)
          if (!exists) {
            state.allOsInstances.push({
              id: os.id,
              computerId: newId,
              computerName: fullRes.name,
              name: os.name,
              type: os.os_type,
              ipAddress: os.ip_address,
              macAddress: os.mac_address,
              port: os.port,
              pciePassthrough: os.pcie_passthrough,
              parentOsId: os.parent_os_id,
              notes: os.notes
            })
          }
        })
      }
    }
  }

  async function deleteComputerById(id) {
    await api.deleteComputer(id)
    const deletedOsIds = new Set(
      state.allOsInstances.filter(os => os.computerId === id).map(os => os.id)
    )
    state.computers = state.computers.filter(c => c.id !== id)
    state.allHardware.cpus.forEach(c => { if (c.computerId === id) c.computerId = null })
    state.allHardware.rams.forEach(r => { if (r.computerId === id) r.computerId = null })
    state.allHardware.disks.forEach(d => { if (d.computerId === id) d.computerId = null })
    state.allHardware.pcieDevices.forEach(p => { if (p.computerId === id) p.computerId = null })
    state.allOsInstances = state.allOsInstances.filter(os => os.computerId !== id)
    const deletedServiceIds = state.services
      .filter(s => deletedOsIds.has(s.osInstanceId))
      .map(s => s.id)
    state.services = state.services.filter(s => !deletedOsIds.has(s.osInstanceId))
    if (deletedServiceIds.length > 0) {
      const nextStatuses = { ...state.serviceStatuses }
      deletedServiceIds.forEach(sid => { delete nextStatuses[sid] })
      state.serviceStatuses = nextStatuses
    }
  }

  // ==================== Hardware CRUD ====================
  function extractAssetFields(form) {
    return {
      serial_number: form.serialNumber ?? form.serial_number ?? null,
      price: form.price ?? null,
      warranty_until: form.warrantyUntil ?? form.warranty_until ?? null,
      vendor: form.vendor ?? null,
      power_watts: form.powerWatts ?? form.power_watts ?? null
    }
  }

  async function saveHardware(type, form) {
    const assetFields = extractAssetFields(form)
    const computerId = form.computer_id ?? form.computerId ?? null
    if (type === 'cpu') {
      const payload = {
        model: form.model,
        cores: form.cores,
        clock_speed: form.clockSpeed,
        purchase_date: form.purchaseDate,
        remarks: form.remarks,
        computer_id: computerId,
        ...assetFields
      }
      const res = await api.createCpu(payload)
      state.allHardware.cpus.push(mapCpu(res))
    } else if (type === 'ram') {
      const payload = {
        brand: form.brand,
        model: form.model,
        capacity_gb: form.capacity,
        ram_type: form.type,
        purchase_date: form.purchaseDate,
        remarks: form.remarks,
        computer_id: computerId,
        ...assetFields
      }
      const res = await api.createRam(payload)
      state.allHardware.rams.push(mapRam(res))
    } else {
      const payload = {
        brand: form.brand,
        model: form.model,
        capacity_gb: form.capacity,
        interface: form.interface,
        file_system: form.fileSystem,
        mount_method: form.mountMethod,
        purpose: form.purpose,
        is_boot_disk: form.isBootDisk,
        purchase_date: form.purchaseDate,
        remarks: form.remarks,
        computer_id: computerId,
        ...assetFields
      }
      const res = await api.createDisk(payload)
      state.allHardware.disks.push(mapDisk(res))
    }
  }

  async function updateHardware(type, id, form) {
    const assetFields = extractAssetFields(form)
    const hasComputerId = form.computer_id !== undefined || form.computerId !== undefined
    const nextComputerId = form.computer_id !== undefined ? form.computer_id : form.computerId

    const refreshComputers = async (oldCid, newCid) => {
      const targets = new Set([oldCid, newCid].filter(Boolean))
      for (const cid of targets) {
        const fullRes = mapComputer(await api.getComputer(cid))
        const cIdx = state.computers.findIndex(c => c.id === cid)
        if (cIdx >= 0) state.computers[cIdx] = fullRes
      }
    }

    if (type === 'cpu') {
      const oldCid = state.allHardware.cpus.find(c => c.id === id)?.computerId ?? null
      const payload = {
        model: form.model,
        cores: form.cores,
        clock_speed: form.clockSpeed,
        purchase_date: form.purchaseDate,
        remarks: form.remarks,
        ...assetFields
      }
      if (hasComputerId) payload.computer_id = nextComputerId ?? null
      const res = await api.updateCpu(id, payload)
      const idx = state.allHardware.cpus.findIndex(c => c.id === id)
      if (idx >= 0) state.allHardware.cpus[idx] = mapCpu(res)
      if (hasComputerId && oldCid !== (nextComputerId ?? null)) {
        await refreshComputers(oldCid, nextComputerId ?? null)
      }
    } else if (type === 'ram') {
      const oldCid = state.allHardware.rams.find(r => r.id === id)?.computerId ?? null
      const payload = {
        brand: form.brand,
        model: form.model,
        capacity_gb: form.capacity,
        ram_type: form.type,
        purchase_date: form.purchaseDate,
        remarks: form.remarks,
        ...assetFields
      }
      if (hasComputerId) payload.computer_id = nextComputerId ?? null
      const res = await api.updateRam(id, payload)
      const idx = state.allHardware.rams.findIndex(r => r.id === id)
      if (idx >= 0) state.allHardware.rams[idx] = mapRam(res)
      if (hasComputerId && oldCid !== (nextComputerId ?? null)) {
        await refreshComputers(oldCid, nextComputerId ?? null)
      }
    } else {
      const oldCid = state.allHardware.disks.find(d => d.id === id)?.computerId ?? null
      const payload = {
        brand: form.brand,
        model: form.model,
        capacity_gb: form.capacity,
        interface: form.interface,
        file_system: form.fileSystem,
        mount_method: form.mountMethod,
        purpose: form.purpose,
        is_boot_disk: form.isBootDisk,
        purchase_date: form.purchaseDate,
        remarks: form.remarks,
        ...assetFields
      }
      if (hasComputerId) payload.computer_id = nextComputerId ?? null
      const res = await api.updateDisk(id, payload)
      const idx = state.allHardware.disks.findIndex(d => d.id === id)
      if (idx >= 0) state.allHardware.disks[idx] = mapDisk(res)
      if (hasComputerId && oldCid !== (nextComputerId ?? null)) {
        await refreshComputers(oldCid, nextComputerId ?? null)
      }
    }
  }

  async function deleteHardware(type, id) {
    if (type === 'cpu') {
      await api.deleteCpu(id)
      state.allHardware.cpus = state.allHardware.cpus.filter(c => c.id !== id)
    } else if (type === 'ram') {
      await api.deleteRam(id)
      state.allHardware.rams = state.allHardware.rams.filter(r => r.id !== id)
    } else {
      await api.deleteDisk(id)
      state.allHardware.disks = state.allHardware.disks.filter(d => d.id !== id)
    }
  }

  // ==================== PCIe Device CRUD ====================
  async function savePcieDevice(form) {
    const payload = {
      name: form.name,
      device_type: form.deviceType ?? form.device_type ?? '',
      model: form.model,
      purchase_date: form.purchaseDate ?? form.purchase_date ?? null,
      remarks: form.remarks,
      computer_id: form.computer_id ?? form.computerId ?? null,
      ...extractAssetFields(form)
    }
    const res = await api.createPcieDevice(payload)
    const mapped = mapPcieDevice(res)
    state.allHardware.pcieDevices.push(mapped)
    if (mapped.computerId) {
      const fullRes = mapComputer(await api.getComputer(mapped.computerId))
      const cIdx = state.computers.findIndex(c => c.id === mapped.computerId)
      if (cIdx >= 0) state.computers[cIdx] = fullRes
    }
    return mapped
  }

  async function updatePcieDevice(id, form) {
    const oldCid = state.allHardware.pcieDevices.find(p => p.id === id)?.computerId ?? null
    const hasComputerId = form.computer_id !== undefined || form.computerId !== undefined
    const nextComputerId = form.computer_id !== undefined ? form.computer_id : form.computerId
    const payload = {
      name: form.name,
      device_type: form.deviceType ?? form.device_type ?? '',
      model: form.model,
      purchase_date: form.purchaseDate ?? form.purchase_date ?? null,
      remarks: form.remarks,
      ...extractAssetFields(form)
    }
    if (hasComputerId) payload.computer_id = nextComputerId ?? null
    const res = await api.updatePcieDevice(id, payload)
    const mapped = mapPcieDevice(res)
    const idx = state.allHardware.pcieDevices.findIndex(p => p.id === id)
    if (idx >= 0) state.allHardware.pcieDevices[idx] = mapped
    if (hasComputerId && oldCid !== (nextComputerId ?? null)) {
      const targets = new Set([oldCid, nextComputerId ?? null].filter(Boolean))
      for (const cid of targets) {
        const fullRes = mapComputer(await api.getComputer(cid))
        const cIdx = state.computers.findIndex(c => c.id === cid)
        if (cIdx >= 0) state.computers[cIdx] = fullRes
      }
    }
    return mapped
  }

  async function deletePcieDevice(id) {
    const oldCid = state.allHardware.pcieDevices.find(p => p.id === id)?.computerId ?? null
    await api.deletePcieDevice(id)
    state.allHardware.pcieDevices = state.allHardware.pcieDevices.filter(p => p.id !== id)
    if (oldCid) {
      const fullRes = mapComputer(await api.getComputer(oldCid))
      const cIdx = state.computers.findIndex(c => c.id === oldCid)
      if (cIdx >= 0) state.computers[cIdx] = fullRes
    }
  }

  // ==================== OS Instance CRUD ====================
  async function saveOsInstance(computerId, form) {
    const res = await api.createOsInstance(computerId, {
      name: form.name,
      os_type: form.os_type,
      parent_os_id: form.parent_os_id || null,
      ip_address: form.ip_address,
      port: form.port ?? null,
      mac_address: form.mac_address,
      pcie_passthrough: form.pcie_passthrough ?? null,
      notes: form.notes
    })

    const computer = state.computers.find(c => c.id === computerId)
    const newOs = {
      id: res.id,
      computerId: computerId,
      computerName: computer?.name,
      name: res.name,
      type: res.os_type,
      ipAddress: res.ip_address,
      macAddress: res.mac_address,
      port: res.port,
      pciePassthrough: res.pcie_passthrough,
      parentOsId: res.parent_os_id,
      notes: res.notes
    }
    state.allOsInstances.push(newOs)

    const fullRes = mapComputer(await api.getComputer(computerId))
    const idx = state.computers.findIndex(c => c.id === computerId)
    if (idx >= 0) state.computers[idx] = fullRes
    return newOs
  }

  async function updateOsInstanceById(id, form) {
    const existing = state.allOsInstances.find(os => os.id === id)
    const res = await api.updateOsInstance(id, {
      name: form.name,
      os_type: form.os_type,
      parent_os_id: form.parent_os_id || null,
      ip_address: form.ip_address,
      port: form.port ?? null,
      mac_address: form.mac_address,
      pcie_passthrough: form.pcie_passthrough ?? null,
      notes: form.notes
    })
    const idx = state.allOsInstances.findIndex(os => os.id === id)
    if (idx >= 0) {
      state.allOsInstances[idx] = {
        ...state.allOsInstances[idx],
        name: res.name,
        type: res.os_type,
        ipAddress: res.ip_address,
        macAddress: res.mac_address,
        port: res.port,
        pciePassthrough: res.pcie_passthrough,
        parentOsId: res.parent_os_id,
        notes: res.notes
      }
    }
    const computerId = existing?.computerId
    if (computerId) {
      const fullRes = mapComputer(await api.getComputer(computerId))
      const cIdx = state.computers.findIndex(c => c.id === computerId)
      if (cIdx >= 0) state.computers[cIdx] = fullRes
    }
  }

  async function deleteOsInstanceById(id) {
    const os = state.allOsInstances.find(o => o.id === id)
    const computerId = os?.computerId

    await api.deleteOsInstance(id)
    state.allOsInstances = state.allOsInstances.filter(o => o.id !== id)
    state.allOsInstances.forEach(o => {
      if (o.parentOsId === id) o.parentOsId = null
    })
    const deletedServiceIds = state.services
      .filter(s => s.osInstanceId === id)
      .map(s => s.id)
    state.services = state.services.filter(s => s.osInstanceId !== id)
    if (deletedServiceIds.length > 0) {
      const nextStatuses = { ...state.serviceStatuses }
      deletedServiceIds.forEach(sid => { delete nextStatuses[sid] })
      state.serviceStatuses = nextStatuses
    }

    if (computerId) {
      const fullRes = mapComputer(await api.getComputer(computerId))
      const idx = state.computers.findIndex(c => c.id === computerId)
      if (idx >= 0) state.computers[idx] = fullRes
    }
  }

  // ==================== Service CRUD ====================
  async function saveService(osInstanceId, form, editingId = null) {
    if (editingId) {
      const res = await api.updateService(editingId, form)
      const idx = state.services.findIndex(s => s.id === editingId)
      if (idx >= 0) {
        const nextOsId = res?.os_instance_id ?? form.osInstanceId ?? form.os_instance_id ?? state.services[idx].osInstanceId
        state.services[idx] = {
          ...state.services[idx],
          ...form,
          ...(res || {}),
          osInstanceId: nextOsId,
          os_instance_id: nextOsId
        }
      }
    } else {
      const res = await api.createService(osInstanceId, form)
      state.services.push({ ...res, osInstanceId: res?.os_instance_id ?? osInstanceId })
    }
  }

  async function deleteServiceById(id) {
    await api.deleteService(id)
    state.services = state.services.filter(s => s.id !== id)
    if (state.serviceStatuses[id]) {
      const next = { ...state.serviceStatuses }
      delete next[id]
      state.serviceStatuses = next
    }
  }

  // ==================== IP Group CRUD ====================
  async function saveIpGroup(form, editingId = null) {
    const payload = {
      name: form.name,
      subnet: form.subnet,
      startIp: form.startIp,
      endIp: form.endIp,
      vlanId: form.vlanId ?? form.vlan_id ?? null,
      gateway: form.gateway ?? null,
      dns: form.dns ?? null
    }

    if (editingId) {
      const res = await api.updateIpGroup(editingId, payload)
      const idx = state.ipGroups.findIndex(g => g.id === editingId)
      if (idx >= 0) state.ipGroups[idx] = mapIpGroup({ ...payload, ...(res || {}), id: res?.id ?? editingId })
    } else {
      const res = await api.createIpGroup(payload)
      state.ipGroups.push(mapIpGroup({ ...payload, ...(res || {}) }))
    }
  }

  async function deleteIpGroupById(id) {
    await api.deleteIpGroup(id)
    state.ipGroups = state.ipGroups.filter(g => g.id !== id)
  }

  // ==================== Type Config CRUD ====================
  async function addTypeConfig(category, name, color) {
    if (state.typeConfigs.some(t => t.category === category && t.name === name)) {
      throw new Error('该配置项已存在')
    }
    try {
      const res = await api.createTypeConfig({ category, name, color: color || '#036ea0' })
      state.typeConfigs.push(res)
      return res
    } catch (e) {
      throw new Error(e.response?.data?.error || e.message)
    }
  }

  async function updateTypeConfigById(id, data) {
    const existing = state.typeConfigs.find(t => t.id === id)
    const category = data.category || existing?.category
    if (data.name && state.typeConfigs.some(t => t.id !== id && t.category === category && t.name === data.name)) {
      throw new Error('该配置项已存在')
    }
    try {
      await api.updateTypeConfig(id, data)
      const idx = state.typeConfigs.findIndex(t => t.id === id)
      if (idx >= 0) Object.assign(state.typeConfigs[idx], data)
    } catch (e) {
      throw new Error(e.response?.data?.error || e.message)
    }
  }

  async function deleteTypeConfigById(id) {
    try {
      await api.deleteTypeConfig(id)
      state.typeConfigs = state.typeConfigs.filter(t => t.id !== id)
    } catch (e) {
      throw new Error(e.response?.data?.error || e.message)
    }
  }

  // ==================== Export / Import ====================
  async function exportData() {
    const data = await api.exportDataApi()
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' })
    triggerBlobDownload(blob, `homelab-data-${new Date().toISOString().slice(0, 10)}.json`)
  }

  async function exportMarkdown() {
    const blob = await api.exportMarkdownApi()
    triggerBlobDownload(blob, 'homelab_inventory.md')
  }

  async function exportCsv() {
    const blob = await api.exportCsvApi()
    triggerBlobDownload(blob, 'homelab_inventory.csv')
  }

  async function importData(file, mode = 'replace') {
    const text = await new Promise((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = (e) => resolve(e.target.result)
      reader.onerror = () => reject(new Error('Failed to read file'))
      reader.readAsText(file)
    })
    const payload = JSON.parse(text)
    const res = await api.importDataApi(payload, mode)
    await loadData()
    return res
  }

  const store = {
    // State
    state,

    // Computed
    totalCpuCores,
    totalRam,
    totalDisk,
    totalCost,
    totalPowerWatts,
    totalVms,
    recentVms,
    osTypeConfigs,
    protocolConfigs,
    serviceTypeConfigs,
    ipUtilization,

    // Auth
    checkAuth,
    login,
    logout,

    // Data Loading & Ops
    loadData,
    loadAuditLogs,
    checkServices,

    // Helper Methods
    getComputerCpus,
    getComputerRams,
    getComputerDisks,
    getComputerPcieDevices,
    getComputerOsInstances,
    getHostOsInstances,
    getOsInstanceById,
    getOsInstanceName,
    getOsServices,
    getProtocolColor,
    getVmTagType,
    formatCapacity,
    copyToClipboard,
    isIpOccupied,
    suggestNextFreeIp,
    getSmartServiceAction,
    getDefaultPortForProtocol,

    // CRUD Operations
    saveComputer,
    deleteComputer: deleteComputerById,
    saveHardware,
    updateHardware,
    deleteHardware,
    savePcieDevice,
    updatePcieDevice,
    deletePcieDevice,
    saveOsInstance,
    updateOsInstance: updateOsInstanceById,
    deleteOsInstance: deleteOsInstanceById,
    saveService,
    deleteService: deleteServiceById,
    saveIpGroup,
    deleteIpGroup: deleteIpGroupById,
    addTypeConfig,
    updateTypeConfig: updateTypeConfigById,
    deleteTypeConfig: deleteTypeConfigById,

    // Export / Import
    exportData,
    exportMarkdown,
    exportCsv,
    importData
  }

  provide(STORE_KEY, store)
  return store
}

export function useAppStore() {
  const store = inject(STORE_KEY)
  if (!store) {
    throw new Error('App store not provided. Make sure AppStore is installed.')
  }
  return store
}

export { STORE_KEY }
