import socket
import ssl
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from flask import Blueprint, request, jsonify
from models import db, Service, log_audit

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


def _probe_service(svc):
    host = (svc.ip_address or '').strip()
    if not host and svc.os_instance and svc.os_instance.ip_address:
        host = svc.os_instance.ip_address.strip()
    port = svc.port or _default_port(svc.protocol)
    if not host or not port:
        return svc.id, {'online': False, 'latency_ms': None, 'status_code': None}

    timeout = 1.5
    start = time.monotonic()
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            latency_ms = int(round((time.monotonic() - start) * 1000))
    except Exception:
        return svc.id, {'online': False, 'latency_ms': None, 'status_code': None}

    status_code = None
    proto = (svc.protocol or '').lower()
    if proto in ('http', 'https'):
        url = f'{proto}://{host}:{int(port)}/'
        req = urllib.request.Request(url, method='HEAD')
        ctx = ssl._create_unverified_context() if proto == 'https' else None
        try:
            with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
                status_code = getattr(resp, 'status', None)
        except urllib.error.HTTPError as e:
            status_code = e.code
        except Exception:
            status_code = None

    return svc.id, {'online': True, 'latency_ms': latency_ms, 'status_code': status_code}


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

    max_workers = min(16, max(1, len(services)))
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = [executor.submit(_probe_service, svc) for svc in services]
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
    data = request.get_json() or {}
    service.name = data.get('name', service.name)
    service.type = data.get('type', service.type)
    service.protocol = data.get('protocol', service.protocol)
    service.ip_address = data.get('ip_address', service.ip_address)
    service.port = data.get('port', service.port)
    service.description = data.get('description', service.description)
    if 'osInstanceId' in data:
        service.os_instance_id = data.get('osInstanceId')
    elif 'os_instance_id' in data:
        service.os_instance_id = data.get('os_instance_id')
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
