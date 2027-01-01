from flask import Blueprint, request, jsonify
from models import db, OsInstance, Service, log_audit

os_instances_bp = Blueprint('os_instances', __name__)


@os_instances_bp.route('/os-instances/<int:id>', methods=['GET'])
def get_os_instance(id):
    instance = OsInstance.query.get_or_404(id)
    return jsonify(instance.to_dict(include_details=True))


@os_instances_bp.route('/os-instances/<int:os_instance_id>/services', methods=['GET'])
def get_services(os_instance_id):
    OsInstance.query.get_or_404(os_instance_id)
    services = Service.query.filter_by(os_instance_id=os_instance_id).all()
    return jsonify([s.to_dict() for s in services])


@os_instances_bp.route('/os-instances/<int:os_instance_id>/services', methods=['POST'])
def create_service(os_instance_id):
    OsInstance.query.get_or_404(os_instance_id)
    data = request.get_json() or {}
    service = Service(
        os_instance_id=os_instance_id,
        name=data.get('name'),
        type=data.get('type'),
        protocol=data.get('protocol'),
        ip_address=data.get('ip_address'),
        port=data.get('port'),
        description=data.get('description')
    )
    db.session.add(service)
    db.session.flush()
    log_audit('service', service.id, 'create', f'新增服务: {service.name}')
    db.session.commit()
    return jsonify(service.to_dict()), 201


@os_instances_bp.route('/os-instances/<int:id>', methods=['PUT'])
def update_os_instance(id):
    instance = OsInstance.query.get_or_404(id)
    data = request.get_json() or {}
    if 'parent_os_id' in data and data['parent_os_id'] == id:
        return jsonify({'error': 'Cannot set parent_os_id to self'}), 400
    instance.name = data.get('name', instance.name)
    instance.os_type = data.get('os_type', instance.os_type)
    if 'parent_os_id' in data:
        instance.parent_os_id = data['parent_os_id']
    instance.ip_address = data.get('ip_address', instance.ip_address)
    instance.mac_address = data.get('mac_address', instance.mac_address)
    if 'port' in data:
        instance.port = data['port']
    if 'pcie_passthrough' in data:
        instance.pcie_passthrough = data['pcie_passthrough']
    instance.notes = data.get('notes', instance.notes)
    log_audit('os_instance', instance.id, 'update', f'更新系统实例: {instance.name}')
    db.session.commit()
    return jsonify(instance.to_dict(include_details=True))
