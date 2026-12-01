/* 資訊差 桌面 App 的自訂標題列。
   只在 Tauri 裡啟用（window.__TAURI__ 存在時）；瀏覽器版直接跳過，標題列保持 display:none。
   在 <head> 同步載入，讓 html.is-tauri 在第一次繪製前就加上，避免版面跳動。 */
"use strict";
(function () {
  const T = window.__TAURI__;
  if (!T || !T.window) return;
  document.documentElement.classList.add("is-tauri");

  // 原文連結（target=_blank）在 WebView 裡不會開新視窗；改成一般導覽，
  // 由 Rust 端的 external-links 外掛攔下、交給系統瀏覽器開，儀表板留在原處。
  document.addEventListener("click", (e) => {
    const a = e.target.closest && e.target.closest("a[href]");
    if (!a || !/^https?:\/\//i.test(a.getAttribute("href"))) return;
    e.preventDefault();
    window.location.href = a.href;
  }, true);

  document.addEventListener("DOMContentLoaded", () => {
    const win = T.window.getCurrentWindow();
    const maxBtn = document.getElementById("tb-max");
    if (!maxBtn) return;
    document.getElementById("tb-min").addEventListener("click", () => win.minimize());
    maxBtn.addEventListener("click", () => win.toggleMaximize());
    document.getElementById("tb-close").addEventListener("click", () => win.close());

    // 最大化時圖示改成「還原」
    async function syncMaxButton() {
      let maximized = false;
      try { maximized = await win.isMaximized(); } catch (_) { /* 權限或視窗狀態讀不到時維持預設 */ }
      const label = maximized ? "還原" : "最大化";
      maxBtn.setAttribute("aria-label", label);
      maxBtn.title = label;
      maxBtn.querySelector("use").setAttribute("href", maximized ? "#i-win-restore" : "#i-win-max");
    }
    window.addEventListener("resize", syncMaxButton);
    syncMaxButton();
  });
})();
