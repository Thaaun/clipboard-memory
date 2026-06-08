@echo off
chcp 65001 >nul
cd /d "%~dp0"
start "" pythonw -m src.main
echo 记忆板已在后台启动，请查看系统托盘图标（右下角任务栏)
timeout /t 3 >nul
