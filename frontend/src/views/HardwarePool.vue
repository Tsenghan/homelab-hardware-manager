<template>
  <div class="hardware-pool">
    <div class="view-header">
      <h2 class="page-title">
        硬件库
        <span class="hardware-tabs">
          <el-tag
            :type="hardwareTab === 'cpu' ? 'primary' : 'info'"
            :class="{ 'tab-active': hardwareTab === 'cpu' }"
            @click="hardwareTab = 'cpu'"
          >
            <Cpu theme="outline" size="14" stroke="currentColor" /> CPU
          </el-tag>
          <el-tag
            :type="hardwareTab === 'ram' ? 'primary' : 'info'"
            :class="{ 'tab-active': hardwareTab === 'ram' }"
            @click="hardwareTab = 'ram'"
          >
            <MemoryOne theme="outline" size="14" stroke="currentColor" /> 内存
          </el-tag>
          <el-tag
            :type="hardwareTab === 'disk' ? 'primary' : 'info'"
            :class="{ 'tab-active': hardwareTab === 'disk' }"
            @click="hardwareTab = 'disk'"
          >
            <HardDisk theme="outline" size="14" stroke="currentColor" /> 硬盘
          </el-tag>
          <el-tag
            :type="hardwareTab === 'pcie' ? 'primary' : 'info'"
            :class="{ 'tab-active': hardwareTab === 'pcie' }"
            @click="hardwareTab = 'pcie'"
          >
            <Chip theme="outline" size="14" stroke="currentColor" /> PCIe 设备
          </el-tag>
        </span>
      </h2>
      <div class="toolbar-actions">
        <el-input
          v-model="searchQuery"
          placeholder="搜索品牌、型号、SN、备注..."
          clearable
          style="width: 220px"
        >
          <template #prefix><el-icon><Search /></el-icon></template>
        </el-input>
        <el-radio-group v-model="statusFilter" size="default">
          <el-radio-button value="all">全部</el-radio-button>
          <el-radio-button value="idle">闲置</el-radio-button>
          <el-radio-button value="assigned">已分配</el-radio-button>
        </el-radio-group>
        <el-button type="primary" @click="openAddDialog">
          <el-icon><Plus /></el-icon> {{ addButtonLabel }}
        </el-button>
      </div>
    </div>

    <!-- CPU Table -->
    <div v-if="hardwareTab === 'cpu'" v-loading="store.state.loading" class="hardware-section">
      <div class="table-scroll">
        <table class="hardware-table">
          <thead>
            <tr>
              <th>型号</th>
              <th>核心数</th>
              <th>主频</th>
              <th>供应商</th>
              <th>序列号</th>
              <th>价格</th>
              <th>功耗</th>
              <th>质保至</th>
              <th>购买日期</th>
              <th>备注</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="cpu in filteredCpus" :key="cpu.id">
              <td><span class="tech-data">{{ cpu.model }}</span></td>
              <td><span v-if="cpu.cores != null" class="tech-data">{{ cpu.cores }} 核</span><span v-else>-</span></td>
              <td><span v-if="cpu.clockSpeed != null" class="tech-data">{{ cpu.clockSpeed }} GHz</span><span v-else>-</span></td>
              <td>{{ cpu.vendor || '-' }}</td>
              <td><span v-if="cpu.serialNumber" class="mono-text">{{ cpu.serialNumber }}</span><span v-else>-</span></td>
              <td>{{ formatPrice(cpu.price) }}</td>
              <td>{{ formatPower(cpu.powerWatts) }}</td>
              <td>{{ cpu.warrantyUntil || '-' }}</td>
              <td>{{ cpu.purchaseDate || '-' }}</td>
              <td>{{ cpu.remarks || '-' }}</td>
              <td>
                <el-tag v-if="cpu.computerId" size="small" type="success">
                  {{ getComputerName(cpu.computerId) }}
                </el-tag>
                <el-tag v-else size="small" type="info">闲置</el-tag>
              </td>
              <td class="actions-cell">
                <el-button size="small" @click="openHardwareEdit('cpu', cpu)">编辑</el-button>
                <el-tooltip
                  :disabled="!cpu.computerId"
                  content="已分配至主机，请先解绑后再删除"
                  placement="top"
                >
                  <span class="btn-tooltip-wrap">
                    <el-button
                      size="small"
                      type="danger"
                      :disabled="!!cpu.computerId"
                      @click="confirmDeleteHardware('cpu', cpu)"
                    >
                      删除
                    </el-button>
                  </span>
                </el-tooltip>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <el-empty v-if="!store.state.loading && store.state.allHardware.cpus.length === 0" description="暂无CPU数据" />
      <el-empty v-else-if="!store.state.loading && filteredCpus.length === 0" description="没有匹配的CPU数据" />
    </div>

    <!-- RAM Table -->
    <div v-if="hardwareTab === 'ram'" v-loading="store.state.loading" class="hardware-section">
      <div class="table-scroll">
        <table class="hardware-table">
          <thead>
            <tr>
              <th>品牌</th>
              <th>型号</th>
              <th>容量</th>
              <th>类型</th>
              <th>供应商</th>
              <th>序列号</th>
              <th>价格</th>
              <th>功耗</th>
              <th>质保至</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="ram in filteredRams" :key="ram.id">
              <td>{{ ram.brand }}</td>
              <td>{{ ram.model }}</td>
              <td><span class="tech-data">{{ formatCapacity(ram.capacity) }}</span></td>
              <td><span class="tech-data">{{ ram.type }}</span></td>
              <td>{{ ram.vendor || '-' }}</td>
              <td><span v-if="ram.serialNumber" class="mono-text">{{ ram.serialNumber }}</span><span v-else>-</span></td>
              <td>{{ formatPrice(ram.price) }}</td>
              <td>{{ formatPower(ram.powerWatts) }}</td>
              <td>{{ ram.warrantyUntil || '-' }}</td>
              <td>
                <el-tag v-if="ram.computerId" size="small" type="success">
                  {{ getComputerName(ram.computerId) }}
                </el-tag>
                <el-tag v-else size="small" type="info">闲置</el-tag>
              </td>
              <td class="actions-cell">
                <el-button size="small" @click="openHardwareEdit('ram', ram)">编辑</el-button>
                <el-tooltip
                  :disabled="!ram.computerId"
                  content="已分配至主机，请先解绑后再删除"
                  placement="top"
                >
                  <span class="btn-tooltip-wrap">
                    <el-button
                      size="small"
                      type="danger"
                      :disabled="!!ram.computerId"
                      @click="confirmDeleteHardware('ram', ram)"
                    >
                      删除
                    </el-button>
                  </span>
                </el-tooltip>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <el-empty v-if="!store.state.loading && store.state.allHardware.rams.length === 0" description="暂无内存数据" />
      <el-empty v-else-if="!store.state.loading && filteredRams.length === 0" description="没有匹配的内存数据" />
    </div>

    <!-- Disk Table -->
    <div v-if="hardwareTab === 'disk'" v-loading="store.state.loading" class="hardware-section">
      <div class="table-scroll">
        <table class="hardware-table">
          <thead>
            <tr>
              <th>品牌</th>
              <th>型号</th>
              <th>容量</th>
              <th>物理接口</th>
              <th>文件系统</th>
              <th>挂载方式</th>
              <th>用途</th>
              <th>供应商</th>
              <th>序列号</th>
              <th>价格</th>
              <th>功耗</th>
              <th>质保至</th>
              <th>备注</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="disk in filteredDisks" :key="disk.id">
              <td>{{ disk.brand }}</td>
              <td>{{ disk.model }}</td>
              <td><span class="tech-data">{{ formatCapacity(disk.capacity) }}</span></td>
              <td>{{ disk.interface || '-' }}</td>
              <td>{{ disk.fileSystem || '-' }}</td>
              <td>{{ disk.mountMethod || '-' }}</td>
              <td>{{ disk.purpose || '-' }}</td>
              <td>{{ disk.vendor || '-' }}</td>
              <td><span v-if="disk.serialNumber" class="mono-text">{{ disk.serialNumber }}</span><span v-else>-</span></td>
              <td>{{ formatPrice(disk.price) }}</td>
              <td>{{ formatPower(disk.powerWatts) }}</td>
              <td>{{ disk.warrantyUntil || '-' }}</td>
              <td>{{ disk.remarks || '-' }}</td>
              <td>
                <el-tag v-if="disk.computerId" size="small" type="success">
                  {{ getComputerName(disk.computerId) }}
                </el-tag>
                <el-tag v-else size="small" type="info">闲置</el-tag>
              </td>
              <td class="actions-cell">
                <el-button size="small" @click="openHardwareEdit('disk', disk)">编辑</el-button>
                <el-tooltip
                  :disabled="!disk.computerId"
                  content="已分配至主机，请先解绑后再删除"
                  placement="top"
                >
                  <span class="btn-tooltip-wrap">
                    <el-button
                      size="small"
                      type="danger"
                      :disabled="!!disk.computerId"
                      @click="confirmDeleteHardware('disk', disk)"
                    >
                      删除
                    </el-button>
                  </span>
                </el-tooltip>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <el-empty v-if="!store.state.loading && store.state.allHardware.disks.length === 0" description="暂无硬盘数据" />
      <el-empty v-else-if="!store.state.loading && filteredDisks.length === 0" description="没有匹配的硬盘数据" />
    </div>

    <!-- PCIe Devices Table -->
    <div v-if="hardwareTab === 'pcie'" v-loading="store.state.loading" class="hardware-section">
      <div class="table-scroll">
        <table class="hardware-table">
          <thead>
            <tr>
              <th>名称</th>
              <th>类型</th>
              <th>型号</th>
              <th>供应商</th>
              <th>序列号</th>
              <th>价格</th>
              <th>功耗</th>
              <th>质保至</th>
              <th>购买日期</th>
              <th>备注</th>
              <th>状态</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="pcie in filteredPcieDevices" :key="pcie.id">
              <td><span class="tech-data">{{ pcie.name }}</span></td>
              <td><el-tag size="small" effect="plain">{{ pcie.deviceType || '其他' }}</el-tag></td>
              <td>{{ pcie.model || '-' }}</td>
              <td>{{ pcie.vendor || '-' }}</td>
              <td><span v-if="pcie.serialNumber" class="mono-text">{{ pcie.serialNumber }}</span><span v-else>-</span></td>
              <td>{{ formatPrice(pcie.price) }}</td>
              <td>{{ formatPower(pcie.powerWatts) }}</td>
              <td>{{ pcie.warrantyUntil || '-' }}</td>
              <td>{{ pcie.purchaseDate || '-' }}</td>
              <td>{{ pcie.remarks || '-' }}</td>
              <td>
                <el-tag v-if="pcie.computerId" size="small" type="success">
                  {{ getComputerName(pcie.computerId) }}
                </el-tag>
                <el-tag v-else size="small" type="info">闲置</el-tag>
              </td>
              <td class="actions-cell">
                <el-button size="small" @click="openHardwareEdit('pcie', pcie)">编辑</el-button>
                <el-tooltip
                  :disabled="!pcie.computerId"
                  content="已分配至主机，请先解绑后再删除"
                  placement="top"
                >
                  <span class="btn-tooltip-wrap">
                    <el-button
                      size="small"
                      type="danger"
                      :disabled="!!pcie.computerId"
                      @click="confirmDeleteHardware('pcie', pcie)"
                    >
                      删除
                    </el-button>
                  </span>
                </el-tooltip>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
      <el-empty v-if="!store.state.loading && (store.state.allHardware.pcieDevices || []).length === 0" description="暂无PCIe设备数据" />
      <el-empty v-else-if="!store.state.loading && filteredPcieDevices.length === 0" description="没有匹配的PCIe设备" />
    </div>

    <!-- Hardware Add Dialog -->
    <el-dialog v-model="showDialog" :title="addDialogTitle" width="600px">
      <el-form ref="addFormRef" :model="hardwareForm[hardwareTab]" :rules="getRules(hardwareTab)" label-width="95px">
        <template v-if="hardwareTab === 'cpu'">
          <el-form-item label="型号" prop="model"><el-input v-model="hardwareForm.cpu.model" placeholder="如 Intel Xeon E-2286G" /></el-form-item>
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="核心数"><el-input-number v-model="hardwareForm.cpu.cores" :min="1" :max="256" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="主频(GHz)"><el-input-number v-model="hardwareForm.cpu.clockSpeed" :min="0.1" :max="10" :step="0.1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="供应商"><el-input v-model="hardwareForm.cpu.vendor" placeholder="如 京东/咸鱼" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="序列号"><el-input v-model="hardwareForm.cpu.serialNumber" placeholder="SN" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="价格 (¥)"><el-input-number v-model="hardwareForm.cpu.price" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="功耗 (W)"><el-input-number v-model="hardwareForm.cpu.powerWatts" :min="0" :precision="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="购买日期"><el-date-picker v-model="hardwareForm.cpu.purchaseDate" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="质保至"><el-date-picker v-model="hardwareForm.cpu.warrantyUntil" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" /></el-form-item></el-col>
          </el-row>
          <el-form-item label="备注"><el-input v-model="hardwareForm.cpu.remarks" placeholder="备注信息" /></el-form-item>
        </template>

        <template v-if="hardwareTab === 'ram'">
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="品牌"><el-input v-model="hardwareForm.ram.brand" placeholder="如 Samsung" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="型号" prop="model"><el-input v-model="hardwareForm.ram.model" placeholder="如 M393A2G40AB2" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="容量(GB)"><el-input-number v-model="hardwareForm.ram.capacity" :min="1" :max="2048" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12">
              <el-form-item label="类型">
                <el-select v-model="hardwareForm.ram.type" placeholder="选择类型" allow-create filterable style="width:100%">
                  <el-option label="DDR3" value="DDR3" />
                  <el-option label="DDR4" value="DDR4" />
                  <el-option label="DDR5" value="DDR5" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12"><el-form-item label="供应商"><el-input v-model="hardwareForm.ram.vendor" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="序列号"><el-input v-model="hardwareForm.ram.serialNumber" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="价格 (¥)"><el-input-number v-model="hardwareForm.ram.price" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="功耗 (W)"><el-input-number v-model="hardwareForm.ram.powerWatts" :min="0" :precision="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="购买日期"><el-date-picker v-model="hardwareForm.ram.purchaseDate" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="质保至"><el-date-picker v-model="hardwareForm.ram.warrantyUntil" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" /></el-form-item></el-col>
          </el-row>
          <el-form-item label="备注"><el-input v-model="hardwareForm.ram.remarks" placeholder="备注信息" /></el-form-item>
        </template>

        <template v-if="hardwareTab === 'disk'">
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="品牌"><el-input v-model="hardwareForm.disk.brand" placeholder="如 Samsung" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="型号" prop="model"><el-input v-model="hardwareForm.disk.model" placeholder="如 PM983" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="容量(GB)"><el-input-number v-model="hardwareForm.disk.capacity" :min="1" :max="100000" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12">
              <el-form-item label="物理接口">
                <el-select v-model="hardwareForm.disk.interface" placeholder="选择物理接口" style="width:100%" allow-create filterable>
                  <el-option v-for="opt in diskInterfaceOptions" :key="opt" :label="opt" :value="opt" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="文件系统">
                <el-select v-model="hardwareForm.disk.fileSystem" placeholder="选择文件系统" style="width:100%" allow-create filterable>
                  <el-option v-for="opt in diskFileSystemOptions" :key="opt" :label="opt" :value="opt" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="挂载方式">
                <el-select v-model="hardwareForm.disk.mountMethod" placeholder="选择挂载方式" style="width:100%" allow-create filterable>
                  <el-option v-for="opt in diskMountMethodOptions" :key="opt" :label="opt" :value="opt" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12"><el-form-item label="用途"><el-input v-model="hardwareForm.disk.purpose" placeholder="如 数据存储" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="系统盘"><el-switch v-model="hardwareForm.disk.isBootDisk" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="供应商"><el-input v-model="hardwareForm.disk.vendor" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="序列号"><el-input v-model="hardwareForm.disk.serialNumber" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="价格 (¥)"><el-input-number v-model="hardwareForm.disk.price" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="功耗 (W)"><el-input-number v-model="hardwareForm.disk.powerWatts" :min="0" :precision="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="购买日期"><el-date-picker v-model="hardwareForm.disk.purchaseDate" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="质保至"><el-date-picker v-model="hardwareForm.disk.warrantyUntil" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" /></el-form-item></el-col>
          </el-row>
          <el-form-item label="备注"><el-input v-model="hardwareForm.disk.remarks" placeholder="备注信息" /></el-form-item>
        </template>

        <template v-if="hardwareTab === 'pcie'">
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="设备名称" prop="name"><el-input v-model="hardwareForm.pcie.name" placeholder="如 RTX 4090 / X520-DA2" /></el-form-item></el-col>
            <el-col :span="12">
              <el-form-item label="设备类型">
                <el-select v-model="hardwareForm.pcie.deviceType" placeholder="选择类型" allow-create filterable style="width:100%">
                  <el-option label="GPU" value="GPU" />
                  <el-option label="HBA" value="HBA" />
                  <el-option label="万兆网卡" value="万兆网卡" />
                  <el-option label="阵列卡" value="阵列卡" />
                  <el-option label="其他" value="其他" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12"><el-form-item label="型号"><el-input v-model="hardwareForm.pcie.model" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="供应商"><el-input v-model="hardwareForm.pcie.vendor" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="序列号"><el-input v-model="hardwareForm.pcie.serialNumber" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="价格 (¥)"><el-input-number v-model="hardwareForm.pcie.price" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="功耗 (W)"><el-input-number v-model="hardwareForm.pcie.powerWatts" :min="0" :precision="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="购买日期"><el-date-picker v-model="hardwareForm.pcie.purchaseDate" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="质保至"><el-date-picker v-model="hardwareForm.pcie.warrantyUntil" type="date" value-format="YYYY-MM-DD" placeholder="选择日期" style="width:100%" /></el-form-item></el-col>
          </el-row>
          <el-form-item label="备注"><el-input v-model="hardwareForm.pcie.remarks" placeholder="备注信息" /></el-form-item>
        </template>
      </el-form>
      <template #footer>
        <el-button @click="showDialog = false">取消</el-button>
        <el-button type="primary" @click="saveHardware">保存</el-button>
      </template>
    </el-dialog>

    <!-- Hardware Edit Dialog -->
    <el-dialog v-model="showHardwareEditDialog" :title="editDialogTitle" width="600px">
      <el-form ref="editFormRef" :model="hardwareEditForm" :rules="getRules(editingHardware.type)" label-width="95px">
        <el-form-item label="所属主机">
          <el-select
            v-model="hardwareEditForm.computerId"
            clearable
            filterable
            placeholder="闲置（未分配）"
            style="width: 100%"
          >
            <el-option
              v-for="comp in store.state.computers"
              :key="comp.id"
              :label="comp.name"
              :value="comp.id"
            />
          </el-select>
        </el-form-item>

        <template v-if="editingHardware.type === 'cpu'">
          <el-form-item label="型号" prop="model"><el-input v-model="hardwareEditForm.model" /></el-form-item>
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="核心数"><el-input-number v-model="hardwareEditForm.cores" :min="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="主频 (GHz)"><el-input-number v-model="hardwareEditForm.clockSpeed" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="供应商"><el-input v-model="hardwareEditForm.vendor" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="序列号"><el-input v-model="hardwareEditForm.serialNumber" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="价格 (¥)"><el-input-number v-model="hardwareEditForm.price" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="功耗 (W)"><el-input-number v-model="hardwareEditForm.powerWatts" :min="0" :precision="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="购买日期"><el-date-picker v-model="hardwareEditForm.purchaseDate" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="质保至"><el-date-picker v-model="hardwareEditForm.warrantyUntil" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
          </el-row>
          <el-form-item label="备注"><el-input v-model="hardwareEditForm.remarks" /></el-form-item>
        </template>

        <template v-else-if="editingHardware.type === 'ram'">
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="品牌"><el-input v-model="hardwareEditForm.brand" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="型号" prop="model"><el-input v-model="hardwareEditForm.model" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="容量 (GB)"><el-input-number v-model="hardwareEditForm.capacity" :min="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12">
              <el-form-item label="类型">
                <el-select v-model="hardwareEditForm.type" allow-create filterable style="width:100%">
                  <el-option label="DDR3" value="DDR3" />
                  <el-option label="DDR4" value="DDR4" />
                  <el-option label="DDR5" value="DDR5" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12"><el-form-item label="供应商"><el-input v-model="hardwareEditForm.vendor" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="序列号"><el-input v-model="hardwareEditForm.serialNumber" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="价格 (¥)"><el-input-number v-model="hardwareEditForm.price" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="功耗 (W)"><el-input-number v-model="hardwareEditForm.powerWatts" :min="0" :precision="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="购买日期"><el-date-picker v-model="hardwareEditForm.purchaseDate" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="质保至"><el-date-picker v-model="hardwareEditForm.warrantyUntil" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
          </el-row>
          <el-form-item label="备注"><el-input v-model="hardwareEditForm.remarks" /></el-form-item>
        </template>

        <template v-else-if="editingHardware.type === 'pcie'">
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="设备名称" prop="name"><el-input v-model="hardwareEditForm.name" /></el-form-item></el-col>
            <el-col :span="12">
              <el-form-item label="设备类型">
                <el-select v-model="hardwareEditForm.deviceType" allow-create filterable style="width:100%">
                  <el-option label="GPU" value="GPU" />
                  <el-option label="HBA" value="HBA" />
                  <el-option label="万兆网卡" value="万兆网卡" />
                  <el-option label="阵列卡" value="阵列卡" />
                  <el-option label="其他" value="其他" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12"><el-form-item label="型号"><el-input v-model="hardwareEditForm.model" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="供应商"><el-input v-model="hardwareEditForm.vendor" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="序列号"><el-input v-model="hardwareEditForm.serialNumber" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="价格 (¥)"><el-input-number v-model="hardwareEditForm.price" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="功耗 (W)"><el-input-number v-model="hardwareEditForm.powerWatts" :min="0" :precision="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="购买日期"><el-date-picker v-model="hardwareEditForm.purchaseDate" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="质保至"><el-date-picker v-model="hardwareEditForm.warrantyUntil" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
          </el-row>
          <el-form-item label="备注"><el-input v-model="hardwareEditForm.remarks" /></el-form-item>
        </template>

        <template v-else>
          <el-row :gutter="12">
            <el-col :span="12"><el-form-item label="品牌"><el-input v-model="hardwareEditForm.brand" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="型号" prop="model"><el-input v-model="hardwareEditForm.model" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="容量 (GB)"><el-input-number v-model="hardwareEditForm.capacity" :min="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12">
              <el-form-item label="物理接口">
                <el-select v-model="hardwareEditForm.interface" style="width:100%" allow-create filterable>
                  <el-option v-for="opt in diskInterfaceOptions" :key="opt" :label="opt" :value="opt" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="文件系统">
                <el-select v-model="hardwareEditForm.fileSystem" style="width:100%" allow-create filterable>
                  <el-option v-for="opt in diskFileSystemOptions" :key="opt" :label="opt" :value="opt" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item label="挂载方式">
                <el-select v-model="hardwareEditForm.mountMethod" style="width:100%" allow-create filterable>
                  <el-option v-for="opt in diskMountMethodOptions" :key="opt" :label="opt" :value="opt" />
                </el-select>
              </el-form-item>
            </el-col>
            <el-col :span="12"><el-form-item label="用途"><el-input v-model="hardwareEditForm.purpose" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="启动盘"><el-switch v-model="hardwareEditForm.isBootDisk" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="供应商"><el-input v-model="hardwareEditForm.vendor" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="序列号"><el-input v-model="hardwareEditForm.serialNumber" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="价格 (¥)"><el-input-number v-model="hardwareEditForm.price" :min="0" :precision="2" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="功耗 (W)"><el-input-number v-model="hardwareEditForm.powerWatts" :min="0" :precision="1" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="购买日期"><el-date-picker v-model="hardwareEditForm.purchaseDate" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
            <el-col :span="12"><el-form-item label="质保至"><el-date-picker v-model="hardwareEditForm.warrantyUntil" type="date" value-format="YYYY-MM-DD" style="width:100%" /></el-form-item></el-col>
          </el-row>
          <el-form-item label="备注"><el-input v-model="hardwareEditForm.remarks" /></el-form-item>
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
import { ref, computed, nextTick } from 'vue'
import { Plus, Search } from '@element-plus/icons-vue'
import { Cpu, MemoryOne, HardDisk, Chip } from '@icon-park/vue-next'
import { useAppStore } from '../stores/app'
import { ElMessage, ElMessageBox } from 'element-plus'

const store = useAppStore()

const diskInterfaceOptions = computed(() =>
  store.state.typeConfigs.filter(t => t.category === 'disk_interface').map(t => t.name)
)
const diskFileSystemOptions = computed(() =>
  store.state.typeConfigs.filter(t => t.category === 'disk_file_system').map(t => t.name)
)
const diskMountMethodOptions = computed(() =>
  store.state.typeConfigs.filter(t => t.category === 'disk_mount_method').map(t => t.name)
)

const hardwareTab = ref('cpu')
const searchQuery = ref('')
const statusFilter = ref('all')
const showDialog = ref(false)
const showHardwareEditDialog = ref(false)
const editingHardware = ref({ type: '', data: null })
const hardwareEditForm = ref({})
const addFormRef = ref(null)
const editFormRef = ref(null)

const addButtonLabel = computed(() => {
  const map = { cpu: '添加 CPU', ram: '添加内存', disk: '添加硬盘', pcie: '添加 PCIe' }
  return map[hardwareTab.value] || '添加硬件'
})

const addDialogTitle = computed(() => addButtonLabel.value)

const editDialogTitle = computed(() => {
  const map = { cpu: '编辑 CPU', ram: '编辑 内存', disk: '编辑 硬盘', pcie: '编辑 PCIe 设备' }
  return map[editingHardware.value.type] || '编辑硬件'
})

const getRules = (type) => {
  if (type === 'pcie') {
    return { name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }] }
  }
  return { model: [{ required: true, message: '请输入型号', trigger: 'blur' }] }
}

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

const formatPrice = (val) => {
  if (val === null || val === undefined || val === '') return '-'
  const num = Number(val)
  if (Number.isNaN(num)) return '-'
  return `¥${num.toLocaleString('zh-CN', { maximumFractionDigits: 2 })}`
}

const formatPower = (val) => {
  if (val === null || val === undefined || val === '') return '-'
  const num = Number(val)
  if (Number.isNaN(num)) return '-'
  return `${num} W`
}

const getComputerName = (computerId) => {
  const computer = store.state.computers.find(c => c.id === computerId)
  return computer?.name || '未知'
}

const matchesStatus = (item) => {
  if (statusFilter.value === 'idle') return !item.computerId
  if (statusFilter.value === 'assigned') return !!item.computerId
  return true
}

const matchesQuery = (fields) => {
  const q = searchQuery.value.trim().toLowerCase()
  if (!q) return true
  return fields.some(f => f && String(f).toLowerCase().includes(q))
}

const filteredCpus = computed(() =>
  store.state.allHardware.cpus.filter(c =>
    matchesStatus(c) && matchesQuery([c.model, c.vendor, c.serialNumber, c.remarks, getComputerName(c.computerId)])
  )
)

const filteredRams = computed(() =>
  store.state.allHardware.rams.filter(r =>
    matchesStatus(r) && matchesQuery([r.brand, r.model, r.type, r.vendor, r.serialNumber, r.remarks, getComputerName(r.computerId)])
  )
)

const filteredDisks = computed(() =>
  store.state.allHardware.disks.filter(d =>
    matchesStatus(d) &&
    matchesQuery([d.brand, d.model, d.interface, d.fileSystem, d.mountMethod, d.purpose, d.vendor, d.serialNumber, d.remarks, getComputerName(d.computerId)])
  )
)

const filteredPcieDevices = computed(() =>
  (store.state.allHardware.pcieDevices || []).filter(p =>
    matchesStatus(p) &&
    matchesQuery([p.name, p.deviceType, p.model, p.vendor, p.serialNumber, p.remarks, getComputerName(p.computerId)])
  )
)

const defaultForms = () => ({
  cpu: { model: '', cores: 8, clockSpeed: 3.0, vendor: '', serialNumber: '', price: null, powerWatts: null, warrantyUntil: '', purchaseDate: '', remarks: '' },
  ram: { brand: '', model: '', capacity: 32, type: 'DDR4', vendor: '', serialNumber: '', price: null, powerWatts: null, warrantyUntil: '', purchaseDate: '', remarks: '' },
  disk: { brand: '', model: '', capacity: 500, interface: 'NVMe', fileSystem: '', mountMethod: '', purpose: '', isBootDisk: false, vendor: '', serialNumber: '', price: null, powerWatts: null, warrantyUntil: '', purchaseDate: '', remarks: '' },
  pcie: { name: '', deviceType: 'GPU', model: '', vendor: '', serialNumber: '', price: null, powerWatts: null, warrantyUntil: '', purchaseDate: '', remarks: '' }
})

const hardwareForm = ref(defaultForms())

const openAddDialog = () => {
  const tab = hardwareTab.value
  hardwareForm.value[tab] = defaultForms()[tab]
  showDialog.value = true
  nextTick(() => addFormRef.value?.clearValidate())
}

const saveHardware = async () => {
  if (addFormRef.value) {
    try {
      await addFormRef.value.validate()
    } catch {
      return
    }
  }
  const tab = hardwareTab.value
  try {
    if (tab === 'pcie') {
      await store.savePcieDevice(hardwareForm.value.pcie)
    } else {
      await store.saveHardware(tab, hardwareForm.value[tab])
    }
    showDialog.value = false
    hardwareForm.value[tab] = defaultForms()[tab]
    ElMessage.success('添加成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || e.message || '添加失败')
  }
}

const openHardwareEdit = (type, hardware) => {
  editingHardware.value = { type, data: hardware }
  if (type === 'cpu') {
    hardwareEditForm.value = {
      computerId: hardware.computerId ?? null,
      model: hardware.model,
      cores: hardware.cores,
      clockSpeed: hardware.clockSpeed,
      vendor: hardware.vendor || '',
      serialNumber: hardware.serialNumber || '',
      price: hardware.price ?? null,
      powerWatts: hardware.powerWatts ?? null,
      warrantyUntil: hardware.warrantyUntil || '',
      purchaseDate: hardware.purchaseDate || '',
      remarks: hardware.remarks || ''
    }
  } else if (type === 'ram') {
    hardwareEditForm.value = {
      computerId: hardware.computerId ?? null,
      brand: hardware.brand,
      model: hardware.model,
      capacity: hardware.capacity,
      type: hardware.type,
      vendor: hardware.vendor || '',
      serialNumber: hardware.serialNumber || '',
      price: hardware.price ?? null,
      powerWatts: hardware.powerWatts ?? null,
      warrantyUntil: hardware.warrantyUntil || '',
      purchaseDate: hardware.purchaseDate || '',
      remarks: hardware.remarks || ''
    }
  } else if (type === 'pcie') {
    hardwareEditForm.value = {
      computerId: hardware.computerId ?? null,
      name: hardware.name,
      deviceType: hardware.deviceType || '其他',
      model: hardware.model || '',
      vendor: hardware.vendor || '',
      serialNumber: hardware.serialNumber || '',
      price: hardware.price ?? null,
      powerWatts: hardware.powerWatts ?? null,
      warrantyUntil: hardware.warrantyUntil || '',
      purchaseDate: hardware.purchaseDate || '',
      remarks: hardware.remarks || ''
    }
  } else {
    hardwareEditForm.value = {
      computerId: hardware.computerId ?? null,
      brand: hardware.brand,
      model: hardware.model,
      capacity: hardware.capacity,
      interface: hardware.interface,
      fileSystem: hardware.fileSystem,
      mountMethod: hardware.mountMethod,
      purpose: hardware.purpose,
      isBootDisk: hardware.isBootDisk,
      vendor: hardware.vendor || '',
      serialNumber: hardware.serialNumber || '',
      price: hardware.price ?? null,
      powerWatts: hardware.powerWatts ?? null,
      warrantyUntil: hardware.warrantyUntil || '',
      purchaseDate: hardware.purchaseDate || '',
      remarks: hardware.remarks || ''
    }
  }
  showHardwareEditDialog.value = true
  nextTick(() => editFormRef.value?.clearValidate())
}

const saveHardwareEdit = async () => {
  if (editFormRef.value) {
    try {
      await editFormRef.value.validate()
    } catch {
      return
    }
  }
  const payload = {
    ...hardwareEditForm.value,
    computer_id: hardwareEditForm.value.computerId ?? null
  }
  try {
    if (editingHardware.value.type === 'pcie') {
      await store.updatePcieDevice(editingHardware.value.data.id, payload)
    } else {
      await store.updateHardware(editingHardware.value.type, editingHardware.value.data.id, payload)
    }
    showHardwareEditDialog.value = false
    ElMessage.success('保存成功')
  } catch (e) {
    ElMessage.error(e.response?.data?.error || e.message || '保存失败')
  }
}

const confirmDeleteHardware = (type, item) => {
  const label = type === 'cpu'
    ? (item.model || '该CPU')
    : type === 'pcie'
      ? (item.name || '该PCIe设备')
      : `${item.brand || ''} ${item.model || ''}`.trim() || '该硬件'
  ElMessageBox.confirm(`确定要删除 "${label}" 吗？`, '确认删除', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning'
  }).then(async () => {
    try {
      if (type === 'pcie') {
        await store.deletePcieDevice(item.id)
      } else {
        await store.deleteHardware(type, item.id)
      }
      ElMessage.success('删除成功')
    } catch (e) {
      ElMessage.error(e.response?.data?.error || e.message || '删除失败')
    }
  }).catch(() => {})
}
</script>

<style scoped>
.hardware-pool {
  padding: 0;
}

.view-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 12px;
  margin-bottom: 20px;
}

.toolbar-actions {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}

.hardware-section {
  background: var(--bg-white, #ffffff);
  border: 1px solid var(--border-light, #e4e7ed);
  border-radius: var(--radius-lg, 8px);
  overflow: hidden;
  min-height: 160px;
  box-shadow: 0 2px 12px rgba(0, 0, 0, 0.03);
}

.table-scroll {
  overflow-x: auto;
  width: 100%;
}

.hardware-table {
  width: 100%;
  border-collapse: collapse;
}

.hardware-table th,
.hardware-table td {
  padding: 11px 14px;
  text-align: left;
  border-bottom: 1px solid var(--border-light, #ebeef5);
  font-size: 0.8125rem;
  color: var(--text-primary, #334155);
  white-space: nowrap;
}

.hardware-table th {
  background: var(--bg-gray-50);
  font-weight: 500;
  font-size: 0.75rem;
  color: var(--text-secondary);
  white-space: nowrap;
}

.hardware-table tbody tr:nth-child(even) td {
  background-color: var(--bg-gray-50);
}

.hardware-table tbody tr:hover td {
  background-color: var(--bg-gray-100);
}

.hardware-table tr:last-child td {
  border-bottom: none;
}

.actions-cell {
  display: flex;
  align-items: center;
  gap: 6px;
}

.btn-tooltip-wrap {
  display: inline-flex;
}

.tech-data {
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Consolas, monospace);
  font-weight: 600;
  color: var(--text-primary);
  background: var(--bg-gray-100);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 0.75rem;
}

.mono-text {
  font-family: var(--font-mono, ui-monospace, SFMono-Regular, Consolas, monospace);
  font-size: 0.75rem;
}

:deep(.el-tag) {
  line-height: 1;
  display: inline-flex;
  align-items: center;
}

.hardware-tabs {
  display: inline-flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-left: 16px;
}

.hardware-tabs .el-tag {
  cursor: pointer;
  padding: 6px 12px;
  font-size: 0.8125rem;
  transition: all 0.2s ease;
  border: 1px solid var(--border-color);
  background: var(--bg-gray-50);
  color: var(--text-secondary);
  display: inline-flex;
  align-items: center;
  gap: 4px;
  line-height: 1;
  white-space: nowrap;
}

.hardware-tabs .el-tag.tab-active {
  background: var(--primary-color);
  border-color: var(--primary-color);
  color: #ffffff;
}

.hardware-tabs :deep(.i-icon) {
  display: inline-flex;
  align-items: center;
  vertical-align: middle;
  line-height: 1;
}

.hardware-tabs :deep(.i-icon svg) {
  vertical-align: middle;
}
</style>
