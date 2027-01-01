from flask_sqlalchemy import SQLAlchemy
from datetime import datetime, timezone

db = SQLAlchemy()


def log_audit(entity_type, entity_id, action, summary=''):
    """Append an AuditLog record to the current session (caller commits)."""
    entry = AuditLog(
        entity_type=entity_type,
        entity_id=entity_id,
        action=action,
        summary=(summary or '')[:500],
    )
    db.session.add(entry)
    return entry


def validate_parent_os(parent_os_id, computer_id, current_os_id=None):
    """Validate parent_os_id exists, belongs to the same host, and forms no cycle.

    Returns an error message string if invalid, or None if valid.
    """
    if parent_os_id is None:
        return None
    if current_os_id is not None and parent_os_id == current_os_id:
        return 'Cannot set parent_os_id to self'
    parent = db.session.get(OsInstance, parent_os_id)
    if parent is None:
        return f'Parent OS instance {parent_os_id} does not exist'
    if parent.computer_id != computer_id:
        return 'Parent OS instance must belong to the same host'
    if current_os_id is not None:
        visited = {current_os_id}
        cursor = parent
        while cursor is not None:
            if cursor.id in visited:
                return 'Setting this parent_os_id would create a cycle'
            visited.add(cursor.id)
            if cursor.parent_os_id is None:
                break
            cursor = db.session.get(OsInstance, cursor.parent_os_id)
    return None


class Computer(db.Model):
    __tablename__ = 'computers'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    ip = db.Column(db.String(50))
    location = db.Column(db.String(100))
    remarks = db.Column(db.Text)
    status = db.Column(db.String(20), default='online')
    ipmi_url = db.Column(db.String(200))
    power_watts = db.Column(db.Float)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    cpus = db.relationship('CPU', backref='computer', lazy=True)
    rams = db.relationship('RAM', backref='computer', lazy=True)
    disks = db.relationship('Disk', backref='computer', lazy=True)
    pcie_devices = db.relationship('PcieDevice', backref='computer', lazy=True)
    os_instances = db.relationship('OsInstance', backref='computer', lazy=True, cascade='all, delete-orphan')

    def to_dict(self, include_details=False):
        data = {
            'id': self.id,
            'name': self.name,
            'ip': self.ip,
            'location': self.location,
            'remarks': self.remarks,
            'status': self.status,
            'ipmi_url': self.ipmi_url,
            'power_watts': self.power_watts,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }
        if include_details:
            data['cpus'] = [cpu.to_dict() for cpu in self.cpus]
            data['rams'] = [ram.to_dict() for ram in self.rams]
            data['disks'] = [disk.to_dict() for disk in self.disks]
            data['pcie_devices'] = [p.to_dict() for p in self.pcie_devices]
            data['os_instances'] = [os.to_dict(include_details=True) for os in self.os_instances]
            data['cpuIds'] = [cpu.id for cpu in self.cpus]
            data['ramIds'] = [ram.id for ram in self.rams]
            data['diskIds'] = [disk.id for disk in self.disks]
            data['pcieDeviceIds'] = [p.id for p in self.pcie_devices]
            data['osInstanceIds'] = [os.id for os in self.os_instances]
            data['total_ram'] = sum((r.capacity_gb or 0) for r in self.rams)
            data['total_disk'] = sum((d.capacity_gb or 0) for d in self.disks)
            data['vm_count'] = len(self.os_instances)
        return data


class CPU(db.Model):
    __tablename__ = 'cpus'

    id = db.Column(db.Integer, primary_key=True)
    computer_id = db.Column(db.Integer, db.ForeignKey('computers.id'), nullable=True)
    model = db.Column(db.String(100))
    cores = db.Column(db.Integer)
    clock_speed = db.Column(db.Float)
    serial_number = db.Column(db.String(100))
    price = db.Column(db.Float)
    warranty_until = db.Column(db.String(20))
    vendor = db.Column(db.String(100))
    power_watts = db.Column(db.Float)
    purchase_date = db.Column(db.String(20))
    remarks = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'computer_id': self.computer_id,
            'model': self.model,
            'cores': self.cores,
            'clock_speed': self.clock_speed,
            'serial_number': self.serial_number,
            'price': self.price,
            'warranty_until': self.warranty_until,
            'vendor': self.vendor,
            'power_watts': self.power_watts,
            'purchase_date': self.purchase_date,
            'remarks': self.remarks
        }


class RAM(db.Model):
    __tablename__ = 'rams'

    id = db.Column(db.Integer, primary_key=True)
    computer_id = db.Column(db.Integer, db.ForeignKey('computers.id'), nullable=True)
    brand = db.Column(db.String(50))
    model = db.Column(db.String(50))
    capacity_gb = db.Column(db.Integer)
    ram_type = db.Column(db.String(20))
    slots_occupied = db.Column(db.String(20))
    serial_number = db.Column(db.String(100))
    price = db.Column(db.Float)
    warranty_until = db.Column(db.String(20))
    vendor = db.Column(db.String(100))
    power_watts = db.Column(db.Float)
    purchase_date = db.Column(db.String(20))
    remarks = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'computer_id': self.computer_id,
            'brand': self.brand,
            'model': self.model,
            'capacity_gb': self.capacity_gb,
            'ram_type': self.ram_type,
            'slots_occupied': self.slots_occupied,
            'serial_number': self.serial_number,
            'price': self.price,
            'warranty_until': self.warranty_until,
            'vendor': self.vendor,
            'power_watts': self.power_watts,
            'purchase_date': self.purchase_date,
            'remarks': self.remarks
        }


class Disk(db.Model):
    __tablename__ = 'disks'

    id = db.Column(db.Integer, primary_key=True)
    computer_id = db.Column(db.Integer, db.ForeignKey('computers.id'), nullable=True)
    brand = db.Column(db.String(50))
    model = db.Column(db.String(50))
    capacity_gb = db.Column(db.Integer)
    interface = db.Column(db.String(50))
    file_system = db.Column(db.String(50))
    mount_method = db.Column(db.String(50))
    purpose = db.Column(db.String(50))
    slot_info = db.Column(db.String(20))
    is_boot_disk = db.Column(db.Boolean, default=False)
    serial_number = db.Column(db.String(100))
    price = db.Column(db.Float)
    warranty_until = db.Column(db.String(20))
    vendor = db.Column(db.String(100))
    power_watts = db.Column(db.Float)
    purchase_date = db.Column(db.String(20))
    remarks = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'computer_id': self.computer_id,
            'brand': self.brand,
            'model': self.model,
            'capacity_gb': self.capacity_gb,
            'interface': self.interface,
            'file_system': self.file_system,
            'mount_method': self.mount_method,
            'purpose': self.purpose,
            'slot_info': self.slot_info,
            'is_boot_disk': self.is_boot_disk,
            'serial_number': self.serial_number,
            'price': self.price,
            'warranty_until': self.warranty_until,
            'vendor': self.vendor,
            'power_watts': self.power_watts,
            'purchase_date': self.purchase_date,
            'remarks': self.remarks
        }


class PcieDevice(db.Model):
    __tablename__ = 'pcie_devices'

    id = db.Column(db.Integer, primary_key=True)
    computer_id = db.Column(db.Integer, db.ForeignKey('computers.id'), nullable=True)
    name = db.Column(db.String(100), nullable=False)
    device_type = db.Column(db.String(50))
    model = db.Column(db.String(100))
    serial_number = db.Column(db.String(100))
    price = db.Column(db.Float)
    warranty_until = db.Column(db.String(20))
    vendor = db.Column(db.String(100))
    power_watts = db.Column(db.Float)
    purchase_date = db.Column(db.String(20))
    remarks = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'computer_id': self.computer_id,
            'name': self.name,
            'device_type': self.device_type,
            'model': self.model,
            'serial_number': self.serial_number,
            'price': self.price,
            'warranty_until': self.warranty_until,
            'vendor': self.vendor,
            'power_watts': self.power_watts,
            'purchase_date': self.purchase_date,
            'remarks': self.remarks
        }


class OsInstance(db.Model):
    __tablename__ = 'os_instances'

    id = db.Column(db.Integer, primary_key=True)
    computer_id = db.Column(db.Integer, db.ForeignKey('computers.id'), nullable=False)
    parent_os_id = db.Column(db.Integer, db.ForeignKey('os_instances.id'))
    name = db.Column(db.String(100), nullable=False)
    os_type = db.Column(db.String(20))
    ip_address = db.Column(db.String(50))
    mac_address = db.Column(db.String(50))
    port = db.Column(db.Integer)
    pcie_passthrough = db.Column(db.String(100))
    notes = db.Column(db.Text)

    services = db.relationship('Service', backref='os_instance', lazy=True, cascade='all, delete-orphan')
    children = db.relationship('OsInstance', backref=db.backref('parent', remote_side=[id]), lazy=True)

    def to_dict(self, include_details=False):
        data = {
            'id': self.id,
            'computer_id': self.computer_id,
            'parent_os_id': self.parent_os_id,
            'name': self.name,
            'os_type': self.os_type,
            'ip_address': self.ip_address,
            'mac_address': self.mac_address,
            'port': self.port,
            'pcie_passthrough': self.pcie_passthrough,
            'notes': self.notes,
            'computer_name': self.computer.name if self.computer else None
        }
        if include_details:
            data['services'] = [s.to_dict() for s in self.services]
            data['children'] = [c.to_dict(include_details=False) for c in self.children]
        return data


class Service(db.Model):
    __tablename__ = 'services'

    id = db.Column(db.Integer, primary_key=True)
    os_instance_id = db.Column(db.Integer, db.ForeignKey('os_instances.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    type = db.Column(db.String(50))
    protocol = db.Column(db.String(10))
    ip_address = db.Column(db.String(50))
    port = db.Column(db.Integer)
    description = db.Column(db.Text)

    def to_dict(self):
        return {
            'id': self.id,
            'os_instance_id': self.os_instance_id,
            'name': self.name,
            'type': self.type,
            'protocol': self.protocol,
            'ip_address': self.ip_address,
            'port': self.port,
            'description': self.description,
            'os_instance': {'id': self.os_instance.id, 'name': self.os_instance.name} if self.os_instance else None
        }


class IpGroup(db.Model):
    __tablename__ = 'ip_groups'

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    subnet = db.Column(db.String(20))
    start_ip = db.Column(db.String(20))
    end_ip = db.Column(db.String(20))
    vlan_id = db.Column(db.String(20))
    gateway = db.Column(db.String(50))
    dns = db.Column(db.String(100))

    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'subnet': self.subnet,
            'startIp': self.start_ip,
            'endIp': self.end_ip,
            'vlanId': self.vlan_id,
            'gateway': self.gateway,
            'dns': self.dns
        }


class TypeConfig(db.Model):
    __tablename__ = 'type_configs'

    id = db.Column(db.Integer, primary_key=True)
    category = db.Column(db.String(20), nullable=False)  # 'os_type' or 'protocol'
    name = db.Column(db.String(50), nullable=False)
    color = db.Column(db.String(20), default='#409EFF')

    def to_dict(self):
        return {
            'id': self.id,
            'category': self.category,
            'name': self.name,
            'color': self.color
        }


class AuditLog(db.Model):
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    entity_type = db.Column(db.String(50), nullable=False)
    entity_id = db.Column(db.Integer, nullable=True)
    action = db.Column(db.String(30), nullable=False)
    summary = db.Column(db.String(500))
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc).replace(tzinfo=None))

    def to_dict(self):
        return {
            'id': self.id,
            'entity_type': self.entity_type,
            'entity_id': self.entity_id,
            'action': self.action,
            'summary': self.summary,
            'created_at': (self.created_at.isoformat() + 'Z') if self.created_at else None
        }


class AppMeta(db.Model):
    __tablename__ = 'app_meta'

    key = db.Column(db.String(64), primary_key=True)
    value = db.Column(db.Text)
