@echo off
rem 資訊差：抓一次三地 RSS，存進 data\info-gap.sqlite。手動按才跑，不排程。
chcp 65001 >nul
setlocal
cd /d "%~dp0"
set "PYTHONUTF8=1"
set "VPY=%~dp0.venv\Scripts\python.exe"

if exist "%VPY%" goto :check_deps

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
if errorlevel 1 goto :fail

:check_deps
"%VPY%" -c "import feedparser" >nul 2>&1
if not errorlevel 1 goto :run
echo 安裝套件（requirements.txt）...
"%VPY%" -m pip install -q -r requirements.txt
if errorlevel 1 goto :fail

:run
"%VPY%" -m pipeline.fetch %*
set "RC=%ERRORLEVEL%"
rem 抓完可以選擇接著配對比較（只在沒帶參數、而且抓取成功時問；20 秒沒選就跳過）
if not "%~1"=="" goto :end
if not "%RC%"=="0" goto :end
echo.
choice /c YN /t 20 /d N /m "要接著配對比較嗎（會呼叫本機 claude）？"
if errorlevel 2 goto :end
set "NOPAUSE=1"
call "%~dp0compare.cmd"
set "RC=%ERRORLEVEL%"
set "NOPAUSE="
goto :end

:fail
echo 建立 .venv 或安裝套件失敗。
set "RC=1"

:end
echo.
pause
exit /b %RC%
