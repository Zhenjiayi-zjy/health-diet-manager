@echo off
chcp 936 >nul
setlocal
cd /d "%~dp0\frontend"
title 重新构建前端

echo ==================================================
echo    重新构建前端（改过 .vue / .js 之后执行）
echo ==================================================
echo.

call npm run build
if errorlevel 1 (
  echo.
  echo [错误] 构建失败，请把上面的报错发给我
  pause
  exit /b 1
)

echo.
echo 构建完成，产物已更新到 frontend\dist
echo 如果服务正在运行，关掉“健康饮食管理系统-服务”窗口后重新双击 start-web.bat 即可生效
pause
