// 自訂整頁捲軸：隱藏原生捲軸（它的軌道是一條不透明的灰柱，蓋在深色區塊旁很突兀），
// 改成浮在內容上的細膠囊。滾輪、鍵盤、觸控板照舊走原生捲動；這條只是顯示＋可拖曳。
(function () {
  "use strict";
  const doc = document.documentElement;

  function init() {
    const rail = document.createElement("div");
    rail.className = "vscroll";
    rail.setAttribute("aria-hidden", "true");
    const thumb = document.createElement("div");
    thumb.className = "vscroll-thumb";
    rail.appendChild(thumb);
    document.body.appendChild(rail);
    doc.classList.add("has-vscroll");

    const darkEls = () => document.querySelectorAll(".dark");
    let hideTimer = 0;
    let drag = null;

    function layout() {
      const view = window.innerHeight;
      const full = doc.scrollHeight;
      const railRect = rail.getBoundingClientRect();
      const railH = railRect.height;
      if (full <= view + 1 || railH <= 0) { rail.classList.add("is-off"); return; }
      rail.classList.remove("is-off");
      const h = Math.max(36, Math.round(railH * view / full));
      const maxTop = railH - h;
      const top = Math.round(maxTop * (window.scrollY / (full - view)));
      thumb.style.height = h + "px";
      thumb.style.transform = "translateY(" + top + "px)";

      // 滑塊中心落在深色區塊上時換成淺色
      const mid = railRect.top + top + h / 2;
      let onDark = false;
      darkEls().forEach((el) => {
        const r = el.getBoundingClientRect();
        if (mid >= r.top && mid <= r.bottom) onDark = true;
      });
      rail.classList.toggle("on-dark", onDark);
    }

    // .vscroll 平時 pointer-events:none（不擋右緣內容），只有 .is-active 時能點；
    // 滑鼠還停在軌道上就不要收起，否則會在手底下消失。
    function hideLater() {
      clearTimeout(hideTimer);
      hideTimer = setTimeout(() => {
        if (drag || rail.matches(":hover")) hideLater();
        else rail.classList.remove("is-active");
      }, 1200);
    }
    function show() {
      rail.classList.add("is-active");
      if (!drag) hideLater();
      else clearTimeout(hideTimer);
    }

    window.addEventListener("scroll", () => { layout(); show(); }, { passive: true });
    window.addEventListener("resize", layout);
    new ResizeObserver(layout).observe(document.body);

    // 滑鼠靠近右緣時也顯示
    window.addEventListener("mousemove", (e) => {
      if (window.innerWidth - e.clientX < 28) show();
    }, { passive: true });

    thumb.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      thumb.setPointerCapture(e.pointerId);
      drag = { y: e.clientY, start: window.scrollY };
      rail.classList.add("is-active", "is-drag");
    });
    thumb.addEventListener("pointermove", (e) => {
      if (!drag) return;
      const railH = rail.getBoundingClientRect().height;
      const h = thumb.getBoundingClientRect().height;
      const range = doc.scrollHeight - window.innerHeight;
      const ratio = range / Math.max(1, railH - h);
      window.scrollTo({ top: drag.start + (e.clientY - drag.y) * ratio, behavior: "instant" });
    });
    const end = () => { drag = null; rail.classList.remove("is-drag"); show(); };
    thumb.addEventListener("pointerup", end);
    thumb.addEventListener("pointercancel", end);

    // 點軌道空白處：往該方向翻一頁
    rail.addEventListener("pointerdown", (e) => {
      if (e.target !== rail) return;
      const r = thumb.getBoundingClientRect();
      const dir = e.clientY < r.top ? -1 : 1;
      window.scrollBy({ top: dir * window.innerHeight * 0.9 });
    });

    layout();
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
