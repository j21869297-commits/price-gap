// 資訊差 桌面殼：畫面直接用 web/ 的靜態檔（編譯時嵌入），資料由 load_data 提供。
// 前端不能傳路徑進來；讀哪個檔寫死在這裡。
#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use std::fs;
use std::io::ErrorKind;
use std::path::{Path, PathBuf};

use serde_json::Value;

/// 找不到 data/prices.json 時用的示範資料（編譯時從 web/mock-data.json 嵌入）。
const MOCK_DATA: &str = include_str!("../../../web/mock-data.json");

/// 價格資料檔（pipeline 的 prices.cmd 產生）。
const DATA_FILE: &str = "prices.json";

/// 資料檔的大小上限，避免誤讀到超大檔案。
const MAX_EXPORT_BYTES: u64 = 20 * 1024 * 1024;

/// 從 exe 所在位置往上找 app 根目錄（同時有 pipeline/__init__.py 和 web/index.html 的資料夾）。
/// 不寫死磁碟代號；exe 被搬到 app 資料夾外時找不到，就只用示範資料。
fn project_root() -> Option<PathBuf> {
    let exe = std::env::current_exe().ok()?;
    exe.ancestors()
        .skip(1)
        .find(|dir| dir.join("pipeline").join("__init__.py").is_file() && dir.join("web").join("index.html").is_file())
        .map(Path::to_path_buf)
}

fn read_export(path: &Path) -> Result<Option<Value>, String> {
    let meta = match fs::metadata(path) {
        Ok(meta) => meta,
        Err(e) if e.kind() == ErrorKind::NotFound => return Ok(None),
        Err(e) => return Err(format!("讀不到 data/{DATA_FILE}：{e}")),
    };
    if !meta.is_file() {
        return Err(format!("data/{DATA_FILE} 不是一般檔案"));
    }
    if meta.len() > MAX_EXPORT_BYTES {
        return Err(format!("data/{DATA_FILE} 太大（{} bytes，上限 {MAX_EXPORT_BYTES}）", meta.len()));
    }
    let text = fs::read_to_string(path).map_err(|e| format!("讀不到 data/{DATA_FILE}：{e}"))?;
    let value = serde_json::from_str(text.trim_start_matches('\u{feff}'))
        .map_err(|e| format!("data/{DATA_FILE} 不是有效的 JSON：{e}"))?;
    Ok(Some(value))
}

/// 回傳儀表板資料：有 data/prices.json 就用它，沒有就回傳 web/mock-data.json。
#[tauri::command]
async fn load_data() -> Result<Value, String> {
    if let Some(root) = project_root() {
        if let Some(value) = read_export(&root.join("data").join(DATA_FILE))? {
            return Ok(value);
        }
    }
    serde_json::from_str(MOCK_DATA).map_err(|e| format!("內建示範資料壞了：{e}"))
}

/// App 自己的頁面（Windows 上 Tauri 用 http://tauri.localhost 提供嵌入的 web/）。
fn is_app_host(url: &tauri::Url) -> bool {
    matches!(url.scheme(), "http" | "https" | "tauri")
        && matches!(url.host_str(), Some("tauri.localhost") | Some("ipc.localhost") | Some("localhost"))
        && (url.host_str() != Some("localhost") || cfg!(debug_assertions)) // localhost 只給開發模式
}

/// 外部網址交給系統預設瀏覽器開，不讓它取代儀表板。只收 http(s)，參數直接傳、不經過 shell。
fn open_in_system_browser(url: &tauri::Url) {
    if !matches!(url.scheme(), "http" | "https") {
        return;
    }
    #[cfg(target_os = "windows")]
    let rundll = std::env::var_os("SystemRoot")
        .map(|root| PathBuf::from(root).join("System32").join("rundll32.exe"))
        .unwrap_or_else(|| PathBuf::from(r"C:\Windows\System32\rundll32.exe"));
    let _ = std::process::Command::new(rundll)
        .args(["url.dll,FileProtocolHandler", url.as_str()])
        .spawn();
}

fn main() {
    // 原文連結（http/https 外站）一律攔下來改用系統瀏覽器開；App 內頁照常導覽。
    let external_links = tauri::plugin::Builder::<tauri::Wry>::new("external-links")
        .on_navigation(|_webview, url| {
            // App 自己的頁面放行；外站 http(s) 交給系統瀏覽器；其他協定（file: 等）一律擋下。
            if is_app_host(url) || url.scheme() == "about" {
                return true;
            }
            open_in_system_browser(url);
            false
        })
        .build();

    tauri::Builder::default()
        .plugin(external_links)
        .invoke_handler(tauri::generate_handler![load_data])
        .run(tauri::generate_context!())
        .expect("無法啟動資訊差視窗");
}
