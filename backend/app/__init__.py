import os
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)

    # 数据库配置（SQLite，默认文件存在项目目录下；测试可通过环境变量指向内存库）
    app.config['SQLALCHEMY_DATABASE_URI'] = os.environ.get('HDM_DATABASE_URI', 'sqlite:///diet.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    # 中文直接返回给前端，避免被转成 \uXXXX
    app.config['JSON_AS_ASCII'] = False
    app.json.ensure_ascii = False

    db.init_app(app)

    # ==================== CORS ====================
    # 前端开发用 vite 代理，本来不需要跨域；但一旦直接用 IP/端口访问后端
    # （换机联调、手机测试、构建后本地打开）就会被浏览器拦。
    # 这里手写响应头，不额外引入 flask-cors 依赖。
    @app.after_request
    def add_cors_headers(response):
        origin = request.headers.get('Origin')
        if origin:
            response.headers['Access-Control-Allow-Origin'] = origin
            response.headers['Access-Control-Allow-Credentials'] = 'true'
        else:
            response.headers['Access-Control-Allow-Origin'] = '*'
        response.headers['Access-Control-Allow-Headers'] = 'Content-Type,Authorization'
        response.headers['Access-Control-Allow-Methods'] = 'GET,POST,PUT,DELETE,OPTIONS'
        response.headers['Access-Control-Max-Age'] = '86400'
        return response

    @app.before_request
    def handle_preflight():
        # 预检请求直接 204，允许头由下面的 after_request 统一补上
        if request.method == 'OPTIONS' and request.path.startswith('/api'):
            return ('', 204)

    # 全局异常处理
    from app.utils import APIException, APIResponse

    @app.errorhandler(APIException)
    def handle_api_exception(e):
        return APIResponse.error(e.message, e.code)

    @app.errorhandler(404)
    def handle_404(e):
        return APIResponse.error("接口不存在", 404)

    @app.errorhandler(500)
    def handle_500(e):
        return APIResponse.error("服务器内部错误", 500)

    # 注册路由
    from app.routes import main_bp
    app.register_blueprint(main_bp)

    # ==================== 生产发布：同一端口托管前端 ====================
    # npm run build 之后，后端直接把 frontend/dist 一起发出去：
    #   访问 http://127.0.0.1:5000 即是完整网页应用，不再需要 vite dev（5173）。
    # dist 不存在时（只跑后端、或开发模式）自动跳过，不影响原有开发流程。
    from pathlib import Path
    from flask import send_from_directory

    dist_dir = Path(app.root_path).parent.parent / "frontend" / "dist"
    if dist_dir.is_dir():

        @app.route("/")
        def index_page():
            return send_from_directory(dist_dir, "index.html")

        @app.route("/<path:filename>")
        def frontend_assets(filename):
            # /api 下的未知路径仍然走接口 404，不要被前端页面吞掉
            if filename.startswith("api/"):
                return APIResponse.error("接口不存在", 404)
            target = (dist_dir / filename).resolve()
            # 防止 ../ 越权读取 dist 之外的文件
            if dist_dir.resolve() in target.parents and target.is_file():
                return send_from_directory(dist_dir, filename)
            # 其余路径一律回 index.html（前端用 hash 路由，刷新任意页面都不会 404）
            return send_from_directory(dist_dir, "index.html")

    # 自动创建数据库表
    with app.app_context():
        db.create_all()
        # SQLite 不会因为 create_all() 给已存在的 foods 表补列，
        # 这里做一次轻量幂等迁移，避免同学本机旧库缺 fiber 等字段。
        from sqlalchemy import inspect, text

        inspector = inspect(db.engine)
        existing_tables = inspector.get_table_names()
        if 'foods' in existing_tables:
            existing_columns = {col['name'] for col in inspector.get_columns('foods')}
            missing_columns = {
                'fiber': 'REAL DEFAULT 0',
                'vitamin_c': 'REAL DEFAULT 0',
                'calcium': 'REAL DEFAULT 0',
                'iron': 'REAL DEFAULT 0',
                'category': "VARCHAR(30) DEFAULT '其他'",
                'is_custom': 'BOOLEAN DEFAULT 0',
                'creator_id': 'INTEGER'
            }
            with db.engine.begin() as conn:
                for column, ddl in missing_columns.items():
                    if column not in existing_columns:
                        conn.execute(text(f'ALTER TABLE foods ADD COLUMN {column} {ddl}'))

        # 自动补齐常见食物及营养数据；脚本按名称幂等执行，不会重复插入。
        from seed_foods import seed_food_data
        seed_food_data()

    return app
