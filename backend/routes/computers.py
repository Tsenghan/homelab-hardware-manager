from flask import Blueprint, request, jsonify
from models import db, Computer, CPU, RAM, Disk, PcieDevice, OsInstance, log_audit, validate_parent_os

computers_bp = Blueprint('computers', __name__)


def _pick(data, *keys, default=None):
    for k in keys:
        if k in data:
            return data[k]
    return default


def _has_any(data, *keys):
    return any(k in data for k in keys)


# ==================== CPU Endpoints ====================
@computers_bp.route('/cpus', methods=['GET'])
def get_all_cpus():
    cpus = CPU.query.all()
    return jsonify([c.to_dict() for c in cpus])


@computers_bp.route('/cpus', methods=['POST'])
def create_cpu_global():
    data = request.get_json() or {}
    cpu = CPU(
        computer_id=_pick(data, 'computer_id', 'computerId'),
        model=data.get('model'),
        cores=data.get('cores'),
        clock_speed=_pick(data, 'clock_speed', 'clockSpeed'),
        serial_number=_pick(data, 'serial_number', 'serialNumber'),
        price=data.get('price'),
        warranty_until=_pick(data, 'warranty_until', 'warrantyUntil'),
        vendor=data.get('vendor'),
        power_watts=_pick(data, 'power_watts', 'powerWatts'),
        purchase_date=_pick(data, 'purchase_date', 'purchaseDate'),
        remarks=data.get('remarks')
    )
    db.session.add(cpu)
    db.session.flush()
    log_audit('cpu', cpu.id, 'create', f'新增CPU: {cpu.model or cpu.id}')
    db.session.commit()
    return jsonify(cpu.to_dict()), 201


@computers_bp.route('/cpus/<int:id>', methods=['PUT'])
def update_cpu(id):
    cpu = CPU.query.get_or_404(id)
    data = request.get_json() or {}
    if _has_any(data, 'computer_id', 'computerId'):
        cpu.computer_id = _pick(data, 'computer_id', 'computerId')
    if 'model' in data:
        cpu.model = data['model']
    if 'cores' in data:
        cpu.cores = data['cores']
    if _has_any(data, 'clock_speed', 'clockSpeed'):
        cpu.clock_speed = _pick(data, 'clock_speed', 'clockSpeed')
    if _has_any(data, 'serial_number', 'serialNumber'):
        cpu.serial_number = _pick(data, 'serial_number', 'serialNumber')
    if 'price' in data:
        cpu.price = data['price']
    if _has_any(data, 'warranty_until', 'warrantyUntil'):
        cpu.warranty_until = _pick(data, 'warranty_until', 'warrantyUntil')
    if 'vendor' in data:
        cpu.vendor = data['vendor']
    if _has_any(data, 'power_watts', 'powerWatts'):
        cpu.power_watts = _pick(data, 'power_watts', 'powerWatts')
    if _has_any(data, 'purchase_date', 'purchaseDate'):
        cpu.purchase_date = _pick(data, 'purchase_date', 'purchaseDate')
    if 'remarks' in data:
        cpu.remarks = data['remarks']
    log_audit('cpu', cpu.id, 'update', f'更新CPU: {cpu.model or cpu.id}')
    db.session.commit()
    return jsonify(cpu.to_dict())


@computers_bp.route('/cpus/<int:id>', methods=['DELETE'])
def delete_cpu(id):
    cpu = CPU.query.get_or_404(id)
    summary = f'删除CPU: {cpu.model or cpu.id}'
    db.session.delete(cpu)
    log_audit('cpu', id, 'delete', summary)
    db.session.commit()
    return '', 204


# ==================== RAM Endpoints ====================
@computers_bp.route('/rams', methods=['GET'])
def get_all_rams():
    rams = RAM.query.all()
    return jsonify([r.to_dict() for r in rams])


@computers_bp.route('/rams', methods=['POST'])
def create_ram_global():
    data = request.get_json() or {}
    ram = RAM(
        computer_id=_pick(data, 'computer_id', 'computerId'),
        brand=data.get('brand'),
        model=data.get('model'),
        capacity_gb=_pick(data, 'capacity_gb', 'capacityGb'),
        ram_type=_pick(data, 'ram_type', 'ramType'),
        slots_occupied=_pick(data, 'slots_occupied', 'slotsOccupied'),
        serial_number=_pick(data, 'serial_number', 'serialNumber'),
        price=data.get('price'),
        warranty_until=_pick(data, 'warranty_until', 'warrantyUntil'),
        vendor=data.get('vendor'),
        power_watts=_pick(data, 'power_watts', 'powerWatts'),
        purchase_date=_pick(data, 'purchase_date', 'purchaseDate'),
        remarks=data.get('remarks')
    )
    db.session.add(ram)
    db.session.flush()
    log_audit('ram', ram.id, 'create', f'新增内存: {ram.brand or ""} {ram.model or ""} {ram.capacity_gb or ""}GB'.strip())
    db.session.commit()
    return jsonify(ram.to_dict()), 201


@computers_bp.route('/rams/<int:id>', methods=['PUT'])
def update_ram(id):
    ram = RAM.query.get_or_404(id)
    data = request.get_json() or {}
    if _has_any(data, 'computer_id', 'computerId'):
        ram.computer_id = _pick(data, 'computer_id', 'computerId')
    if 'brand' in data:
        ram.brand = data['brand']
    if 'model' in data:
        ram.model = data['model']
    if _has_any(data, 'capacity_gb', 'capacityGb'):
        ram.capacity_gb = _pick(data, 'capacity_gb', 'capacityGb')
    if _has_any(data, 'ram_type', 'ramType'):
        ram.ram_type = _pick(data, 'ram_type', 'ramType')
    if _has_any(data, 'slots_occupied', 'slotsOccupied'):
        ram.slots_occupied = _pick(data, 'slots_occupied', 'slotsOccupied')
    if _has_any(data, 'serial_number', 'serialNumber'):
        ram.serial_number = _pick(data, 'serial_number', 'serialNumber')
    if 'price' in data:
        ram.price = data['price']
    if _has_any(data, 'warranty_until', 'warrantyUntil'):
        ram.warranty_until = _pick(data, 'warranty_until', 'warrantyUntil')
    if 'vendor' in data:
        ram.vendor = data['vendor']
    if _has_any(data, 'power_watts', 'powerWatts'):
        ram.power_watts = _pick(data, 'power_watts', 'powerWatts')
    if _has_any(data, 'purchase_date', 'purchaseDate'):
        ram.purchase_date = _pick(data, 'purchase_date', 'purchaseDate')
    if 'remarks' in data:
        ram.remarks = data['remarks']
    log_audit('ram', ram.id, 'update', f'更新内存: {ram.brand or ""} {ram.model or ram.id}'.strip())
    db.session.commit()
    return jsonify(ram.to_dict())


@computers_bp.route('/rams/<int:id>', methods=['DELETE'])
def delete_ram(id):
    ram = RAM.query.get_or_404(id)
    summary = f'删除内存: {ram.brand or ""} {ram.model or ram.id}'.strip()
    db.session.delete(ram)
    log_audit('ram', id, 'delete', summary)
    db.session.commit()
    return '', 204


# ==================== Disk Endpoints ====================
@computers_bp.route('/disks', methods=['GET'])
def get_all_disks():
    disks = Disk.query.all()
    return jsonify([d.to_dict() for d in disks])


@computers_bp.route('/disks', methods=['POST'])
def create_disk_global():
    data = request.get_json() or {}
    disk = Disk(
        computer_id=_pick(data, 'computer_id', 'computerId'),
        brand=data.get('brand'),
        model=data.get('model'),
        capacity_gb=_pick(data, 'capacity_gb', 'capacityGb'),
        interface=data.get('interface'),
        file_system=_pick(data, 'file_system', 'fileSystem'),
        mount_method=_pick(data, 'mount_method', 'mountMethod'),
        purpose=data.get('purpose'),
        slot_info=_pick(data, 'slot_info', 'slotInfo'),
        is_boot_disk=bool(_pick(data, 'is_boot_disk', 'isBootDisk', default=False)),
        serial_number=_pick(data, 'serial_number', 'serialNumber'),
        price=data.get('price'),
        warranty_until=_pick(data, 'warranty_until', 'warrantyUntil'),
        vendor=data.get('vendor'),
        power_watts=_pick(data, 'power_watts', 'powerWatts'),
        purchase_date=_pick(data, 'purchase_date', 'purchaseDate'),
        remarks=data.get('remarks')
    )
    db.session.add(disk)
    db.session.flush()
    log_audit('disk', disk.id, 'create', f'新增硬盘: {disk.brand or ""} {disk.model or disk.id}'.strip())
    db.session.commit()
    return jsonify(disk.to_dict()), 201


@computers_bp.route('/disks/<int:id>', methods=['PUT'])
def update_disk(id):
    disk = Disk.query.get_or_404(id)
    data = request.get_json() or {}
    if _has_any(data, 'computer_id', 'computerId'):
        disk.computer_id = _pick(data, 'computer_id', 'computerId')
    if 'brand' in data:
        disk.brand = data['brand']
    if 'model' in data:
        disk.model = data['model']
    if _has_any(data, 'capacity_gb', 'capacityGb'):
        disk.capacity_gb = _pick(data, 'capacity_gb', 'capacityGb')
    if 'interface' in data:
        disk.interface = data['interface']
    if _has_any(data, 'file_system', 'fileSystem'):
        disk.file_system = _pick(data, 'file_system', 'fileSystem')
    if _has_any(data, 'mount_method', 'mountMethod'):
        disk.mount_method = _pick(data, 'mount_method', 'mountMethod')
    if 'purpose' in data:
        disk.purpose = data['purpose']
    if _has_any(data, 'slot_info', 'slotInfo'):
        disk.slot_info = _pick(data, 'slot_info', 'slotInfo')
    if _has_any(data, 'is_boot_disk', 'isBootDisk'):
        disk.is_boot_disk = bool(_pick(data, 'is_boot_disk', 'isBootDisk'))
    if _has_any(data, 'serial_number', 'serialNumber'):
        disk.serial_number = _pick(data, 'serial_number', 'serialNumber')
    if 'price' in data:
        disk.price = data['price']
    if _has_any(data, 'warranty_until', 'warrantyUntil'):
        disk.warranty_until = _pick(data, 'warranty_until', 'warrantyUntil')
    if 'vendor' in data:
        disk.vendor = data['vendor']
    if _has_any(data, 'power_watts', 'powerWatts'):
        disk.power_watts = _pick(data, 'power_watts', 'powerWatts')
    if _has_any(data, 'purchase_date', 'purchaseDate'):
        disk.purchase_date = _pick(data, 'purchase_date', 'purchaseDate')
    if 'remarks' in data:
        disk.remarks = data['remarks']
    log_audit('disk', disk.id, 'update', f'更新硬盘: {disk.brand or ""} {disk.model or disk.id}'.strip())
    db.session.commit()
    return jsonify(disk.to_dict())


@computers_bp.route('/disks/<int:id>', methods=['DELETE'])
def delete_disk(id):
    disk = Disk.query.get_or_404(id)
    summary = f'删除硬盘: {disk.brand or ""} {disk.model or disk.id}'.strip()
    db.session.delete(disk)
    log_audit('disk', id, 'delete', summary)
    db.session.commit()
    return '', 204


# ==================== PCIe Device Endpoints ====================
@computers_bp.route('/pcie-devices', methods=['GET'])
def get_all_pcie_devices():
    devices = PcieDevice.query.all()
    return jsonify([d.to_dict() for d in devices])


@computers_bp.route('/pcie-devices', methods=['POST'])
def create_pcie_device():
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON payload'}), 400
    name = (data.get('name') or '').strip() if isinstance(data.get('name'), str) else ''
    if not name:
        return jsonify({'error': 'name is required'}), 400
    device = PcieDevice(
        computer_id=_pick(data, 'computer_id', 'computerId'),
        name=name,
        device_type=_pick(data, 'device_type', 'deviceType'),
        model=data.get('model'),
        serial_number=_pick(data, 'serial_number', 'serialNumber'),
        price=data.get('price'),
        warranty_until=_pick(data, 'warranty_until', 'warrantyUntil'),
        vendor=data.get('vendor'),
        power_watts=_pick(data, 'power_watts', 'powerWatts'),
        purchase_date=_pick(data, 'purchase_date', 'purchaseDate'),
        remarks=data.get('remarks')
    )
    db.session.add(device)
    db.session.flush()
    log_audit('pcie_device', device.id, 'create', f'新增PCIe设备: {device.name}')
    db.session.commit()
    return jsonify(device.to_dict()), 201


@computers_bp.route('/pcie-devices/<int:id>', methods=['PUT'])
def update_pcie_device(id):
    device = PcieDevice.query.get_or_404(id)
    data = request.get_json() or {}
    if _has_any(data, 'computer_id', 'computerId'):
        device.computer_id = _pick(data, 'computer_id', 'computerId')
    if 'name' in data and data['name'] is not None:
        device.name = str(data['name']).strip() or device.name
    if _has_any(data, 'device_type', 'deviceType'):
        device.device_type = _pick(data, 'device_type', 'deviceType')
    if 'model' in data:
        device.model = data['model']
    if _has_any(data, 'serial_number', 'serialNumber'):
        device.serial_number = _pick(data, 'serial_number', 'serialNumber')
    if 'price' in data:
        device.price = data['price']
    if _has_any(data, 'warranty_until', 'warrantyUntil'):
        device.warranty_until = _pick(data, 'warranty_until', 'warrantyUntil')
    if 'vendor' in data:
        device.vendor = data['vendor']
    if _has_any(data, 'power_watts', 'powerWatts'):
        device.power_watts = _pick(data, 'power_watts', 'powerWatts')
    if _has_any(data, 'purchase_date', 'purchaseDate'):
        device.purchase_date = _pick(data, 'purchase_date', 'purchaseDate')
    if 'remarks' in data:
        device.remarks = data['remarks']
    log_audit('pcie_device', device.id, 'update', f'更新PCIe设备: {device.name}')
    db.session.commit()
    return jsonify(device.to_dict())


@computers_bp.route('/pcie-devices/<int:id>', methods=['DELETE'])
def delete_pcie_device(id):
    device = PcieDevice.query.get_or_404(id)
    summary = f'删除PCIe设备: {device.name}'
    db.session.delete(device)
    log_audit('pcie_device', id, 'delete', summary)
    db.session.commit()
    return '', 204


# ==================== Computer Endpoints ====================
@computers_bp.route('/computers', methods=['GET'])
def get_computers():
    computers = Computer.query.all()
    return jsonify([c.to_dict(include_details=True) for c in computers])


@computers_bp.route('/computers/<int:id>', methods=['GET'])
def get_computer(id):
    computer = Computer.query.get_or_404(id)
    return jsonify(computer.to_dict(include_details=True))


@computers_bp.route('/computers', methods=['POST'])
def create_computer():
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON payload'}), 400
    name = (data.get('name') or '').strip() if isinstance(data.get('name'), str) else ''
    if not name:
        return jsonify({'error': 'name is required'}), 400
    computer = Computer(
        name=name,
        ip=data.get('ip'),
        location=data.get('location'),
        remarks=data.get('remarks'),
        status=data.get('status', 'online'),
        ipmi_url=_pick(data, 'ipmi_url', 'ipmiUrl'),
        power_watts=_pick(data, 'power_watts', 'powerWatts')
    )
    db.session.add(computer)
    db.session.flush()
    log_audit('computer', computer.id, 'create', f'新增主机: {computer.name}')
    db.session.commit()
    return jsonify(computer.to_dict()), 201


@computers_bp.route('/computers/<int:id>', methods=['PUT'])
def update_computer(id):
    computer = Computer.query.get_or_404(id)
    data = request.get_json() or {}
    if 'name' in data:
        computer.name = data['name']
    if 'ip' in data:
        computer.ip = data['ip']
    if 'location' in data:
        computer.location = data['location']
    if 'remarks' in data:
        computer.remarks = data['remarks']
    if 'status' in data:
        computer.status = data['status']
    if _has_any(data, 'ipmi_url', 'ipmiUrl'):
        computer.ipmi_url = _pick(data, 'ipmi_url', 'ipmiUrl')
    if _has_any(data, 'power_watts', 'powerWatts'):
        computer.power_watts = _pick(data, 'power_watts', 'powerWatts')
    log_audit('computer', computer.id, 'update', f'更新主机: {computer.name}')
    db.session.commit()
    return jsonify(computer.to_dict())


@computers_bp.route('/computers/<int:id>', methods=['DELETE'])
def delete_computer(id):
    computer = Computer.query.get_or_404(id)
    summary = f'删除主机: {computer.name}'
    # 硬件的 computer_id 置空，还原为闲置状态（不再级联删除）
    for cpu in computer.cpus:
        cpu.computer_id = None
    for ram in computer.rams:
        ram.computer_id = None
    for disk in computer.disks:
        disk.computer_id = None
    for pcie in computer.pcie_devices:
        pcie.computer_id = None
    # Clear any external parent_os_id references pointing to OS instances on this host
    os_ids = [o.id for o in computer.os_instances]
    if os_ids:
        OsInstance.query.filter(OsInstance.parent_os_id.in_(os_ids)).update(
            {'parent_os_id': None}, synchronize_session=False
        )
    # OS 实例及其 services 会被 cascade='all, delete-orphan' 自动删除
    db.session.delete(computer)
    log_audit('computer', id, 'delete', summary)
    db.session.commit()
    return '', 204


@computers_bp.route('/computers/<int:computer_id>/cpus', methods=['GET'])
def get_cpus(computer_id):
    Computer.query.get_or_404(computer_id)
    cpus = CPU.query.filter_by(computer_id=computer_id).all()
    return jsonify([c.to_dict() for c in cpus])


@computers_bp.route('/computers/<int:computer_id>/cpus', methods=['POST'])
def create_cpu(computer_id):
    Computer.query.get_or_404(computer_id)
    data = request.get_json() or {}
    cpu = CPU(
        computer_id=computer_id,
        model=data.get('model'),
        cores=data.get('cores'),
        clock_speed=_pick(data, 'clock_speed', 'clockSpeed'),
        serial_number=_pick(data, 'serial_number', 'serialNumber'),
        price=data.get('price'),
        warranty_until=_pick(data, 'warranty_until', 'warrantyUntil'),
        vendor=data.get('vendor'),
        power_watts=_pick(data, 'power_watts', 'powerWatts'),
        purchase_date=_pick(data, 'purchase_date', 'purchaseDate'),
        remarks=data.get('remarks')
    )
    db.session.add(cpu)
    db.session.flush()
    log_audit('cpu', cpu.id, 'create', f'新增CPU: {cpu.model or cpu.id}')
    db.session.commit()
    return jsonify(cpu.to_dict()), 201


@computers_bp.route('/computers/<int:computer_id>/rams', methods=['GET'])
def get_rams(computer_id):
    Computer.query.get_or_404(computer_id)
    rams = RAM.query.filter_by(computer_id=computer_id).all()
    return jsonify([r.to_dict() for r in rams])


@computers_bp.route('/computers/<int:computer_id>/rams', methods=['POST'])
def create_ram(computer_id):
    Computer.query.get_or_404(computer_id)
    data = request.get_json() or {}
    ram = RAM(
        computer_id=computer_id,
        brand=data.get('brand'),
        model=data.get('model'),
        capacity_gb=_pick(data, 'capacity_gb', 'capacityGb'),
        ram_type=_pick(data, 'ram_type', 'ramType'),
        slots_occupied=_pick(data, 'slots_occupied', 'slotsOccupied'),
        serial_number=_pick(data, 'serial_number', 'serialNumber'),
        price=data.get('price'),
        warranty_until=_pick(data, 'warranty_until', 'warrantyUntil'),
        vendor=data.get('vendor'),
        power_watts=_pick(data, 'power_watts', 'powerWatts'),
        purchase_date=_pick(data, 'purchase_date', 'purchaseDate'),
        remarks=data.get('remarks')
    )
    db.session.add(ram)
    db.session.flush()
    log_audit('ram', ram.id, 'create', f'新增内存: {ram.brand or ""} {ram.model or ram.id}'.strip())
    db.session.commit()
    return jsonify(ram.to_dict()), 201


@computers_bp.route('/computers/<int:computer_id>/disks', methods=['GET'])
def get_disks(computer_id):
    Computer.query.get_or_404(computer_id)
    disks = Disk.query.filter_by(computer_id=computer_id).all()
    return jsonify([d.to_dict() for d in disks])


@computers_bp.route('/computers/<int:computer_id>/disks', methods=['POST'])
def create_disk(computer_id):
    Computer.query.get_or_404(computer_id)
    data = request.get_json() or {}
    disk = Disk(
        computer_id=computer_id,
        brand=data.get('brand'),
        model=data.get('model'),
        capacity_gb=_pick(data, 'capacity_gb', 'capacityGb'),
        interface=data.get('interface'),
        file_system=_pick(data, 'file_system', 'fileSystem'),
        mount_method=_pick(data, 'mount_method', 'mountMethod'),
        purpose=data.get('purpose'),
        slot_info=_pick(data, 'slot_info', 'slotInfo'),
        is_boot_disk=bool(_pick(data, 'is_boot_disk', 'isBootDisk', default=False)),
        serial_number=_pick(data, 'serial_number', 'serialNumber'),
        price=data.get('price'),
        warranty_until=_pick(data, 'warranty_until', 'warrantyUntil'),
        vendor=data.get('vendor'),
        power_watts=_pick(data, 'power_watts', 'powerWatts'),
        purchase_date=_pick(data, 'purchase_date', 'purchaseDate'),
        remarks=data.get('remarks')
    )
    db.session.add(disk)
    db.session.flush()
    log_audit('disk', disk.id, 'create', f'新增硬盘: {disk.brand or ""} {disk.model or disk.id}'.strip())
    db.session.commit()
    return jsonify(disk.to_dict()), 201


@computers_bp.route('/computers/<int:computer_id>/os-instances', methods=['GET'])
def get_os_instances(computer_id):
    Computer.query.get_or_404(computer_id)
    instances = OsInstance.query.filter_by(computer_id=computer_id).all()
    return jsonify([i.to_dict(include_details=True) for i in instances])


@computers_bp.route('/computers/<int:computer_id>/os-instances', methods=['POST'])
def create_os_instance(computer_id):
    Computer.query.get_or_404(computer_id)
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON payload'}), 400
    name = (data.get('name') or '').strip() if isinstance(data.get('name'), str) else ''
    if not name:
        return jsonify({'error': 'name is required'}), 400
    parent_os_id = _pick(data, 'parent_os_id', 'parentOsId')
    err = validate_parent_os(parent_os_id, computer_id)
    if err:
        return jsonify({'error': err}), 400
    instance = OsInstance(
        computer_id=computer_id,
        parent_os_id=parent_os_id,
        name=name,
        os_type=_pick(data, 'os_type', 'osType'),
        ip_address=_pick(data, 'ip_address', 'ipAddress'),
        mac_address=_pick(data, 'mac_address', 'macAddress'),
        port=data.get('port'),
        pcie_passthrough=_pick(data, 'pcie_passthrough', 'pciePassthrough'),
        notes=data.get('notes')
    )
    db.session.add(instance)
    db.session.flush()
    log_audit('os_instance', instance.id, 'create', f'新增系统实例: {instance.name}')
    db.session.commit()
    return jsonify(instance.to_dict()), 201


@computers_bp.route('/os-instances/<int:id>', methods=['DELETE'])
def delete_os_instance(id):
    instance = OsInstance.query.get_or_404(id)
    summary = f'删除系统实例: {instance.name}'
    OsInstance.query.filter_by(parent_os_id=id).update({'parent_os_id': None})
    db.session.delete(instance)
    log_audit('os_instance', id, 'delete', summary)
    db.session.commit()
    return '', 204
