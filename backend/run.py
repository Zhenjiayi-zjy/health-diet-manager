"""后端服务启动入口。

开发：python run.py            -> http://127.0.0.1:5000/api/health（debug + 热重载）
发布：set HDM_DEBUG=0 & python run.py
      前端已构建（frontend/dist 存在）时，5000 端口同时托管网页，
      直接访问 http://127.0.0.1:5000 就是完整应用，不需要再开 vite。

可用环境变量：
  HDM_HOST   监听地址，默认 0.0.0.0（同局域网其他设备可访问）
  HDM_PORT   端口，默认 5000
  HDM_DEBUG  1=开发调试（自动重载），0=发布模式
"""
import os

from app import create_app

app = create_app()

if __name__ == '__main__':
    host = os.environ.get('HDM_HOST', '0.0.0.0')
    port = int(os.environ.get('HDM_PORT', '5000'))
    debug = os.environ.get('HDM_DEBUG', '1') == '1'
    app.run(debug=debug, host=host, port=port, use_reloader=debug)
