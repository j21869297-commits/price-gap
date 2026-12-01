@echo off
rem 資訊差：跑一次價格 pipeline（匯率、人工價格表、台灣油價、稅率表），輸出 data\prices.json。
rem 手動按才跑，不排程。人工價格請改 prices\manual-prices.csv（每月更新一次）。
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "VPY=%~dp0.venv\Scripts\python.exe"

if exist "%VPY%" goto :run

rem --- 第一次執行：找 Python（要 3.11 以上）並建立 .venv ---
set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY where python >nul 2>&1 && set "PY=python"
if not defined PY (
  echo 找不到 Python。請先安裝 Python 3.11 以上（https://www.python.org/）。
  set "RC=1"
  goto :end
)
%PY% -c "import sys; sys.exit(0 if sys.version_info >= (3, 11) else 1)"
if errorlevel 1 (
  echo Python 版本太舊，需要 3.11 以上。
  set "RC=1"
  goto :end
)
echo 第一次執行：建立 .venv ...
%PY% -m venv .venv
if errorlevel 1 (
  echo 建立 .venv 失敗。
  set "RC=1"
  goto :end
)

:run
rem 價格 pipeline 只用 Python 標準庫，不需要另外安裝套件。
"%VPY%" -m pipeline.prices %*
set "RC=%ERRORLEVEL%"

:end
echo.
if not defined NOPAUSE pause
exit /b %RC%
