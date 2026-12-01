@echo off
rem 資訊差：在本機啟動儀表板（只綁 127.0.0.1，port 8841），並用預設瀏覽器打開。
rem 關掉這個視窗就會停止伺服器。
chcp 65001 >nul
setlocal
set "PORT=8841"
set "WEB=%~dp0web"

set "PY="
where py >nul 2>&1 && set "PY=py -3"
if not defined PY where python >nul 2>&1 && set "PY=python"
if not defined PY (
  echo 找不到 Python。請先安裝 Python 3（https://www.python.org/）。
  pause
  exit /b 1
)

echo 資訊差儀表板：http://127.0.0.1:%PORT%/
echo 關掉這個視窗即可停止。
rem 延遲約 1 秒再開瀏覽器，讓伺服器先起來
start "" /b cmd /c "timeout /t 1 /nobreak >nul & start "" http://127.0.0.1:%PORT%/"
%PY% -m http.server %PORT% --bind 127.0.0.1 --directory "%WEB%"
if errorlevel 1 (
  echo.
  echo 伺服器沒有啟動成功：可能 port %PORT% 已被佔用（也許已經開過一次），或 Python 沒有安裝好。
  pause
)
