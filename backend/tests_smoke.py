"""Isolated smoke tests for Homelab Manager backend (Round 1 + Round 2).

Uses a temporary SQLite database and never modifies backend/data/hardware.db.
Usage:
    python backend/tests_smoke.py
"""
import os
import sys
import socket
import threading
import tempfile
from http.server import BaseHTTPRequestHandler, HTTPServer

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import create_app, run_migrations, seed_data_if_empty, MIGRATIONS
from models import db, AppMeta, Computer


class _OkHandler(BaseHTTPRequestHandler):
    def do_HEAD(self):
        self.send_response(200)
        self.end_headers()

    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'ok')

    def log_message(self, format, *args):
        return


def _start_local_http_server():
    server = HTTPServer(('127.0.0.1', 0), _OkHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, port


def _find_closed_port():
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def run_tests():
    with tempfile.TemporaryDirectory() as td:
        db_path = os.path.join(td, 'smoke.db')
        app = create_app(db_path=db_path)
        client = app.test_client()
        try:
            _run_assertions(app, client)
        finally:
            with app.app_context():
                db.session.remove()
                db.engine.dispose()


def _run_assertions(app, client):
        # 1. SQLite WAL + schema migrations version
        with app.app_context():
            jm = db.session.execute(db.text('PRAGMA journal_mode')).scalar()
            assert jm.lower() == 'wal', f'Expected WAL, got {jm}'
            sv = db.session.get(AppMeta, 'schema_version')
            assert sv and int(sv.value) == MIGRATIONS[-1][0], f'Unexpected schema_version: {sv}'
            # Idempotent re-run
            run_migrations()

        # 2. Health, version, unknown API 404 JSON
        r = client.get('/api/health')
        assert r.status_code == 200 and r.get_json() == {'status': 'ok', 'db': 'connected'}, r.data

        r = client.get('/api/version')
        assert r.status_code == 200 and 'version' in r.get_json(), r.data

        r = client.get('/api/does-not-exist')
        assert r.status_code == 404 and r.is_json and r.get_json() == {'error': 'Not found'}, (r.status_code, r.data)

        # 3. Auth disabled by default
        r = client.get('/api/auth/status')
        assert r.status_code == 200 and r.get_json() == {'enabled': False, 'authenticated': True}, r.data

        # 4. Services list
        r = client.get('/api/services')
        assert r.status_code == 200 and len(r.get_json()) > 0 and 'os_instance' in r.get_json()[0]

        # 5. Computer new fields (ipmi_url, power_watts)
        r = client.post('/api/computers', json={
            'name': 'SmokeHost',
            'ip': '10.0.0.10',
            'location': 'Rack-Z',
            'ipmi_url': 'https://10.0.0.11',
            'power_watts': 125.5,
        })
        assert r.status_code == 201, r.data
        smoke_cid = r.get_json()['id']
        assert r.get_json()['ipmi_url'] == 'https://10.0.0.11'
        assert r.get_json()['power_watts'] == 125.5

        # 6. Null capacity_gb safety + new asset fields on RAM/Disk/CPU
        r = client.post('/api/cpus', json={
            'computer_id': smoke_cid,
            'model': 'Xeon Smoke',
            'cores': 8,
            'serial_number': 'SN-CPU-1',
            'price': 1200.0,
            'warranty_until': '2028-01-01',
            'vendor': 'Intel',
            'power_watts': 65.0,
        })
        assert r.status_code == 201 and r.get_json()['serial_number'] == 'SN-CPU-1'

        r = client.post('/api/rams', json={
            'computer_id': smoke_cid,
            'brand': 'Samsung',
            'capacity_gb': None,
            'serial_number': 'SN-RAM-1',
            'price': 300.0,
        })
        assert r.status_code == 201

        r = client.post('/api/disks', json={
            'computer_id': None,
            'brand': 'IdleDisk',
            'capacity_gb': None,
            'mount_method': 'NFS共享',
            'vendor': 'WD',
            'price': 500.0,
            'warranty_until': '2029-05-01',
            'power_watts': 6.5,
        })
        assert r.status_code == 201
        assert client.get('/api/computers').status_code == 200

        # 7. PCIe Device CRUD + unbind on computer delete
        r = client.post('/api/pcie-devices', json={
            'computer_id': smoke_cid,
            'name': 'RTX 4090',
            'device_type': 'GPU',
            'model': 'Founders Edition',
            'serial_number': 'SN-GPU-1',
            'price': 12999.0,
            'warranty_until': '2028-12-31',
            'vendor': 'NVIDIA',
            'power_watts': 450.0,
        })
        assert r.status_code == 201, r.data
        pcie_id = r.get_json()['id']

        r = client.get(f'/api/computers/{smoke_cid}')
        assert r.status_code == 200 and pcie_id in r.get_json()['pcieDeviceIds']

        r = client.put(f'/api/pcie-devices/{pcie_id}', json={'model': 'FE Rev2', 'power_watts': 400.0})
        assert r.status_code == 200 and r.get_json()['model'] == 'FE Rev2' and r.get_json()['power_watts'] == 400.0

        # 8. IP Group new fields (vlanId, gateway, dns)
        r = client.post('/api/ip-groups', json={
            'name': 'Management VLAN',
            'subnet': '10.10.0.0/24',
            'startIp': '10.10.0.1',
            'endIp': '10.10.0.50',
            'vlanId': '100',
            'gateway': '10.10.0.1',
            'dns': '10.10.0.2',
        })
        assert r.status_code == 201, r.data
        g = r.get_json()
        assert g['vlanId'] == '100' and g['gateway'] == '10.10.0.1' and g['dns'] == '10.10.0.2'

        # 9. OS instance PUT port/pcie_passthrough + self-parent reject + delete clears children
        first_cid = client.get('/api/computers').get_json()[0]['id']
        os_list = client.get(f'/api/computers/{first_cid}/os-instances').get_json()
        parent_id = next(o['id'] for o in os_list if o['parent_os_id'] is None)
        child_id = next(o['id'] for o in os_list if o['parent_os_id'] == parent_id)

        r = client.put(f'/api/os-instances/{parent_id}', json={'port': 9999, 'pcie_passthrough': '0000:01:00.0'})
        assert r.status_code == 200 and r.get_json()['port'] == 9999 and r.get_json()['pcie_passthrough'] == '0000:01:00.0'

        r = client.put(f'/api/os-instances/{parent_id}', json={'parent_os_id': parent_id})
        assert r.status_code == 400

        r = client.delete(f'/api/os-instances/{parent_id}')
        assert r.status_code == 204
        r = client.get(f'/api/os-instances/{child_id}')
        assert r.status_code == 200 and r.get_json()['parent_os_id'] is None

        # 10. Export Markdown & CSV
        r = client.get('/api/export/markdown')
        assert r.status_code == 200 and 'Homelab' in r.get_data(as_text=True)
        assert 'homelab_inventory.md' in r.headers.get('Content-Disposition', '')

        r = client.get('/api/export/csv')
        csv_text = r.get_data(as_text=True)
        assert r.status_code == 200 and csv_text.startswith('\ufeff')
        assert 'homelab_inventory.csv' in r.headers.get('Content-Disposition', '')
        assert 'pcie_device' in csv_text

        # 11. Export -> replace import roundtrip (including new fields & PCIe)
        exp = client.get('/api/export').get_json()
        for k in ('version', 'exportDate', 'typeConfigs', 'ipGroups', 'computers', 'hardware', 'pcieDevices', 'osInstances', 'services'):
            assert k in exp, f'Missing key in export: {k}'

        orig_counts = {
            'computers': len(exp['computers']),
            'rams': len(exp['hardware']['rams']),
            'disks': len(exp['hardware']['disks']),
            'pcieDevices': len(exp['pcieDevices']),
            'osInstances': len(exp['osInstances']),
            'services': len(exp['services']),
            'ipGroups': len(exp['ipGroups']),
            'typeConfigs': len(exp['typeConfigs']),
        }

        # Rollback on invalid JSON / bad payload
        assert client.post('/api/import?mode=replace', data='bad json', content_type='application/json').status_code == 400
        assert client.post('/api/import?mode=replace', json={'computers': 'not-a-list'}).status_code == 400
        assert len(client.get('/api/computers').get_json()) == orig_counts['computers']

        # Valid replace import
        r = client.post('/api/import?mode=replace', json=exp)
        assert r.status_code == 201, r.data
        exp2 = client.get('/api/export').get_json()
        assert len(exp2['computers']) == orig_counts['computers']
        assert len(exp2['hardware']['rams']) == orig_counts['rams']
        assert len(exp2['hardware']['disks']) == orig_counts['disks']
        assert len(exp2['pcieDevices']) == orig_counts['pcieDevices']
        assert len(exp2['osInstances']) == orig_counts['osInstances']
        assert len(exp2['services']) == orig_counts['services']
        assert len(exp2['ipGroups']) == orig_counts['ipGroups']
        assert len(exp2['typeConfigs']) == orig_counts['typeConfigs']
        assert any(d['computer_id'] is None and d['mount_method'] == 'NFS共享' for d in exp2['hardware']['disks'])
        assert any(p['name'] == 'RTX 4090' and p['serial_number'] == 'SN-GPU-1' for p in exp2['pcieDevices'])
        assert any(c['ipmi_url'] == 'https://10.0.0.11' for c in exp2['computers'])
        assert any(gr['vlanId'] == '100' and gr['gateway'] == '10.10.0.1' for gr in exp2['ipGroups'])

        # Merge import does not duplicate typeConfigs/ipGroups
        r = client.post('/api/import?mode=merge', json=exp)
        assert r.status_code == 201, r.data
        exp3 = client.get('/api/export').get_json()
        assert len(exp3['typeConfigs']) == orig_counts['typeConfigs']
        assert len(exp3['ipGroups']) == orig_counts['ipGroups']

        # 12. Audit logs recorded
        r = client.get('/api/audit-logs?limit=20')
        assert r.status_code == 200
        logs = r.get_json()
        assert len(logs) > 0 and all(k in logs[0] for k in ('id', 'entity_type', 'action', 'summary', 'created_at'))

        # 13. Service reachability probe
        server, open_port = _start_local_http_server()
        try:
            closed_port = _find_closed_port()
            os_id = client.get('/api/export').get_json()['osInstances'][0]['id']
            s_ok = client.post(f'/api/os-instances/{os_id}/services', json={
                'name': 'ProbeOK',
                'protocol': 'http',
                'ip_address': '127.0.0.1',
                'port': open_port,
            }).get_json()
            s_fail = client.post(f'/api/os-instances/{os_id}/services', json={
                'name': 'ProbeFail',
                'protocol': 'tcp',
                'ip_address': '127.0.0.1',
                'port': closed_port,
            }).get_json()

            r = client.post('/api/services/check', json={'ids': [s_ok['id'], s_fail['id']]})
            assert r.status_code == 200, r.data
            results = r.get_json()['results']
            assert results[str(s_ok['id'])]['online'] is True
            assert results[str(s_ok['id'])]['status_code'] == 200
            assert results[str(s_ok['id'])]['latency_ms'] is not None
            assert results[str(s_fail['id'])]['online'] is False
        finally:
            server.shutdown()
            server.server_close()

        # 14. Computer delete unbinds PCIe devices
        c_list = client.get('/api/computers').get_json()
        smoke_after = next(c for c in c_list if c['name'] == 'SmokeHost')
        assert client.delete(f"/api/computers/{smoke_after['id']}").status_code == 204
        pcie_after = client.get('/api/pcie-devices').get_json()
        assert any(p['computer_id'] is None for p in pcie_after if p['name'] == 'RTX 4090')

        # 15. Optional Auth enabled flow
        app.config['AUTH_PASSWORD'] = 'supersecret'
        auth_client = app.test_client()
        assert auth_client.get('/api/auth/status').get_json() == {'enabled': True, 'authenticated': False}
        assert auth_client.get('/api/health').status_code == 200
        assert auth_client.get('/api/version').status_code == 200
        assert auth_client.get('/api/computers').status_code == 401
        assert auth_client.post('/api/auth/login', json={'password': 'wrong'}).status_code == 401
        assert auth_client.post('/api/auth/login', json={'password': 'supersecret'}).status_code == 200
        assert auth_client.get('/api/auth/status').get_json() == {'enabled': True, 'authenticated': True}
        assert auth_client.get('/api/computers').status_code == 200
        assert auth_client.post('/api/auth/logout').status_code == 200
        assert auth_client.get('/api/computers').status_code == 401
        app.config['AUTH_PASSWORD'] = ''

        # 16. Round 3 integrity & validation regressions
        # Missing name -> 400 (not 500)
        assert client.post('/api/computers', json={'ip': '10.0.0.99'}).status_code == 400
        assert client.post('/api/ip-groups', json={'subnet': '10.0.0.0/24'}).status_code == 400
        assert client.post('/api/type-configs', json={'category': 'os_type'}).status_code == 400
        assert client.post('/api/pcie-devices', json={'model': 'NoName'}).status_code == 400
        assert client.post('/api/import?mode=replace', json={'pcieDevices': 'bad'}).status_code == 400

        # Non-existent / null os_instance_id on PUT /api/services/<id> -> 400
        svc_id = client.get('/api/services').get_json()[0]['id']
        assert client.put(f'/api/services/{svc_id}', json={'os_instance_id': 999999}).status_code == 400
        assert client.put(f'/api/services/{svc_id}', json={'os_instance_id': None}).status_code == 400

        # Cross-host, non-existent, and indirect cycle parent_os_id -> 400
        hc1 = client.post('/api/computers', json={'name': 'HostA |Pipe\nLine'}).get_json()['id']
        hc2 = client.post('/api/computers', json={'name': 'HostB'}).get_json()['id']
        oa = client.post(f'/api/computers/{hc1}/os-instances', json={'name': 'OS-A'}).get_json()['id']
        ob = client.post(f'/api/computers/{hc1}/os-instances', json={'name': 'OS-B', 'parent_os_id': oa}).get_json()['id']
        # Cross-host parent on POST & PUT
        assert client.post(f'/api/computers/{hc2}/os-instances', json={'name': 'OS-C', 'parent_os_id': oa}).status_code == 400
        assert client.put(f'/api/os-instances/{ob}', json={'parent_os_id': 999999}).status_code == 400
        # Indirect cycle A -> B -> A
        assert client.put(f'/api/os-instances/{oa}', json={'parent_os_id': ob}).status_code == 400

        # Markdown table escaping for | and newlines
        md = client.get('/api/export/markdown').get_data(as_text=True)
        assert 'HostA \\|Pipe Line' in md, 'Markdown table cell not escaped properly'

        # 17. Deleting all computers and calling seed_data_if_empty does NOT re-seed
        with app.app_context():
            for c in Computer.query.all():
                db.session.delete(c)
            db.session.commit()
            seed_data_if_empty()
            assert Computer.query.count() == 0, 'Should not re-seed after deletion!'

        print('ALL ROUND 1 + ROUND 2 + ROUND 3 SMOKE TESTS PASSED!')


if __name__ == '__main__':
    run_tests()
