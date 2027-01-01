import os
import sys
import hmac
import secrets
import sqlite3

# Ensure backend/ is in path whether running via `python main.py` or gunicorn
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

APP_VERSION = os.environ.get("APP_VERSION", "1.0.2")

from flask import Flask, send_from_directory, jsonify, request, session
from flask_cors import CORS
from sqlalchemy import event, inspect
from sqlalchemy.engine import Engine
from models import db

AUTH_EXEMPT_PATHS = {
    '/api/health',
    '/api/version',
    '/api/auth/status',
    '/api/auth/login',
    '/api/auth/logout',
}

# Ordered, idempotent schema migrations: (version, [(table, column, sql_type), ...])
MIGRATIONS = [
    (1, [
        ('disks', 'mount_method', 'VARCHAR(50)'),
    ]),
    (2, [
        ('computers', 'ipmi_url', 'VARCHAR(200)'),
        ('computers', 'power_watts', 'FLOAT'),
    ]),
    (3, [
        ('cpus', 'serial_number', 'VARCHAR(100)'),
        ('cpus', 'price', 'FLOAT'),
        ('cpus', 'warranty_until', 'VARCHAR(20)'),
        ('cpus', 'vendor', 'VARCHAR(100)'),
        ('cpus', 'power_watts', 'FLOAT'),
        ('rams', 'serial_number', 'VARCHAR(100)'),
        ('rams', 'price', 'FLOAT'),
        ('rams', 'warranty_until', 'VARCHAR(20)'),
        ('rams', 'vendor', 'VARCHAR(100)'),
        ('rams', 'power_watts', 'FLOAT'),
        ('disks', 'serial_number', 'VARCHAR(100)'),
        ('disks', 'price', 'FLOAT'),
        ('disks', 'warranty_until', 'VARCHAR(20)'),
        ('disks', 'vendor', 'VARCHAR(100)'),
        ('disks', 'power_watts', 'FLOAT'),
    ]),
    (4, [
        ('ip_groups', 'vlan_id', 'VARCHAR(20)'),
        ('ip_groups', 'gateway', 'VARCHAR(50)'),
        ('ip_groups', 'dns', 'VARCHAR(100)'),
    ]),
]


@event.listens_for(Engine, 'connect')
def _set_sqlite_pragma(dbapi_connection, connection_record):
    if isinstance(dbapi_connection, sqlite3.Connection):
        cursor = dbapi_connection.cursor()
        try:
            cursor.execute('PRAGMA busy_timeout=5000')
            cursor.execute('PRAGMA foreign_keys=ON')
            try:
                cursor.execute('PRAGMA journal_mode=WAL')
            except sqlite3.OperationalError as e:
                print(f'Warning: SQLite WAL mode unavailable ({e}); falling back to default journal mode.')
        finally:
            cursor.close()


def create_app(db_path=None):
    app = Flask(__name__)

    base_dir = os.path.dirname(os.path.abspath(__file__))
    project_dir = os.path.dirname(base_dir)  # go up from backend/ to project root
    frontend_dir = os.path.join(project_dir, 'dist')  # Vite build 输出在根目录 dist/
    if db_path is None:
        db_path = os.environ.get('DB_PATH') or os.path.join(base_dir, 'data', 'hardware.db')
    os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)

    app.config['SQLALCHEMY_DATABASE_URI'] = f'sqlite:///{db_path}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['APP_VERSION'] = APP_VERSION
    app.config['MAX_CONTENT_LENGTH'] = 10 * 1024 * 1024
    app.secret_key = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
    app.config['SESSION_COOKIE_HTTPONLY'] = True
    app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
    app.config['AUTH_PASSWORD'] = os.environ.get('AUTH_PASSWORD', '')

    raw_origins = os.environ.get('CORS_ORIGINS', '*').strip()
    if raw_origins == '*':
        cors_origins = '*'
        supports_creds = False
    else:
        cors_origins = [o.strip() for o in raw_origins.split(',') if o.strip()]
        supports_creds = True

    db.init_app(app)
    CORS(app, origins=cors_origins, supports_credentials=supports_creds)

    def _auth_enabled():
        return bool(app.config.get('AUTH_PASSWORD'))

    @app.errorhandler(413)
    def payload_too_large(_error):
        return jsonify({'error': 'Payload too large (max 10MB)'}), 413

    @app.before_request
    def enforce_auth():
        if request.method == 'OPTIONS':
            return None
        path = request.path
        if not path.startswith('/api/'):
            return None
        if path in AUTH_EXEMPT_PATHS:
            return None
        if _auth_enabled() and not session.get('authenticated'):
            return jsonify({'error': 'Authentication required'}), 401
        return None

    from routes.computers import computers_bp
    from routes.os_instances import os_instances_bp
    from routes.services import services_bp
    from routes.search import search_bp
    from routes.ip_groups import ip_groups_bp
    from routes.type_configs import type_configs_bp

    app.register_blueprint(computers_bp, url_prefix='/api')
    app.register_blueprint(os_instances_bp, url_prefix='/api')
    app.register_blueprint(services_bp, url_prefix='/api')
    app.register_blueprint(search_bp, url_prefix='/api')
    app.register_blueprint(ip_groups_bp, url_prefix='/api')
    app.register_blueprint(type_configs_bp, url_prefix='/api')

    @app.route('/api/version')
    def get_version():
        return jsonify({'version': APP_VERSION})

    @app.route('/api/health')
    def health_check():
        try:
            db.session.execute(db.text('SELECT 1'))
            return jsonify({'status': 'ok', 'db': 'connected'})
        except Exception as e:
            return jsonify({'status': 'error', 'db': 'disconnected', 'error': str(e)}), 500

    @app.route('/api/auth/status')
    def auth_status():
        enabled = _auth_enabled()
        authenticated = bool(session.get('authenticated')) if enabled else True
        return jsonify({'enabled': enabled, 'authenticated': authenticated})

    @app.route('/api/auth/login', methods=['POST'])
    def auth_login():
        expected = app.config.get('AUTH_PASSWORD', '')
        if not expected:
            return jsonify({'enabled': False, 'authenticated': True})
        data = request.get_json(silent=True) or {}
        password = data.get('password', '')
        if not isinstance(password, str) or not hmac.compare_digest(password, expected):
            return jsonify({'error': '密码错误'}), 401
        session['authenticated'] = True
        return jsonify({'enabled': True, 'authenticated': True})

    @app.route('/api/auth/logout', methods=['POST'])
    def auth_logout():
        session.clear()
        return jsonify({'enabled': _auth_enabled(), 'authenticated': not _auth_enabled()})

    @app.route('/')
    def index():
        return send_from_directory(frontend_dir, 'index.html')

    @app.route('/<path:path>')
    def static_files(path):
        if path == 'api' or path.startswith('api/'):
            return jsonify({'error': 'Not found'}), 404
        # Serve Vue static assets
        static_path = os.path.join(frontend_dir, path)
        if os.path.exists(static_path):
            return send_from_directory(frontend_dir, path)
        # Fallback to index.html for SPA routing
        return send_from_directory(frontend_dir, 'index.html')

    with app.app_context():
        db.create_all()
        run_migrations()
        seed_data_if_empty()

    return app


def run_migrations():
    """Run ordered, idempotent schema migrations tracked via AppMeta('schema_version')."""
    from models import AppMeta

    meta = db.session.get(AppMeta, 'schema_version')
    try:
        current_version = int(meta.value) if meta and meta.value is not None else 0
    except ValueError:
        current_version = 0

    inspector = inspect(db.engine)
    tables = set(inspector.get_table_names())
    latest_version = current_version

    for version, columns_spec in MIGRATIONS:
        if version <= current_version:
            continue
        for table_name, col_name, col_type in columns_spec:
            if table_name not in tables:
                continue
            existing_cols = {c['name'] for c in inspector.get_columns(table_name)}
            if col_name not in existing_cols:
                db.session.execute(db.text(f'ALTER TABLE {table_name} ADD COLUMN {col_name} {col_type}'))
                print(f'Migration v{version}: added {col_name} column to {table_name} table.')
        latest_version = version

    if meta is None:
        db.session.add(AppMeta(key='schema_version', value=str(latest_version)))
    elif latest_version != current_version:
        meta.value = str(latest_version)
    db.session.commit()


def seed_data_if_empty():
    """仅在首次初始化（尚未标记 seeded 且数据库为空）时加载示例数据"""
    from models import AppMeta, Computer, TypeConfig
    meta = db.session.get(AppMeta, 'example_data_seeded')
    if meta and meta.value == '1':
        return
    # 兼容已有老数据库：如果已经有数据则直接标记为已初始化，不重复灌入示例数据
    if Computer.query.first() is not None and TypeConfig.query.first() is not None:
        if meta is None:
            db.session.add(AppMeta(key='example_data_seeded', value='1'))
        else:
            meta.value = '1'
        db.session.commit()
        return
    from init_db import load_example_data
    load_example_data()
    meta = db.session.get(AppMeta, 'example_data_seeded')
    if meta is None:
        db.session.add(AppMeta(key='example_data_seeded', value='1'))
    else:
        meta.value = '1'
    db.session.commit()
    print('Example data loaded.')


if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)
