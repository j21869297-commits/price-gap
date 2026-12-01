@echo off
rem 資訊差 桌面 App：手動建置 release exe（需要 Rust + tauri-cli：cargo install tauri-cli）。
rem 產出：desktop\src-tauri\target\release\info-gap.exe
chcp 65001 >nul
setlocal
cd /d "%~dp0src-tauri"

where cargo >nul 2>&1 || (
  echo [info-gap] cargo not found. Install Rust: https://rustup.rs/
  pause
  exit /b 1
)

cargo tauri build
if errorlevel 1 (
  echo.
  echo [info-gap] build FAILED.
  pause
  exit /b 1
)

echo.
echo [info-gap] OK: %~dp0src-tauri\target\release\info-gap.exe
pause
