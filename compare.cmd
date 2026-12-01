@echo off
rem 資訊差：把三地報導的同一事件配對起來，比較標題差異（僅依標題），匯出 data\export.json。
rem 會呼叫本機 claude CLI（用你登入的 Claude Code，不接付費 API key）。手動按才跑，不排程。
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "VPY=%~dp0.venv\Scripts\python.exe"

if not exist "%VPY%" (
  echo 還沒有 .venv。請先執行一次 run.cmd 抓資料（它會建立 .venv）。
  set "RC=1"
  goto :end
)
where claude >nul 2>&1
if errorlevel 1 (
  echo 找不到 claude CLI。請先安裝並登入 Claude Code。
  set "RC=1"
  goto :end
)

"%VPY%" -m pipeline.compare %*
set "RC=%ERRORLEVEL%"

:end
echo.
if not defined NOPAUSE pause
exit /b %RC%
