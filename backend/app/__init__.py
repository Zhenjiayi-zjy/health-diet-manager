from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

def create_app():
    app = Flask(__name__)

    # 数据库配置（SQLite，文件存在项目目录下）
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///diet.db'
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

    # 自动创建数据库表
    with app.app_context():
        db.create_all()

    return app
