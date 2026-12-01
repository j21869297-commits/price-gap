fn main() {
    // 只把自己寫的 load_data 開給前端（產生 allow-load-data 權限，capabilities 裡只列這一個）。
    tauri_build::try_build(
        tauri_build::Attributes::new()
            .app_manifest(tauri_build::AppManifest::new().commands(&["load_data"])),
    )
    .expect("failed to run tauri-build");
}
