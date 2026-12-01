/* 資訊差 價格差異儀表板 — 讀資料檔並畫出頁面。
   瀏覽器版讀 mock-data.json（示範用假資料）。
   桌面 App（desktop/）由 Rust 的 load_data 回傳資料；回傳的資料沒有價格區塊（例如舊的新聞 export.json）時，
   改讀同一包裡的 mock-data.json 顯示示範價格，不報錯。
   所有資料文字一律用 textContent 放進頁面，不用 innerHTML；連結只接受 http:／https:。 */
"use strict";

const DEMO_URL = "mock-data.json";
const SVG_NS = "http://www.w3.org/2000/svg";
const ARB_MIN_GAP = 30;   // 價差 ≥ 30% 才列進套利機會
const ARB_MAX = 4;

/* ---------- 小工具 ---------- */
function el(tag, attrs, ...children) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v == null || v === false) continue;
    if (k === "class") node.className = v;
    else if (k === "style") node.style.cssText = v;
    else node.setAttribute(k, v === true ? "" : v);
  }
  for (const c of children.flat()) {
    if (c == null || c === false) continue;
    node.append(c instanceof Node ? c : document.createTextNode(String(c)));
  }
  return node;
}
function svg(tag, attrs) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) node.setAttribute(k, v);
  return node;
}
function icon(name, cls = "icon") {
  const s = svg("svg", { class: cls, "aria-hidden": "true" });
  s.append(svg("use", { href: "#i-" + name }));
  return s;
}
function setText(id, text) {
  const node = document.getElementById(id);
  if (node) node.textContent = text;
}
const arr = v => (Array.isArray(v) ? v : []);
const isNum = v => typeof v === "number" && Number.isFinite(v);

/* 只接受 http:／https:；「#」或其他協定回傳 null（示範資料的 # 不做成連結，避免點了跳回頁首） */
function safeHref(url) {
  if (typeof url !== "string") return null;
  try {
    const u = new URL(url.trim());
    return u.protocol === "http:" || u.protocol === "https:" ? u.href : null;
  } catch (_) {
    return null;
  }
}

/* 地區記號：日本＝圓、中國＝方、台灣＝三角，顏色以外再用形狀區分 */
function marker(regionId) {
  const s = svg("svg", { class: "marker", viewBox: "0 0 16 16", "aria-hidden": "true" });
  if (regionId === "jp") s.append(svg("circle", { cx: 8, cy: 8, r: 7 }));
  else if (regionId === "cn") s.append(svg("rect", { x: 1.5, y: 1.5, width: 13, height: 13, rx: 1.5 }));
  else s.append(svg("path", { d: "M8 1.2 15 14.5H1z" }));
  return s;
}
const regionColor = id => `var(--${id})`;

/* 每一塊各自防錯：失敗只在那一塊顯示錯誤，不讓整頁中斷 */
function guard(name, hostSel, fn) {
  try {
    fn();
  } catch (err) {
    console.error("[" + name + "]", err);
    const host = document.querySelector(hostSel);
    if (!host) return;
    host.querySelector(":scope > .block-error")?.remove();
    host.prepend(el("p", { class: "block-error", role: "alert" },
      el("strong", null, "「" + name + "」這一塊畫不出來。"),
      " 其他區塊不受影響。錯誤：" + (err && err.message ? err.message : String(err))));
  }
}

function tag(text, kind) {
  return el("span", { class: "tag" + (kind ? " tag-" + kind : "") }, text);
}

/* ---------- 貨幣與數字 ---------- */
const CUR = {
  JPY: { sym: "JP¥", name: "日圓" },
  CNY: { sym: "CN¥", name: "人民幣" },
  TWD: { sym: "NT$", name: "台幣" }
};
const curSym = c => (CUR[c] ? CUR[c].sym : c + " ");
function fmtNum(v, maxFrac) {
  const frac = maxFrac != null ? maxFrac : (Math.abs(v) < 100 ? 1 : 0);
  return new Intl.NumberFormat("zh-TW", { maximumFractionDigits: frac }).format(v);
}
const fmtMoney = (v, cur, maxFrac) => curSym(cur) + fmtNum(v, maxFrac);
const fmtPct = v => fmtNum(v, 1) + "%";
const TAX_TEXT = { included: "含稅", excluded: "未稅", na: "稅：不適用" };

/* ---------- 資料整理 ---------- */
const hasPrices = d => !!(d && typeof d === "object" && Array.isArray(d.items) && d.fx && d.fx.toTWD);
const isReal = d => !!(d && d.meta && d.meta.isDemo === false);

const state = { data: null, base: "TWD", category: "all", sortDir: "desc" };

/* 金額換成目前的基準貨幣；匯率缺就回傳 null */
function convert(amount, cur) {
  const r = state.data.fx.toTWD;
  if (!isNum(amount) || !isNum(r[cur]) || !isNum(r[state.base]) || r[state.base] === 0) return null;
  return (amount * r[cur]) / r[state.base];
}

/* 每個品項算出：各地換算價、最低／最高地區、價差 %（至少要兩地有價格） */
function analyse(item) {
  const regions = arr(state.data.regions).map(r => r.id);
  const quotes = [];
  for (const id of regions) {
    const p = item.prices && item.prices[id];
    if (!p || !isNum(p.amount)) continue;
    const conv = convert(p.amount, p.currency);
    if (conv == null) continue;
    quotes.push({ region: id, price: p, conv });
  }
  if (quotes.length < 2) return { item, quotes, gap: null, min: null, max: null };
  const sorted = [...quotes].sort((a, b) => a.conv - b.conv);
  const min = sorted[0], max = sorted[sorted.length - 1];
  const taxes = new Set(quotes.map(q => q.price.tax).filter(t => t === "included" || t === "excluded"));
  return { item, quotes, min, max, gap: ((max.conv - min.conv) / min.conv) * 100, mixedTax: taxes.size > 1 };
}

function regionById(id) {
  return arr(state.data.regions).find(r => r.id === id) || { id, name: String(id).toUpperCase(), code: String(id).toUpperCase() };
}
function categoryName(id) {
  const c = arr(state.data.categories).find(x => x.id === id);
  return c ? c.name : id;
}

/* ================================================================
   上方：平均價差、匯率卡、注意事項
   ================================================================ */
function renderSummary(rows) {
  const d = state.data, m = d.meta || {};
  setText("period", "資料時間 " + (m.updated || "未標示") + "・匯率 " + (d.fx.label || d.fx.date || "未標示"));
  // 平均價差只算買得到、帶得走的商品；tradable:false 的類別（稅、房租、油價、外食…）不列入
  const gapRows = rows.filter(r => isTradable(r.item) && isNum(r.gap));
  const gaps = gapRows.map(r => r.gap);
  const catNames = [...new Set(gapRows.map(r => (arr(d.categories).find(c => c.id === r.item.category) || {}).name).filter(Boolean))];
  setText("avg-label", catNames.length ? `平均價差（只算帶得走的商品：${catNames.join("、")}）` : "平均價差");
  const avg = gaps.length ? gaps.reduce((s, v) => s + v, 0) / gaps.length : null;
  document.getElementById("avg-gap").replaceChildren(avg == null ? "—" : fmtNum(avg, 1), el("small", null, "%"));
  setText("item-count", `追蹤 ${rows.length} 個品項・${arr(d.categories).length} 類`);
  setText("cadence", m.cadence || "手動執行時更新");

  const notices = arr(m.notices).filter(n => typeof n === "string" && n.trim());
  document.getElementById("notices").replaceChildren(
    el("div", { class: "notices-head" }, icon("info"), el("h2", { class: "notices-title" }, "閱讀前請注意"),
      isReal(d) ? null : tag("示範用假資料", "basis")),
    el("ul", null, notices.map(n => el("li", null, n))));
}

function renderFx() {
  const d = state.data, fx = d.fx, base = state.base;
  const src = safeHref(fx.url);
  document.getElementById("fx-note").replaceChildren(
    "取 ", fx.label || fx.date || "某日", " 的匯率・來源：",
    src ? el("a", { href: src, target: "_blank", rel: "noopener noreferrer" }, fx.source || "未標示") : (fx.source || "未標示"));
  document.getElementById("fx-grid").replaceChildren(...arr(d.regions).map(r => {
    const cur = r.currency;
    const isBase = cur === base;
    const rate = convert(1, cur);
    return el("div", { class: "fx-card" + (isBase ? " is-base" : ""), style: `--rc:${regionColor(r.id)}` },
      el("div", { class: "fx-label" }, marker(r.id), el("span", null, r.name + "・" + (CUR[cur] ? CUR[cur].name : cur)), el("span", { class: "fx-code" }, cur)),
      isBase
        ? el("div", { class: "fx-value" }, "基準貨幣")
        : el("div", { class: "fx-value" },
          el("span", { class: "fx-unit" }, "1 " + curSym(cur) + " ＝"),
          rate == null ? "—" : fmtMoney(rate, base, rate < 1 ? 4 : 2)));
  }));
}

/* ================================================================
   類別卡片：品項數＋三地最便宜分布
   ================================================================ */
function distribution(rows) {
  const counts = Object.fromEntries(arr(state.data.regions).map(r => [r.id, 0]));
  for (const r of rows) if (r.min && r.min.region in counts) counts[r.min.region]++;
  return counts;
}

function distList(rows) {
  const counts = distribution(rows);
  const total = Math.max(1, rows.filter(r => r.min).length);
  return el("ul", { class: "dist", "aria-label": "最便宜的地區分布" },
    arr(state.data.regions).map(r => el("li", { class: "rg-" + r.id },
      marker(r.id),
      el("span", { class: "dist-name" }, r.name),
      el("span", { class: "dist-bar", "aria-hidden": "true" }, el("i", { style: `width:${(counts[r.id] / total) * 100}%` })),
      el("b", { class: "dist-num" }, counts[r.id]),
      el("span", { class: "sr-only" }, " 項最便宜"))));
}

function renderCards(rows) {
  const cats = [{ id: "all", name: "全部類別", icon: "grid" }, ...arr(state.data.categories)];
  document.getElementById("cards").replaceChildren(...cats.map((c, i) => {
    const mine = c.id === "all" ? rows : rows.filter(r => r.item.category === c.id);
    const titleId = "card-" + c.id;
    return el("article", { class: "card" + (c.id === "all" ? " featured" : ""), style: `--i:${i + 1}`, "aria-labelledby": titleId },
      el("div", { class: "card-top" },
        el("span", { class: "card-icon" }, icon(c.icon || "grid")),
        el("button", { type: "button", class: "card-go", "data-cat": c.id, "aria-label": `在價差排行只看「${c.name}」` }, icon("arrow"))),
      el("div", null,
        el("h3", { class: "card-title", id: titleId }, c.name),
        el("p", { class: "card-note" }, el("b", { class: "card-count" }, mine.length), " 個品項・最便宜的是：")),
      distList(mine));
  }));
}

/* ================================================================
   價差排行表
   ================================================================ */
function renderFilter() {
  const cats = [{ id: "all", name: "全部" }, ...arr(state.data.categories)];
  document.getElementById("cat-filter").replaceChildren(...cats.map(c =>
    el("button", { type: "button", "data-cat": c.id, "aria-pressed": String(c.id === state.category) }, c.name)));
}

function renderHead() {
  const regions = arr(state.data.regions);
  const desc = state.sortDir === "desc";
  // 排序按鈕放在表格上方的工具列（窄畫面表頭會藏起來，按鈕仍看得到）
  const btn = document.getElementById("sort-btn");
  btn.querySelector(".sort-dir").textContent = desc ? "由大到小" : "由小到大";
  document.getElementById("price-head").replaceChildren(el("tr", null,
    el("th", { scope: "col", class: "col-item" }, "品項・規格"),
    regions.map(r => el("th", { scope: "col", class: "col-price", style: `--rc:${regionColor(r.id)}` },
      el("span", { class: "th-region" }, marker(r.id), r.name, el("span", { class: "th-cur" }, curSym(r.currency).trim())))),
    el("th", { scope: "col", class: "col-min" }, "最便宜"),
    el("th", { scope: "col", class: "col-gap", "aria-sort": desc ? "descending" : "ascending" }, "價差")));
}

function priceCell(row, region) {
  const q = row.quotes.find(x => x.region === region.id);
  const label = region.name;
  if (!q) {
    return el("td", { class: "col-price is-missing", "data-label": label },
      el("span", { class: "cell-region" }, marker(region.id), label),
      el("span", { class: "price-none" }, "無同款價格"));
  }
  const p = q.price;
  const isMin = row.min && row.min.region === region.id;
  const href = safeHref(p.url);
  const srcName = p.source || "來源未標示";
  return el("td", { class: "col-price" + (isMin ? " is-min" : ""), "data-label": label, style: `--rc:${regionColor(region.id)}` },
    el("span", { class: "cell-region" }, marker(region.id), label),
    el("span", { class: "price-orig" }, fmtMoney(p.amount, p.currency, 2),
      isMin ? el("span", { class: "min-flag" }, "最低") : null),
    p.currency !== state.base ? el("span", { class: "price-conv" }, "≈ " + fmtMoney(q.conv, state.base)) : null,
    el("span", { class: "price-meta" },
      tag(TAX_TEXT[p.tax] || "稅：未標示", p.tax === "excluded" ? "warn" : null),
      p.verified === false ? tag("未經一手確認", "warn") : null,
      href
        ? el("a", { href, target: "_blank", rel: "noopener noreferrer" }, srcName, el("span", { class: "sr-only" }, "（另開視窗）"))
        : el("span", { class: "src-name" }, srcName),
      p.date ? el("time", { datetime: p.date }, p.date) : el("span", null, "日期未標示")));
}

function renderTable(rows) {
  const regions = arr(state.data.regions);
  const shown = rows
    .filter(r => state.category === "all" || r.item.category === state.category)
    .sort((a, b) => {
      if (a.gap == null) return 1;
      if (b.gap == null) return -1;
      return state.sortDir === "desc" ? b.gap - a.gap : a.gap - b.gap;
    });
  const baseName = CUR[state.base] ? CUR[state.base].name : state.base;
  setText("ranking-note", `原幣價格下方的「≈」是換算成${baseName}的價格（匯率 ${state.data.fx.label || state.data.fx.date}）。最便宜的格子標「最低」。`);
  setText("price-caption", `三地價格比較，${state.category === "all" ? "全部類別" : categoryName(state.category)}，依價差${state.sortDir === "desc" ? "由大到小" : "由小到大"}排列${isReal(state.data) ? "" : "（示範用假資料）"}`);
  setText("rank-count", shown.length ? `共 ${shown.length} 個品項` + (isReal(state.data) ? "" : "・示範用假資料") : "這個類別還沒有品項。");
  renderHead();
  document.getElementById("price-body").replaceChildren(...shown.map(row => {
    const it = row.item;
    const minR = row.min ? regionById(row.min.region) : null;
    return el("tr", null,
      el("th", { scope: "row", class: "col-item" },
        el("span", { class: "item-cat" }, categoryName(it.category)),
        el("span", { class: "item-name" }, it.name || "（未命名品項）"),
        it.spec ? el("span", { class: "item-spec" }, it.spec) : null,
        row.mixedTax ? el("span", { class: "item-warn" }, "含稅與未稅混合，價差僅供參考") : null),
      regions.map(r => priceCell(row, r)),
      el("td", { class: "col-min", "data-label": "最便宜" },
        minR ? el("span", { class: "min-region", style: `--rc:${regionColor(minR.id)}` }, marker(minR.id), minR.name) : "—"),
      el("td", { class: "col-gap", "data-label": "價差" },
        row.gap == null ? "—" : el("span", { class: "gap-num" }, fmtPct(row.gap))));
  }));
}

/* ================================================================
   套利機會（深色帶）
   ================================================================ */
const TINTS = ["slate", "olive", "peach"];

/* 房租、稅額這類不能買了帶走的類別（categories[].tradable === false）不列進套利機會 */
function isTradable(item) {
  const c = arr(state.data.categories).find(x => x.id === item.category);
  return !(c && c.tradable === false);
}

function taxLine(r) {
  const kinds = new Set([r.min.price.tax, r.max.price.tax]);
  if (r.mixedTax) return "含稅與未稅混合，實際價差會不同";
  if (kinds.size === 1 && kinds.has("included")) return "兩邊都是含稅價";
  if (kinds.size === 1 && kinds.has("excluded")) return "兩邊都是未稅價，結帳時還要加稅";
  return "有價格沒標示稅別或不適用，請自行確認";
}

function renderArb(rows) {
  const picks = rows.filter(r => isNum(r.gap) && r.gap >= ARB_MIN_GAP && isTradable(r.item))
    .sort((a, b) => b.gap - a.gap).slice(0, ARB_MAX);
  const excluded = arr(state.data.categories).filter(c => c.tradable === false).map(c => c.name);
  setText("arb-count", picks.length + " 項");
  setText("arb-note", `價差 ${ARB_MIN_GAP}% 以上、價差最大的 ${ARB_MAX} 項`
    + (excluded.length ? `（不含${excluded.join("、")}這類帶不走的項目）` : "")
    + "。只看標價，運費、關稅、保固都還沒算；全部需要人工查證。");
  const row = document.getElementById("opp-row");
  if (!picks.length) {
    row.replaceChildren(el("p", { class: "empty-state on-dark" }, "目前沒有價差超過 " + ARB_MIN_GAP + "% 的品項。"));
    return;
  }
  row.replaceChildren(...picks.map((r, i) => {
    const lo = regionById(r.min.region), hi = regionById(r.max.region);
    const notes = r.item.notes || {};
    return el("article", { class: "opp " + TINTS[i % TINTS.length], style: `--i:${i + 1}` },
      el("div", { class: "opp-top" },
        el("span", { class: "opp-cat" }, categoryName(r.item.category)),
        el("span", { class: "verify" }, "需人工查證")),
      el("h3", { class: "opp-title" }, r.item.name),
      el("div", { class: "opp-flow" },
        el("span", { style: `--rc:var(--${lo.id}-d)` }, marker(lo.id), "最便宜：" + lo.name + " ",
          el("b", null, fmtMoney(r.min.price.amount, r.min.price.currency, 2))),
        el("span", { style: `--rc:var(--${hi.id}-d)` }, marker(hi.id), "最貴：" + hi.name + " ",
          el("b", null, fmtMoney(r.max.price.amount, r.max.price.currency, 2)))),
      el("dl", { class: "opp-nums" },
        el("div", null, el("dt", null, "價差"), el("dd", null, fmtNum(r.gap, 1), el("small", null, "%"))),
        el("div", null, el("dt", null, "差額（換算）"), el("dd", { class: "opp-diff" }, fmtMoney(r.max.conv - r.min.conv, state.base)))),
      el("dl", { class: "opp-checks" },
        el("div", null, el("dt", null, "稅"), el("dd", null, taxLine(r))),
        el("div", null, el("dt", null, "運費"), el("dd", null, notes.shipping || "未估算，跨境要另加運費與關稅")),
        el("div", null, el("dt", null, "保固"), el("dd", null, notes.warranty || "未確認是否跨地有效")),
        el("div", null, el("dt", null, "規格"), el("dd", null, notes.specDiff || "請確認型號、容量一致"))));
  }));
}

/* ---------- 示範／真實資料標示 ---------- */
function renderDataMode(d) {
  if (!isReal(d)) return;
  document.getElementById("demo-strip")?.remove();
  document.getElementById("badge-demo")?.remove();
  setText("foot-note", "本機頁面，只讀資料檔，不會自己連網抓價格（介面字型由 Google Fonts 載入）。價格只是參考，不構成購買建議。");
}

/* ---------- 畫面更新 ---------- */
function analyseAll() {
  return arr(state.data.items).filter(it => it && typeof it === "object").map(analyse);
}

function renderAll() {
  const rows = analyseAll();
  guard("總覽", ".hero-left", () => renderSummary(rows));
  guard("匯率", "#fx", renderFx);
  guard("類別", ".hero-right", () => renderCards(rows));
  guard("價差排行", "#ranking", () => { renderFilter(); renderTable(rows); });
  guard("套利機會", "#arb", () => renderArb(rows));
}

function setCategory(id, scroll) {
  state.category = id;
  const rows = analyseAll();
  guard("價差排行", "#ranking", () => { renderFilter(); renderTable(rows); });
  if (scroll) {
    const target = document.getElementById("ranking");
    const reduce = matchMedia("(prefers-reduced-motion: reduce)").matches;
    target.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "start" });
    document.querySelector(`#cat-filter button[data-cat="${CSS.escape(id)}"]`)?.focus({ preventScroll: true });
  }
}

function bindEvents() {
  document.getElementById("base-toggle").addEventListener("click", e => {
    const b = e.target.closest("button[data-base]");
    if (!b || b.dataset.base === state.base) return;
    state.base = b.dataset.base;
    b.parentElement.querySelectorAll("button").forEach(x => x.setAttribute("aria-pressed", String(x === b)));
    // 換基準貨幣只影響換算後的數字；平均價差與「最便宜的地區」不變，類別卡不用重畫
    const rows = analyseAll();
    guard("匯率", "#fx", renderFx);
    guard("價差排行", "#ranking", () => renderTable(rows));
    guard("套利機會", "#arb", () => renderArb(rows));
  });
  document.getElementById("cat-filter").addEventListener("click", e => {
    const b = e.target.closest("button[data-cat]");
    if (!b) return;
    setCategory(b.dataset.cat, false);
    // 篩選按鈕重畫過，把焦點放回同一顆
    document.querySelector(`#cat-filter button[data-cat="${CSS.escape(state.category)}"]`)?.focus();
  });
  document.getElementById("cards").addEventListener("click", e => {
    const b = e.target.closest("button[data-cat]");
    if (b) setCategory(b.dataset.cat, true);
  });
  document.getElementById("sort-btn").addEventListener("click", () => {
    state.sortDir = state.sortDir === "desc" ? "asc" : "desc";
    guard("價差排行", "#ranking", () => renderTable(analyseAll()));
  });
}

/* ---------- 啟動 ---------- */
// 在 Tauri 桌面 App 裡先問 Rust 的 load_data；沒有價格區塊或讀取失敗時改讀示範價格。
const tauriInvoke = window.__TAURI__?.core?.invoke;

async function fetchDemo() {
  const res = await fetch(DEMO_URL, { cache: "no-store" });
  if (!res.ok) throw new Error("HTTP " + res.status);
  return res.json();
}

async function loadData() {
  if (tauriInvoke) {
    try {
      const d = await tauriInvoke("load_data");
      if (hasPrices(d)) return d;
    } catch (err) {
      console.info("load_data 讀不到，改用示範價格資料：", err);
    }
  }
  const d = await fetchDemo();
  if (!hasPrices(d)) throw new Error("示範資料裡沒有價格區塊（items／fx）");
  return d;
}

async function main() {
  try {
    state.data = await loadData();
  } catch (err) {
    const box = document.getElementById("load-error");
    box.hidden = false;
    box.textContent = "讀不到價格資料（" + DEMO_URL + "）。請用根目錄的 start.cmd 開啟這一頁，不要直接雙擊 index.html。錯誤：" + (err?.message || err);
    return;
  }
  guard("資料標示", "main", () => renderDataMode(state.data));
  bindEvents();
  renderAll();
}

main();
