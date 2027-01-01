from flask import Blueprint, request, jsonify
from models import db, OsInstance, Service, log_audit, validate_parent_os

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
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON payload'}), 400
    name = (data.get('name') or '').strip() if isinstance(data.get('name'), str) else ''
    if not name:
        return jsonify({'error': 'name is required'}), 400
    service = Service(
        os_instance_id=os_instance_id,
        name=name,
        type=data.get('type'),
        protocol=data.get('protocol'),
        ip_address=data.get('ip_address') if 'ip_address' in data else data.get('ipAddress'),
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
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON payload'}), 400

    if 'parent_os_id' in data or 'parentOsId' in data:
        new_parent_id = data.get('parent_os_id') if 'parent_os_id' in data else data.get('parentOsId')
        err = validate_parent_os(new_parent_id, instance.computer_id, current_os_id=id)
        if err:
            return jsonify({'error': err}), 400
        instance.parent_os_id = new_parent_id

    if 'name' in data:
        new_name = (data.get('name') or '').strip() if isinstance(data.get('name'), str) else ''
        if not new_name:
            return jsonify({'error': 'name is required'}), 400
        instance.name = new_name
    instance.os_type = data.get('os_type', instance.os_type)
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
