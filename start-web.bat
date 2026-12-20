@echo off
chcp 936 >nul
setlocal
cd /d "%~dp0"
title 健康饮食管理系统

echo ==================================================
echo    健康饮食管理系统 - 网页应用
echo ==================================================
echo.

rem ---------- 1. 已经在运行就直接开浏览器 ----------
netstat -ano | findstr ":5000" | findstr "LISTENING" >nul 2>nul
if not errorlevel 1 (
  echo [提示] 服务已在运行，直接打开网页...
  start "" http://127.0.0.1:5000
  echo.
  echo 网址：http://127.0.0.1:5000
  timeout /t 3 >nul
  exit /b 0
)

rem ---------- 2. 前端构建产物 ----------
if not exist "frontend\dist\index.html" (
  echo [1/2] 首次启动，正在构建前端（约 1 分钟，只需一次）...
  pushd frontend
  call npm run build
  popd
  if not exist "frontend\dist\index.html" (
    echo.
    echo [错误] 前端构建失败，请确认已安装 Node.js（在命令行输入 node -v 能出版本号）
    pause
    exit /b 1
  )
) else (
  echo [1/2] 前端构建产物已就绪
)

rem ---------- 3. 找 Python ----------
set "PY="
if exist "%USERPROFILE%\anaconda3\python.exe" set "PY=%USERPROFILE%\anaconda3\python.exe"
if not defined PY if exist "%LOCALAPPDATA%\miniconda3\python.exe" set "PY=%LOCALAPPDATA%\miniconda3\python.exe"
if not defined PY if exist "%ProgramData%\anaconda3\python.exe" set "PY=%ProgramData%\anaconda3\python.exe"
if not defined PY (
  for /f "delims=" %%P in ('where python 2^>nul') do if not defined PY set "PY=%%P"
)
if not defined PY (
  for %%V in (313 312 311 310 39 38) do if not defined PY if exist "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe" set "PY=%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
)
if not defined PY (
  echo [错误] 找不到 python，请安装 Python 3（或用 Anaconda）
  pause
  exit /b 1
)

"%PY%" -c "import flask" >nul 2>nul
if errorlevel 1 (
  echo [错误] 当前 Python 缺少 flask 依赖，请先执行：
  echo        %PY% -m pip install flask flask-sqlalchemy
  pause
  exit /b 1
)

rem ---------- 4. 启动服务 ----------
echo [2/2] 正在启动服务...
set HDM_DEBUG=0
set HDM_HOST=0.0.0.0
set HDM_PORT=5000
pushd backend
start "健康饮食管理系统-服务" /min "%PY%" run.py
popd
timeout /t 4 >nul
start "" http://127.0.0.1:5000

echo.
echo ==================================================
echo    网站已启动：http://127.0.0.1:5000
echo    局域网/手机访问：http://本机IP:5000
echo    停止网站：关闭标题为“健康饮食管理系统-服务”的窗口
echo ==================================================
echo.
pause
