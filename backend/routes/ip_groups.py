from flask import Blueprint, request, jsonify
from models import db, IpGroup, log_audit

ip_groups_bp = Blueprint('ip_groups', __name__)


def _pick(data, *keys, default=None):
    for k in keys:
        if k in data:
            return data[k]
    return default


def _has_any(data, *keys):
    return any(k in data for k in keys)


@ip_groups_bp.route('/ip-groups', methods=['GET'])
def get_ip_groups():
    groups = IpGroup.query.all()
    return jsonify([g.to_dict() for g in groups])


@ip_groups_bp.route('/ip-groups', methods=['POST'])
def create_ip_group():
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON payload'}), 400
    name = (data.get('name') or '').strip() if isinstance(data.get('name'), str) else ''
    if not name:
        return jsonify({'error': 'name is required'}), 400
    group = IpGroup(
        name=name,
        subnet=data.get('subnet'),
        start_ip=_pick(data, 'startIp', 'start_ip'),
        end_ip=_pick(data, 'endIp', 'end_ip'),
        vlan_id=_pick(data, 'vlanId', 'vlan_id'),
        gateway=data.get('gateway'),
        dns=data.get('dns')
    )
    db.session.add(group)
    db.session.flush()
    log_audit('ip_group', group.id, 'create', f'新增IP分组: {group.name}')
    db.session.commit()
    return jsonify(group.to_dict()), 201


@ip_groups_bp.route('/ip-groups/<int:id>', methods=['PUT'])
def update_ip_group(id):
    group = IpGroup.query.get_or_404(id)
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON payload'}), 400
    if 'name' in data:
        new_name = (data.get('name') or '').strip() if isinstance(data.get('name'), str) else ''
        if not new_name:
            return jsonify({'error': 'name is required'}), 400
        group.name = new_name
    if 'subnet' in data:
        group.subnet = data['subnet']
    if _has_any(data, 'startIp', 'start_ip'):
        group.start_ip = _pick(data, 'startIp', 'start_ip')
    if _has_any(data, 'endIp', 'end_ip'):
        group.end_ip = _pick(data, 'endIp', 'end_ip')
    if _has_any(data, 'vlanId', 'vlan_id'):
        group.vlan_id = _pick(data, 'vlanId', 'vlan_id')
    if 'gateway' in data:
        group.gateway = data['gateway']
    if 'dns' in data:
        group.dns = data['dns']
    log_audit('ip_group', group.id, 'update', f'更新IP分组: {group.name}')
    db.session.commit()
    return jsonify(group.to_dict())


@ip_groups_bp.route('/ip-groups/<int:id>', methods=['DELETE'])
def delete_ip_group(id):
    group = IpGroup.query.get_or_404(id)
    summary = f'删除IP分组: {group.name}'
    db.session.delete(group)
    log_audit('ip_group', id, 'delete', summary)
    db.session.commit()
    return '', 204
