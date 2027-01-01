from flask import Blueprint, request, jsonify
from models import db, TypeConfig, log_audit

type_configs_bp = Blueprint('type_configs', __name__)


@type_configs_bp.route('/type-configs', methods=['GET'])
def get_type_configs():
    configs = TypeConfig.query.all()
    return jsonify([c.to_dict() for c in configs])


@type_configs_bp.route('/type-configs', methods=['POST'])
def create_type_config():
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON payload'}), 400
    category = (data.get('category') or '').strip() if isinstance(data.get('category'), str) else ''
    name = (data.get('name') or '').strip() if isinstance(data.get('name'), str) else ''
    if not category or not name:
        return jsonify({'error': 'category and name are required'}), 400

    # 检查同名配置是否已存在
    existing = TypeConfig.query.filter_by(category=category, name=name).first()
    if existing:
        return jsonify({'error': '该配置项已存在'}), 409

    config = TypeConfig(
        category=category,
        name=name,
        color=data.get('color', '#409EFF')
    )
    db.session.add(config)
    db.session.flush()
    log_audit('type_config', config.id, 'create', f'新增配置({category}): {name}')
    db.session.commit()
    return jsonify(config.to_dict()), 201


@type_configs_bp.route('/type-configs/<int:id>', methods=['PUT'])
def update_type_config(id):
    config = TypeConfig.query.get_or_404(id)
    data = request.get_json() or {}
    name = data.get('name')

    # 检查改名后是否与其他配置重名
    if name and name != config.name:
        duplicate = TypeConfig.query.filter_by(category=config.category, name=name).first()
        if duplicate:
            return jsonify({'error': '该配置项已存在'}), 409

    config.name = name or config.name
    config.color = data.get('color', config.color)
    log_audit('type_config', config.id, 'update', f'更新配置({config.category}): {config.name}')
    db.session.commit()
    return jsonify(config.to_dict())


@type_configs_bp.route('/type-configs/<int:id>', methods=['DELETE'])
def delete_type_config(id):
    config = TypeConfig.query.get_or_404(id)
    summary = f'删除配置({config.category}): {config.name}'
    db.session.delete(config)
    log_audit('type_config', id, 'delete', summary)
    db.session.commit()
    return '', 204
