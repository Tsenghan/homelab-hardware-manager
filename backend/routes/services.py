import socket
import ssl
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Blueprint, request, jsonify
from models import db, OsInstance, Service, log_audit

services_bp = Blueprint('services', __name__)


def _default_port(protocol):
    p = (protocol or '').lower()
    return {
        'http': 80,
        'https': 443,
        'ssh': 22,
        'rdp': 3389,
        'vnc': 5900,
    }.get(p)


def _format_url_host(host):
    if ':' in host and not host.startswith('['):
        return f'[{host}]'
    return host


def _probe_target(target):
    svc_id, host, port, proto = target
    if not host or not port:
        return svc_id, {'online': False, 'latency_ms': None, 'status_code': None}

    try:
        port_num = int(port)
        if not (1 <= port_num <= 65535):
            return svc_id, {'online': False, 'latency_ms': None, 'status_code': None}
    except (TypeError, ValueError):
        return svc_id, {'online': False, 'latency_ms': None, 'status_code': None}

    timeout = 1.5
    start = time.monotonic()
    try:
        with socket.create_connection((host, port_num), timeout=timeout):
            latency_ms = int(round((time.monotonic() - start) * 1000))
    except Exception:
        return svc_id, {'online': False, 'latency_ms': None, 'status_code': None}

    status_code = None
    if proto in ('http', 'https'):
        url = f'{proto}://{_format_url_host(host)}:{port_num}/'
        req = urllib.request.Request(url, method='HEAD')
        ctx = ssl._create_unverified_context() if proto == 'https' else None
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                status_code = getattr(resp, 'status', None)
        except urllib.error.HTTPError as e:
            status_code = e.code
        except Exception:
            status_code = None

    return svc_id, {'online': True, 'latency_ms': latency_ms, 'status_code': status_code}


@services_bp.route('/services', methods=['GET'])
def get_all_services():
    services = Service.query.all()
    return jsonify([s.to_dict() for s in services])


@services_bp.route('/services/check', methods=['POST'])
def check_services():
    data = request.get_json(silent=True) or {}
    ids = data.get('ids')
    if isinstance(ids, list) and ids:
        services = Service.query.filter(Service.id.in_(ids)).all()
    else:
        services = Service.query.all()

    results = {}
    if not services:
        return jsonify({'results': results})

    # Extract plain tuples on the main request thread to avoid cross-thread ORM access
    targets = []
    for svc in services:
        host = (svc.ip_address or '').strip()
        if not host and svc.os_instance and svc.os_instance.ip_address:
            host = svc.os_instance.ip_address.strip()
        port = svc.port or _default_port(svc.protocol)
        proto = (svc.protocol or '').lower()
        targets.append((svc.id, host, port, proto))

    max_workers = min(16, max(1, len(targets)))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(_probe_target, t) for t in targets]
        for fut in as_completed(futures):
            try:
                svc_id, info = fut.result()
                results[str(svc_id)] = info
            except Exception:
                continue

    return jsonify({'results': results})


@services_bp.route('/services/<int:id>', methods=['GET'])
def get_service(id):
    service = Service.query.get_or_404(id)
    return jsonify(service.to_dict())


@services_bp.route('/services/<int:id>', methods=['PUT'])
def update_service(id):
    service = Service.query.get_or_404(id)
    data = request.get_json(silent=True)
    if data is None or not isinstance(data, dict):
        return jsonify({'error': 'Invalid JSON payload'}), 400

    if 'osInstanceId' in data or 'os_instance_id' in data:
        raw_oid = data.get('osInstanceId') if 'osInstanceId' in data else data.get('os_instance_id')
        if raw_oid is None or isinstance(raw_oid, bool) or not isinstance(raw_oid, int):
            return jsonify({'error': 'os_instance_id must be a valid integer'}), 400
        if db.session.get(OsInstance, raw_oid) is None:
            return jsonify({'error': f'OS instance {raw_oid} does not exist'}), 400
        service.os_instance_id = raw_oid

    if 'name' in data:
        new_name = (data.get('name') or '').strip() if isinstance(data.get('name'), str) else ''
        if not new_name:
            return jsonify({'error': 'name is required'}), 400
        service.name = new_name
    service.type = data.get('type', service.type)
    service.protocol = data.get('protocol', service.protocol)
    if 'ip_address' in data or 'ipAddress' in data:
        service.ip_address = data.get('ip_address') if 'ip_address' in data else data.get('ipAddress')
    service.port = data.get('port', service.port)
    service.description = data.get('description', service.description)
    log_audit('service', service.id, 'update', f'更新服务: {service.name}')
    db.session.commit()
    return jsonify(service.to_dict())


@services_bp.route('/services/<int:id>', methods=['DELETE'])
def delete_service(id):
    service = Service.query.get_or_404(id)
    summary = f'删除服务: {service.name}'
    db.session.delete(service)
    log_audit('service', id, 'delete', summary)
    db.session.commit()
    return '', 204
