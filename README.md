# price-gap

*The app itself is called info-gap.* New here? Read [HOW-IT-WORKS.md](HOW-IT-WORKS.md) first: it explains the app in plain language with no commands.

info-gap is a small local tool that compares everyday prices in **Japan, mainland China and Taiwan**. It puts the price of the same item in all three places side by side, converts them into one currency, and shows where each item is cheapest and by how much.

It currently covers:

- **Exchange rates** (JPY, CNY, TWD), with a cross-check against a second source
- **Fuel prices** (Taiwan only so far, from official open data)
- **Hand-kept product prices** (a few iPhone models from Apple's own stores, and the Big Mac from The Economist's Big Mac Index)
- **Tax rates** (consumption tax / VAT / business tax, plus some income and vehicle taxes kept as data)

There is also a **news comparison pipeline** (collect public RSS headlines → tidy → match the same event across the three places → compare the headlines with the `claude` CLI). **This part is paused**: the code is kept and still runs, but its results are no longer shown in the app.

Everything runs on your own computer, only when you start it. Nothing runs on a schedule, and nothing is uploaded anywhere.

For a plain-language explanation of what the app does and why (no commands), read **[HOW-IT-WORKS.md](HOW-IT-WORKS.md)**.

The app's screens, messages and data tables are in Traditional Chinese.

---

## Folder layout

| Path | What it is |
|---|---|
| `pipeline/` | Python code. `pipeline/prices/` is the price pipeline; the rest is the (paused) news pipeline. |
| `prices/manual-prices.csv` | Hand-kept product prices (you edit this). |
| `prices/tax-rates.csv` | Hand-kept tax rates (you edit this). |
| `sources/` | Research notes on price and news sources (terms of use, robots.txt, availability). `news-sources.csv` is also read by the news pipeline. |
| `web/` | The dashboard page (plain HTML/CSS/JS). `web/mock-data.json` is the built-in demo data. |
| `desktop/` | The Windows desktop app (Rust, Tauri v2), which shows the `web/` page and reads the real price file. |
| `prices.cmd`, `run.cmd`, `compare.cmd`, `start.cmd` | Windows launchers (see below). |
| `data/` | Created when you run the pipelines. Holds the price file, the news database and AI answers. Not part of the repository. |

---

## Requirements

- **Windows** (the launchers are `.cmd` files and the desktop app is built for Windows). The Python code itself is plain Python and should run elsewhere with the equivalent commands, but that is not tested.
- **Python 3.11 or newer** — <https://www.python.org/>
  - The price pipeline uses only the Python standard library.
  - The news pipeline needs `feedparser` (listed in `requirements.txt`).
- **For the desktop app only:** the Rust toolchain (<https://rustup.rs/>) and the Tauri CLI (`cargo install tauri-cli`). See the Tauri v2 prerequisites for Windows (Microsoft C++ Build Tools and WebView2): <https://v2.tauri.app/start/prerequisites/>
- **For the news comparison only (paused):** the `claude` CLI (Claude Code), installed and signed in — <https://code.claude.com/docs/en/overview>. The price pipeline and the dashboard do not need it.

---

## Setup

From the app folder, create a virtual environment and install the dependencies:

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

You can skip this: `prices.cmd` and `run.cmd` create `.venv` on first run (and `run.cmd` installs `requirements.txt`).

---

## Run the price pipeline

Double-click `prices.cmd`, or run:

```powershell
.\prices.cmd
# or, directly:
.\.venv\Scripts\python.exe -m pipeline.prices
```

It fetches exchange rates and Taiwan fuel prices, reads the two hand-kept CSV files, and writes **`data/prices.json`**. It prints a summary: rates used, items per category, rows marked "to be confirmed" or "needs updating", and any errors.

Options: `--out <file>`, `--manual <csv>`, `--tax <csv>`.

If the main exchange-rate source cannot be reached, it stops and keeps the previous `data/prices.json`.

---

## Open the dashboard

### Desktop app (shows real prices)

Build it once:

```powershell
.\desktop\build.cmd
# or: cd desktop\src-tauri ; cargo tauri build
```

The program is written to `desktop\src-tauri\target\release\info-gap.exe`. Run it from there. It looks upward from its own location for the app folder and reads `data/prices.json`; if there is no price file yet (or the exe was moved out of the app folder), it shows the built-in demo data with a "demo data" banner.

The page itself is embedded when the app is built, so after changing anything in `web/`, build again.

The desktop app only reads its local price file. It does not fetch prices itself; it only loads the typeface from Google Fonts. Source links open in your normal web browser.

### Browser version (demo data only)

Double-click `start.cmd`. It serves `web/` at <http://127.0.0.1:8841/> (bound to your own computer only) and opens your browser. For now the browser version only shows `web/mock-data.json`; real prices are shown only in the desktop app.

---

## Edit the hand-kept prices and tax rates

Many shops, Apple included, do not allow automated collection of their prices, so product prices are copied by hand from official pages. The plan is to recheck them about once a month.

### `prices/manual-prices.csv`

One row per item per region. Columns:

| Column | Required | Meaning |
|---|---|---|
| `item_id` | yes | Lowercase letters, digits and `-`. Rows with the same `item_id` are the same item in different regions. |
| `category` | yes | One of `electronics`, `fuel`, `food`, `tax`, `car`, `housing`, `beauty`, `outdoor`. |
| `name` | yes | Item name. Must be the same on every row of the same `item_id`. |
| `spec` | | Short description of what is being compared. |
| `region` | yes | `jp`, `cn` or `tw`. |
| `amount` | yes | Positive number, in the local currency. |
| `currency` | yes | Must match the region: `jp`=`JPY`, `cn`=`CNY`, `tw`=`TWD`. |
| `tax` | yes | `included`, `excluded` or `na`. |
| `source` | yes | Source name. |
| `url` | yes | Link to the source (http/https only). |
| `date` | yes | Date of the price, `YYYY-MM-DD`, not in the future. |
| `checked` | | Date you last checked it (defaults to `date`). |
| `verified_by` | yes | Who checked it. Write `待確認` ("to be confirmed") for a price that only came from a second-hand source: such rows are validated but **not shown**. |
| `license`, `notes`, `spec_diff`, `shipping`, `warranty` | | Free text shown as notes (licence, spec differences, shipping, warranty). |

Rules applied when the pipeline runs:

- A row not rechecked for more than **45 days** is still shown, but labelled "needs updating".
- Broken rows (missing link, future date, wrong currency, duplicate `item_id` + `region`) are left out and listed as errors with their line number.

### `prices/tax-rates.csv`

One row per tax. Columns: `region`, `tax_id`, `tax_name`, `kind` (for example `sales`, `income`, `vehicle`), `rate` (number, for sales taxes), `rate_text` (as shown, e.g. `10%` or `5%～45%（7 級）`), `amount` + `currency` (for fixed yearly taxes), `applies_to`, `source`, `url`, `date`, `verified` (`true` / `false`), `compare`, `notes`.

- `verified=false` means the rate was not yet checked against an official original; it is shown with a "not verified first-hand" label.
- Rows sharing the same `compare` id (currently `tax-sales-standard`) are combined into one three-way comparison item: "tax added on goods worth NT$10,000 before tax".
- Income-tax and vehicle-tax rows are kept as data but not shown on screen yet.

Run the price pipeline again after editing either file.

---

## News pipeline (paused)

The news part is built and tested but **paused**: its output is not shown in the dashboard.

> **Before any commercial use:** the default feed list includes sources that allow personal or non-commercial use only (for example Yahoo! News Japan, Central News Agency, and The Reporter under CC BY-NC-ND). Remove them from `sources/news-sources.csv` first.

If you want to try it:

```powershell
.\run.cmd       # collect headlines from public RSS feeds into data\info-gap.sqlite
.\compare.cmd   # match events and compare headlines with the local claude CLI -> data\export.json
```

- It reads each site's robots.txt first, waits at least 2 seconds between requests, uses a generic User-Agent, and refuses private-network addresses.
- It stores only the headline, link, date and source name. No article text is stored and nothing is republished.
- `compare.cmd` calls the `claude` CLI already signed in on your computer, with all tools switched off. Headlines from Jiji Press are never sent to it, because that site's robots.txt asks AI crawlers not to use it.
- Feeds are taken from `sources/news-sources.csv` (rows marked as confirmed). Add or remove feeds in `pipeline/feeds.toml`.

---

## Data sources and terms of use

Prices are only a guide: they change by shop, promotion and city, and shipping, import duty and warranty differences are not included. Check again before buying anything.

| Data | Source | Terms / notes |
|---|---|---|
| Exchange rates (main) | Frankfurter — <https://frankfurter.dev/> | Free public API, no key. Daily blended rate, not a live or bank rate. Please keep requests light and cache results. |
| Exchange rates (cross-check) | Bank of Taiwan daily rates — <https://rate.bot.com.tw/xrt?Lang=zh-TW> | Published "for reference only". If the site returns a bot challenge, the app skips the cross-check and does not try to get around it. |
| Fuel prices (Taiwan) | CPC Corporation, Taiwan, list prices via Taiwan's open-data platform — <https://data.gov.tw/dataset/6339> | Open Government Data License, version 1.0 (Taiwan) — <https://data.gov.tw/license> |
| Big Mac prices | The Economist, Big Mac Index — <https://github.com/TheEconomist/big-mac-data> | Data under CC BY 4.0: credit The Economist. |
| iPhone prices | Apple's official stores: <https://www.apple.com/jp/>, <https://www.apple.com.cn/>, <https://www.apple.com/tw/> | Copied by hand; Apple's terms do not allow automated collection. Each row links its page and date. |
| Tax rates | Official pages linked on each row of `prices/tax-rates.csv` (Japan National Tax Agency, China State Taxation Administration law database, Taiwan Laws & Regulations Database, Ministry of Finance, etc.) | Rows not yet checked against an official original are marked `verified=false`. |
| News headlines (paused) | Public RSS feeds listed in `sources/news-sources.csv` | Each feed has its own terms; several (for example Yahoo! News Japan) allow personal, non-commercial use only and forbid redistribution. Headlines are stored locally only and not republished. Check each feed's terms before using this part. |

The research behind these choices, including sources that were checked and rejected, is in `sources/price-sources.md` and `sources/news-sources.md` (in Traditional Chinese, as of the check date written there).

---

## A note on wording

"Japan", "mainland China" and "Taiwan" are used only as names of places, with no political meaning intended. On screen the short label for mainland China is 「中國」; descriptions use 「中國大陸」.

## License

[MIT](LICENSE). Data sources keep their own terms (see "Data sources and terms of use" above and `sources/`).
