import csv
import io
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, Response, current_app
from models import (
    db, Computer, CPU, RAM, Disk, PcieDevice,
    OsInstance, Service, IpGroup, TypeConfig, AuditLog, AppMeta, log_audit,
)

search_bp = Blueprint('search', __name__)


@search_bp.route('/search', methods=['GET'])
def search():
    query = request.args.get('q', '').strip()
    if not query:
        return jsonify([])

    results = []

    computers = Computer.query.filter(
        Computer.name.ilike(f'%{query}%') |
        Computer.ip.ilike(f'%{query}%') |
        Computer.ipmi_url.ilike(f'%{query}%') |
        Computer.location.ilike(f'%{query}%') |
        Computer.remarks.ilike(f'%{query}%')
    ).all()
    for c in computers:
        results.append({
            'type': 'computer',
            'id': c.id,
            'name': c.name,
            'ip': c.ip,
            'location': c.location
        })

    pcie_devices = PcieDevice.query.filter(
        PcieDevice.name.ilike(f'%{query}%') |
        PcieDevice.model.ilike(f'%{query}%') |
        PcieDevice.serial_number.ilike(f'%{query}%')
    ).all()
    for p in pcie_devices:
        results.append({
            'type': 'pcie_device',
            'id': p.id,
            'name': p.name,
            'device_type': p.device_type,
            'model': p.model,
            'computer_id': p.computer_id,
            'computer_name': p.computer.name if p.computer else None
        })

    os_instances = OsInstance.query.filter(
        OsInstance.name.ilike(f'%{query}%') |
        OsInstance.ip_address.ilike(f'%{query}%') |
        OsInstance.notes.ilike(f'%{query}%')
    ).all()
    for os_obj in os_instances:
        results.append({
            'type': 'os_instance',
            'id': os_obj.id,
            'name': os_obj.name,
            'os_type': os_obj.os_type,
            'ip_address': os_obj.ip_address,
            'computer_id': os_obj.computer_id,
            'computer_name': os_obj.computer.name if os_obj.computer else None
        })

    services = Service.query.filter(
        Service.name.ilike(f'%{query}%') |
        Service.description.ilike(f'%{query}%')
    ).all()
    for s in services:
        results.append({
            'type': 'service',
            'id': s.id,
            'name': s.name,
            'protocol': s.protocol,
            'ip_address': s.ip_address,
            'port': s.port,
            'os_instance_id': s.os_instance_id,
            'os_instance_name': s.os_instance.name if s.os_instance else None
        })

    return jsonify(results)


@search_bp.route('/audit-logs', methods=['GET'])
def get_audit_logs():
    raw_limit = request.args.get('limit', 100)
    try:
        limit = int(raw_limit)
    except (TypeError, ValueError):
        limit = 100
    limit = max(1, min(500, limit))
    logs = AuditLog.query.order_by(AuditLog.created_at.desc(), AuditLog.id.desc()).limit(limit).all()
    return jsonify([l.to_dict() for l in logs])


@search_bp.route('/export', methods=['GET'])
def export_data():
    data = {
        'version': current_app.config.get('APP_VERSION', '1.0.2'),
        'exportDate': datetime.now(timezone.utc).isoformat().replace('+00:00', 'Z'),
        'typeConfigs': [t.to_dict() for t in TypeConfig.query.all()],
        'ipGroups': [g.to_dict() for g in IpGroup.query.all()],
        'computers': [c.to_dict(include_details=True) for c in Computer.query.all()],
        'hardware': {
            'cpus': [cpu.to_dict() for cpu in CPU.query.all()],
            'rams': [ram.to_dict() for ram in RAM.query.all()],
            'disks': [disk.to_dict() for disk in Disk.query.all()],
            'pcieDevices': [p.to_dict() for p in PcieDevice.query.all()],
        },
        'pcieDevices': [p.to_dict() for p in PcieDevice.query.all()],
        'osInstances': [o.to_dict(include_details=False) for o in OsInstance.query.all()],
        'services': [s.to_dict() for s in Service.query.all()],
    }

    response = jsonify(data)
    response.headers['Content-Disposition'] = 'attachment; filename=hardware_data.json'
    return response


def _md_cell(val):
    if val is None:
        return ''
    return str(val).replace('|', '\\|').replace('\r\n', ' ').replace('\n', ' ').replace('\r', ' ')


def _csv_safe(val):
    if val is None:
        return ''
    s = str(val)
    if s and s[0] in ('=', '+', '-', '@'):
        return "'" + s
    return s


@search_bp.route('/export/markdown', methods=['GET'])
def export_markdown():
    now_str = datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')
    computers = Computer.query.all()
    cpus = CPU.query.all()
    rams = RAM.query.all()
    disks = Disk.query.all()
    pcies = PcieDevice.query.all()
    os_instances = OsInstance.query.all()
    services = Service.query.all()
    ip_groups = IpGroup.query.all()

    total_cores = sum((c.cores or 0) for c in cpus)
    total_ram = sum((r.capacity_gb or 0) for r in rams)
    total_disk = sum((d.capacity_gb or 0) for d in disks)

    lines = [
        '# Homelab 资产清单',
        '',
        f'导出时间：{now_str}',
        '',
        '## 概览',
        '',
        f'- 物理主机：{len(computers)}',
        f'- 系统实例：{len(os_instances)}',
        f'- 服务数：{len(services)}',
        f'- CPU 总核心：{total_cores}',
        f'- 总内存：{total_ram} GB',
        f'- 总存储：{total_disk} GB',
        f'- PCIe 设备：{len(pcies)}',
        '',
        '## 物理主机',
        '',
        '| 名称 | IP | 位置 | 状态 | 功耗(W) | 内存(GB) | 磁盘(GB) | IPMI |',
        '| --- | --- | --- | --- | --- | --- | --- | --- |',
    ]
    for c in computers:
        ram_gb = sum((r.capacity_gb or 0) for r in c.rams)
        disk_gb = sum((d.capacity_gb or 0) for d in c.disks)
        lines.append(
            f'| {_md_cell(c.name)} | {_md_cell(c.ip)} | {_md_cell(c.location)} | {_md_cell(c.status)} | '
            f'{_md_cell(c.power_watts)} | {ram_gb} | {disk_gb} | {_md_cell(c.ipmi_url)} |'
        )

    lines += [
        '',
        '## 系统实例',
        '',
        '| 名称 | 类型 | 所属主机 | IP | 端口 | PCIe直通 |',
        '| --- | --- | --- | --- | --- | --- |',
    ]
    for o in os_instances:
        lines.append(
            f'| {_md_cell(o.name)} | {_md_cell(o.os_type)} | {_md_cell(o.computer.name if o.computer else "")} | '
            f'{_md_cell(o.ip_address)} | {_md_cell(o.port)} | {_md_cell(o.pcie_passthrough)} |'
        )

    lines += [
        '',
        '## 服务列表',
        '',
        '| 名称 | 类型 | 协议 | IP | 端口 | 所属系统 | 说明 |',
        '| --- | --- | --- | --- | --- | --- | --- |',
    ]
    for s in services:
        lines.append(
            f'| {_md_cell(s.name)} | {_md_cell(s.type)} | {_md_cell(s.protocol)} | {_md_cell(s.ip_address)} | '
            f'{_md_cell(s.port)} | {_md_cell(s.os_instance.name if s.os_instance else "")} | '
            f'{_md_cell(s.description)} |'
        )

    if pcies:
        lines += [
            '',
            '## PCIe 设备',
            '',
            '| 名称 | 类型 | 型号 | 所属主机 | 厂商 | 序列号 | 功耗(W) | 价格 |',
            '| --- | --- | --- | --- | --- | --- | --- | --- |',
        ]
        for p in pcies:
            host_name = p.computer.name if p.computer else '闲置'
            lines.append(
                f'| {_md_cell(p.name)} | {_md_cell(p.device_type)} | {_md_cell(p.model)} | {_md_cell(host_name)} | '
                f'{_md_cell(p.vendor)} | {_md_cell(p.serial_number)} | {_md_cell(p.power_watts)} | '
                f'{_md_cell(p.price)} |'
            )

    if ip_groups:
        lines += [
            '',
            '## IP 分组',
            '',
            '| 名称 | 子网 | 起始IP | 结束IP | VLAN | 网关 | DNS |',
            '| --- | --- | --- | --- | --- | --- | --- |',
        ]
        for g in ip_groups:
            lines.append(
                f'| {_md_cell(g.name)} | {_md_cell(g.subnet)} | {_md_cell(g.start_ip)} | {_md_cell(g.end_ip)} | '
                f'{_md_cell(g.vlan_id)} | {_md_cell(g.gateway)} | {_md_cell(g.dns)} |'
            )

    content = '\n'.join(lines) + '\n'
    return Response(
        content,
        mimetype='text/markdown; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=homelab_inventory.md'},
    )


@search_bp.route('/export/csv', methods=['GET'])
def export_csv():
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([
        'category', 'id', 'name', 'host', 'type', 'model',
        'ip', 'port', 'capacity_gb', 'vendor', 'serial_number',
        'price', 'warranty_until', 'power_watts', 'remarks',
    ])

    def _write_row(row):
        writer.writerow([_csv_safe(v) for v in row])

    for c in Computer.query.all():
        _write_row([
            'computer', c.id, c.name, c.name, c.status, c.location,
            c.ip, '', '', '', '', '', '', c.power_watts, c.remarks,
        ])
    for cpu in CPU.query.all():
        _write_row([
            'cpu', cpu.id, cpu.model, cpu.computer.name if cpu.computer else '',
            f'{cpu.cores or ""}C', cpu.model, '', '', '', cpu.vendor,
            cpu.serial_number, cpu.price, cpu.warranty_until, cpu.power_watts, cpu.remarks,
        ])
    for ram in RAM.query.all():
        _write_row([
            'ram', ram.id, f'{ram.brand or ""} {ram.model or ""}'.strip(),
            ram.computer.name if ram.computer else '', ram.ram_type, ram.model,
            '', '', ram.capacity_gb, ram.vendor, ram.serial_number,
            ram.price, ram.warranty_until, ram.power_watts, ram.remarks,
        ])
    for disk in Disk.query.all():
        _write_row([
            'disk', disk.id, f'{disk.brand or ""} {disk.model or ""}'.strip(),
            disk.computer.name if disk.computer else '', disk.interface, disk.model,
            '', '', disk.capacity_gb, disk.vendor, disk.serial_number,
            disk.price, disk.warranty_until, disk.power_watts, disk.remarks,
        ])
    for p in PcieDevice.query.all():
        _write_row([
            'pcie_device', p.id, p.name, p.computer.name if p.computer else '',
            p.device_type, p.model, '', '', '', p.vendor, p.serial_number,
            p.price, p.warranty_until, p.power_watts, p.remarks,
        ])
    for o in OsInstance.query.all():
        _write_row([
            'os_instance', o.id, o.name, o.computer.name if o.computer else '',
            o.os_type, '', o.ip_address, o.port, '', '', '', '', '', '', o.notes,
        ])
    for s in Service.query.all():
        _write_row([
            'service', s.id, s.name, s.os_instance.name if s.os_instance else '',
            s.type, s.protocol, s.ip_address, s.port, '', '', '', '', '', '', s.description,
        ])

    csv_text = '\ufeff' + buf.getvalue()
    return Response(
        csv_text,
        mimetype='text/csv; charset=utf-8',
        headers={'Content-Disposition': 'attachment; filename=homelab_inventory.csv'},
    )


def _get_field(obj, *keys, default=None):
    for k in keys:
        if k in obj:
            return obj[k]
    return default


def _parse_import_payload(data):
    """Validate and normalize flat (new/frontend) or nested (old backend) import JSON."""
    if not isinstance(data, dict):
        raise ValueError('Import payload must be a JSON object')

    has_flat_sections = any(k in data for k in ('typeConfigs', 'ipGroups', 'hardware', 'pcieDevices', 'osInstances', 'services'))

    type_configs = data.get('typeConfigs', [])
    ip_groups = data.get('ipGroups', [])
    computers = data.get('computers', [])

    if not isinstance(type_configs, list):
        raise ValueError('typeConfigs must be a list')
    if not isinstance(ip_groups, list):
        raise ValueError('ipGroups must be a list')
    if not isinstance(computers, list):
        raise ValueError('computers must be a list')

    cpus = []
    rams = []
    disks = []
    pcie_devices = []
    os_instances = []
    services = []

    if has_flat_sections:
        hw = data.get('hardware') or {}
        if not isinstance(hw, dict):
            raise ValueError('hardware must be an object')
        cpus = hw.get('cpus', [])
        rams = hw.get('rams', [])
        disks = hw.get('disks', [])
        if 'pcieDevices' in data:
            if not isinstance(data['pcieDevices'], list):
                raise ValueError('pcieDevices must be a list')
            pcie_devices = data['pcieDevices']
        else:
            pcie_devices = hw.get('pcieDevices', hw.get('pcie_devices', []))
        os_instances = data.get('osInstances', [])
        services = data.get('services', [])

        if not all(isinstance(x, list) for x in (cpus, rams, disks, pcie_devices, os_instances, services)):
            raise ValueError('hardware.cpus/rams/disks/pcieDevices, osInstances, and services must be lists')
    else:
        # Legacy nested backend format
        for c_data in computers:
            if not isinstance(c_data, dict):
                raise ValueError('Each computer entry must be an object')
            old_cid = c_data.get('id')
            for cpu_data in c_data.get('cpus', []):
                item = dict(cpu_data)
                if item.get('computer_id') is None and item.get('computerId') is None:
                    item['computer_id'] = old_cid
                cpus.append(item)
            for ram_data in c_data.get('rams', []):
                item = dict(ram_data)
                if item.get('computer_id') is None and item.get('computerId') is None:
                    item['computer_id'] = old_cid
                rams.append(item)
            for disk_data in c_data.get('disks', []):
                item = dict(disk_data)
                if item.get('computer_id') is None and item.get('computerId') is None:
                    item['computer_id'] = old_cid
                disks.append(item)
            for p_data in c_data.get('pcie_devices', []):
                item = dict(p_data)
                if item.get('computer_id') is None and item.get('computerId') is None:
                    item['computer_id'] = old_cid
                pcie_devices.append(item)
            for os_data in c_data.get('os_instances', []):
                item = dict(os_data)
                if item.get('computer_id') is None and item.get('computerId') is None:
                    item['computer_id'] = old_cid
                os_instances.append(item)
                old_os_id = os_data.get('id')
                for svc_data in os_data.get('services', []):
                    svc_item = dict(svc_data)
                    if svc_item.get('os_instance_id') is None and svc_item.get('osInstanceId') is None:
                        svc_item['os_instance_id'] = old_os_id
                    services.append(svc_item)

    for c in computers:
        if not isinstance(c, dict) or not c.get('name'):
            raise ValueError('Each computer must be an object with a name')
    for p in pcie_devices:
        if not isinstance(p, dict) or not p.get('name'):
            raise ValueError('Each pcieDevice must be an object with a name')
    for o in os_instances:
        if not isinstance(o, dict) or not o.get('name'):
            raise ValueError('Each osInstance must be an object with a name')
    for s in services:
        if not isinstance(s, dict) or not s.get('name'):
            raise ValueError('Each service must be an object with a name')

    return type_configs, ip_groups, computers, cpus, rams, disks, pcie_devices, os_instances, services


@search_bp.route('/import', methods=['POST'])
def import_data():
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({'error': 'Invalid JSON payload'}), 400

    mode = (request.args.get('mode') or (data.get('mode') if isinstance(data, dict) else None) or 'replace').lower()
    if mode not in ('replace', 'merge'):
        return jsonify({'error': "Invalid mode: must be 'replace' or 'merge'"}), 400

    try:
        (
            type_configs, ip_groups, computers, cpus, rams,
            disks, pcie_devices, os_instances, services,
        ) = _parse_import_payload(data)
    except ValueError as e:
        return jsonify({'error': str(e)}), 400

    computer_map = {}
    os_map = {}
    pending_parent_links = []
    counts = {
        'typeConfigs': 0,
        'ipGroups': 0,
        'computers': 0,
        'cpus': 0,
        'rams': 0,
        'disks': 0,
        'pcieDevices': 0,
        'osInstances': 0,
        'services': 0,
    }

    try:
        if mode == 'replace':
            # Delete in dependency order inside the SAME transaction (no intermediate commit)
            Service.query.delete(synchronize_session=False)
            OsInstance.query.update({'parent_os_id': None}, synchronize_session=False)
            OsInstance.query.delete(synchronize_session=False)
            CPU.query.delete(synchronize_session=False)
            RAM.query.delete(synchronize_session=False)
            Disk.query.delete(synchronize_session=False)
            PcieDevice.query.delete(synchronize_session=False)
            Computer.query.delete(synchronize_session=False)
            IpGroup.query.delete(synchronize_session=False)
            TypeConfig.query.delete(synchronize_session=False)
            db.session.flush()

        # 1. TypeConfigs
        for tc in type_configs:
            if not isinstance(tc, dict):
                continue
            category = tc.get('category')
            name = tc.get('name')
            if not category or not name:
                continue
            if mode == 'merge':
                existing = TypeConfig.query.filter_by(category=category, name=name).first()
                if existing:
                    continue
            db.session.add(TypeConfig(
                category=category,
                name=name,
                color=tc.get('color') or '#409EFF',
            ))
            counts['typeConfigs'] += 1

        # 2. IpGroups
        for g in ip_groups:
            if not isinstance(g, dict):
                continue
            name = g.get('name')
            if not name:
                continue
            subnet = g.get('subnet')
            start_ip = _get_field(g, 'startIp', 'start_ip')
            end_ip = _get_field(g, 'endIp', 'end_ip')
            if mode == 'merge':
                existing = IpGroup.query.filter_by(name=name, start_ip=start_ip, end_ip=end_ip).first()
                if existing:
                    continue
            db.session.add(IpGroup(
                name=name,
                subnet=subnet,
                start_ip=start_ip,
                end_ip=end_ip,
                vlan_id=_get_field(g, 'vlanId', 'vlan_id'),
                gateway=g.get('gateway'),
                dns=g.get('dns'),
            ))
            counts['ipGroups'] += 1

        # 3. Computers
        for c_data in computers:
            c = Computer(
                name=c_data['name'],
                ip=c_data.get('ip'),
                location=c_data.get('location'),
                remarks=c_data.get('remarks'),
                status=c_data.get('status') or 'online',
                ipmi_url=_get_field(c_data, 'ipmi_url', 'ipmiUrl'),
                power_watts=_get_field(c_data, 'power_watts', 'powerWatts'),
            )
            db.session.add(c)
            db.session.flush()
            old_id = c_data.get('id')
            if old_id is not None:
                computer_map[old_id] = c.id
            counts['computers'] += 1

        # 4. Hardware (CPUs, RAMs, Disks, PCIe Devices)
        for cpu_data in cpus:
            old_cid = _get_field(cpu_data, 'computer_id', 'computerId')
            new_cid = computer_map.get(old_cid) if old_cid is not None else None
            db.session.add(CPU(
                computer_id=new_cid,
                model=cpu_data.get('model'),
                cores=cpu_data.get('cores'),
                clock_speed=_get_field(cpu_data, 'clock_speed', 'clockSpeed'),
                serial_number=_get_field(cpu_data, 'serial_number', 'serialNumber'),
                price=cpu_data.get('price'),
                warranty_until=_get_field(cpu_data, 'warranty_until', 'warrantyUntil'),
                vendor=cpu_data.get('vendor'),
                power_watts=_get_field(cpu_data, 'power_watts', 'powerWatts'),
                purchase_date=_get_field(cpu_data, 'purchase_date', 'purchaseDate'),
                remarks=cpu_data.get('remarks'),
            ))
            counts['cpus'] += 1

        for ram_data in rams:
            old_cid = _get_field(ram_data, 'computer_id', 'computerId')
            new_cid = computer_map.get(old_cid) if old_cid is not None else None
            db.session.add(RAM(
                computer_id=new_cid,
                brand=ram_data.get('brand'),
                model=ram_data.get('model'),
                capacity_gb=_get_field(ram_data, 'capacity_gb', 'capacityGb'),
                ram_type=_get_field(ram_data, 'ram_type', 'ramType'),
                slots_occupied=_get_field(ram_data, 'slots_occupied', 'slotsOccupied'),
                serial_number=_get_field(ram_data, 'serial_number', 'serialNumber'),
                price=ram_data.get('price'),
                warranty_until=_get_field(ram_data, 'warranty_until', 'warrantyUntil'),
                vendor=ram_data.get('vendor'),
                power_watts=_get_field(ram_data, 'power_watts', 'powerWatts'),
                purchase_date=_get_field(ram_data, 'purchase_date', 'purchaseDate'),
                remarks=ram_data.get('remarks'),
            ))
            counts['rams'] += 1

        for disk_data in disks:
            old_cid = _get_field(disk_data, 'computer_id', 'computerId')
            new_cid = computer_map.get(old_cid) if old_cid is not None else None
            db.session.add(Disk(
                computer_id=new_cid,
                brand=disk_data.get('brand'),
                model=disk_data.get('model'),
                capacity_gb=_get_field(disk_data, 'capacity_gb', 'capacityGb'),
                interface=disk_data.get('interface'),
                file_system=_get_field(disk_data, 'file_system', 'fileSystem'),
                mount_method=_get_field(disk_data, 'mount_method', 'mountMethod'),
                purpose=disk_data.get('purpose'),
                slot_info=_get_field(disk_data, 'slot_info', 'slotInfo'),
                is_boot_disk=bool(_get_field(disk_data, 'is_boot_disk', 'isBootDisk', default=False)),
                serial_number=_get_field(disk_data, 'serial_number', 'serialNumber'),
                price=disk_data.get('price'),
                warranty_until=_get_field(disk_data, 'warranty_until', 'warrantyUntil'),
                vendor=disk_data.get('vendor'),
                power_watts=_get_field(disk_data, 'power_watts', 'powerWatts'),
                purchase_date=_get_field(disk_data, 'purchase_date', 'purchaseDate'),
                remarks=disk_data.get('remarks'),
            ))
            counts['disks'] += 1

        for p_data in pcie_devices:
            old_cid = _get_field(p_data, 'computer_id', 'computerId')
            new_cid = computer_map.get(old_cid) if old_cid is not None else None
            db.session.add(PcieDevice(
                computer_id=new_cid,
                name=p_data['name'],
                device_type=_get_field(p_data, 'device_type', 'deviceType'),
                model=p_data.get('model'),
                serial_number=_get_field(p_data, 'serial_number', 'serialNumber'),
                price=p_data.get('price'),
                warranty_until=_get_field(p_data, 'warranty_until', 'warrantyUntil'),
                vendor=p_data.get('vendor'),
                power_watts=_get_field(p_data, 'power_watts', 'powerWatts'),
                purchase_date=_get_field(p_data, 'purchase_date', 'purchaseDate'),
                remarks=p_data.get('remarks'),
            ))
            counts['pcieDevices'] += 1

        # 5. OS Instances (pass 1: insert without parent_os_id)
        for os_data in os_instances:
            old_cid = _get_field(os_data, 'computer_id', 'computerId')
            new_cid = computer_map.get(old_cid)
            if new_cid is None:
                raise ValueError(f"OS instance '{os_data.get('name')}' references unknown computer_id: {old_cid}")
            os_obj = OsInstance(
                computer_id=new_cid,
                parent_os_id=None,
                name=os_data['name'],
                os_type=_get_field(os_data, 'os_type', 'osType'),
                ip_address=_get_field(os_data, 'ip_address', 'ipAddress'),
                mac_address=_get_field(os_data, 'mac_address', 'macAddress'),
                port=os_data.get('port'),
                pcie_passthrough=_get_field(os_data, 'pcie_passthrough', 'pciePassthrough'),
                notes=os_data.get('notes'),
            )
            db.session.add(os_obj)
            db.session.flush()
            old_os_id = os_data.get('id')
            if old_os_id is not None:
                os_map[old_os_id] = os_obj.id
            old_parent_id = _get_field(os_data, 'parent_os_id', 'parentOsId')
            if old_parent_id is not None:
                pending_parent_links.append((os_obj, old_parent_id))
            counts['osInstances'] += 1

        # Pass 2: remap parent_os_id (skip cross-host parents and break any cycles)
        for os_obj, old_parent_id in pending_parent_links:
            new_parent_id = os_map.get(old_parent_id)
            if new_parent_id is None or new_parent_id == os_obj.id:
                continue
            parent_obj = db.session.get(OsInstance, new_parent_id)
            if parent_obj is None or parent_obj.computer_id != os_obj.computer_id:
                continue
            visited = {os_obj.id}
            cursor = parent_obj
            creates_cycle = False
            while cursor is not None:
                if cursor.id in visited:
                    creates_cycle = True
                    break
                visited.add(cursor.id)
                if cursor.parent_os_id is None:
                    break
                cursor = db.session.get(OsInstance, cursor.parent_os_id)
            if not creates_cycle:
                os_obj.parent_os_id = new_parent_id

        # 6. Services
        for svc_data in services:
            old_os_id = _get_field(svc_data, 'os_instance_id', 'osInstanceId')
            new_os_id = os_map.get(old_os_id)
            if new_os_id is None:
                raise ValueError(f"Service '{svc_data.get('name')}' references unknown os_instance_id: {old_os_id}")
            db.session.add(Service(
                os_instance_id=new_os_id,
                name=svc_data['name'],
                type=svc_data.get('type'),
                protocol=svc_data.get('protocol'),
                ip_address=_get_field(svc_data, 'ip_address', 'ipAddress'),
                port=svc_data.get('port'),
                description=svc_data.get('description'),
            ))
            counts['services'] += 1

        # Mark database as initialized so restarts won't re-seed example data
        meta = db.session.get(AppMeta, 'example_data_seeded')
        if meta is None:
            db.session.add(AppMeta(key='example_data_seeded', value='1'))
        else:
            meta.value = '1'

        log_audit(
            'system', None, 'import',
            f'导入数据({mode}): 主机{counts["computers"]}, 系统{counts["osInstances"]}, 服务{counts["services"]}, PCIe{counts["pcieDevices"]}',
        )
        db.session.commit()
    except ValueError as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 400
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f'Import failed: {e}')
        return jsonify({'error': f'Import failed: {str(e)}'}), 500

    return jsonify({'message': 'Import successful', 'mode': mode, 'counts': counts}), 201
