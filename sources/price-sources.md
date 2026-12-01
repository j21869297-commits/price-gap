# 三地價格資料來源清單（日本／中國大陸／台灣）

- 查證日期：全部為 **2026-11-30**（除非另註）。查證者：專案維護者。
- 機器可讀版：`sources/price-sources.csv`（同一批來源，一列一個來源；欄位見檔頭）。
- 查證方法：用 WebFetch 實際打開官方頁、robots.txt、條款頁；打不開的用 WebSearch 找官方或可信二手報導。**沒有實際打開到一手頁面的，寫明「二手」或「未確認」**，數字只當線索，不當事實。
- 本次工具限制（這些網域 WebFetch 被拒、逾時或回錯誤，相關欄位只能寫「未確認」）：
  - 403：`ftms.com.cn`（一汽丰田）、`enecho.meti.go.jp`（資源エネルギー庁）、`watsons.com.tw`、`matsukiyococokara-online.com`
  - 逾時：`uniqlo.com`（含 /jp、/tw）、`muji.com`
  - 503：`webservice.rakuten.co.jp`（樂天 API 文件與規約）
  - 工具直接拒絕：`taobao.com`
  - 被網站拒絕：`pip.moi.gov.tw`（內政部不動產資訊平台）
  - 憑證錯誤：`customs.gov.cn`
  - robots.txt 轉址到首頁、讀不到：`jd.com`
  - 這些之後要在本機用 Python（先讀 robots.txt）再確認一次。
- 中國大陸來源依專案規則：**只用公開、不用登入、不用破解反爬的來源**。需要登入、實名或滑塊驗證的一律標「不建議」。
- 「建議」欄：**可用**（條款與 robots 都沒擋，或官方開放資料）／**手動**（只能人工打開抄價，條款禁止自動抓）／**待確認**（還有條款或 robots 沒看到）／**不建議**（需登入、明確禁止抓取或 robots 全擋）／**暫不可用**。

---

## 一、各類別最佳來源（摘要）

| 類別 | 日本 | 中國大陸 | 台灣 |
|---|---|---|---|
| 匯率 | 日本銀行 時系列統計 API（2026-02-18 開始提供） | 中国外汇交易中心 人民币汇率中间价（有 JPY，**沒有 TWD**） | 臺灣銀行牌告匯率 CSV（robots 允許 `/xrt`） |
| 匯率（跨地） | Frankfurter API：免 key、免費、可商用，TWD／CNY／JPY 都有 | 同左 | 同左 |
| 車：新車價 | toyota.jp 車型頁（含稅建議售價） | 一汽丰田官網 403；汽车之家指导价（條款待確認） | toyota.com.tw 車型頁「售價規配」 |
| 車：二手車 | カーセンサー（**2026-10-17 起因遭不正存取全站停止**） | 未找到合規來源 | 8891（robots 只擋少數路徑，條款待確認） |
| 車：油價 | 資源エネルギー庁 石油製品価格調査（週次；本次 403） | 国家发改委 成品油调价公告（每 10 個工作日） | 中油牌價開放資料（XML／JSON，每 7 日） |
| 車：稅費 | 総務省 自動車税種別割 | 车辆购置税 10%（新能源 2026–2027 減半，二手） | 財政部 使用牌照稅稅額表 |
| 房 | 不動産情報ライブラリ API（取引價格、要申請 key）、不動産価格指数（月，Excel） | 国家统计局 70 城房價（月，只有指數） | 實價登錄開放資料（買賣／租賃，每月 1、11、21 日） |
| 房：租金 | e-Stat 小売物価統計調査（含家賃） | 未找到官方租金水準（只有 CPI 指數，細項未確認） | 實價登錄租賃資料 |
| 稅 | 国税庁（消費税 No.6303、所得税 No.2260）、税関 実行関税率表 | 增值税法（2026-01-01 施行，13／9／6%，二手報導）、关税调整方案 | 關務署 海關進口稅則 CSV（data.gov.tw 80871）、財政部稅率 |
| 3C／家電 | Apple、Sony 官網（Apple 條款禁止機器抓取，只能手動）；Yahoo!ショッピング API | Apple 中國官網（同樣只能手動） | Apple、Sony 台灣官網；PChome、momo（robots 大致允許，條款待確認） |
| 美妝／藥妝 | 樂天、Yahoo!ショッピング API（藥妝多為「オープン価格」，沒有官方定價） | **未找到合規來源**（品牌多走天貓、京東旗艦店，需要登入） | 屈臣氏 robots 403，未確認；電商平台待確認 |
| 食品 | e-Stat 小売物価統計調査（品目別、都市別、月） | 国家统计局 CPI（只有漲跌幅） | 全國單日平均糧價（JSON，日更）、10 大類民生商品電子發票價格（CSV） |
| 食品（跨地） | **大麥克指數**（The Economist，CC BY 4.0，三地都有） | 同左 | 同左 |
| 潮流／戶外 | Uniqlo、Snow Peak 日本官網（Snow Peak robots 允許） | uniqlo.cn robots 對一般爬蟲 `Disallow: /`；Snow Peak 官方未找到 | Uniqlo 台灣官網（逾時未確認）；Snow Peak 官方未找到 |

---

## 二、詳細清單

欄位說明：取得＝API／RSS／CSV 下載／頁面；Key／登入＝要不要申請 key 或登入；粒度＝單一型號價格或指數。

### 2.1 匯率

| 地區 | 名稱 | 類型 | 網址 | 取得 | Key／登入 | 費用 | 條款 | robots.txt | 更新 | 粒度 | 建議 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| JP | 日本銀行 時系列統計データ検索サイト API | 官方統計／API | https://www.stat-search.boj.or.jp/ | API（JSON／CSV） | 不確定（官方手冊 PDF 本次無法解析；第三方 R 套件 bojapi 說不需要 key） | 不確定 | 另有「API 利用上の注意」PDF，本次無法解析 | 未查 | 日（匯率序列） | 匯率序列 | 待確認 | [日銀公告 2026-02-18](https://www.boj.or.jp/en/statistics/outline/notice_2026/not260218a.htm)、[第三方 bojapi](https://rdrr.io/cran/bojapi/f/README.md) | 日銀主要公布 USD／JPY 等；JPY 對 TWD、CNY 是否有直接序列未確認 |
| CN | 中国外汇交易中心 人民币汇率中间价 | 官方 | https://www.chinamoney.com.cn/chinese/bkccpr/ | 頁面（有「历史数据」區） | 否 | 免費 | 頁面沒寫使用或下載條款 | robots.txt 不存在（404） | 每個交易日 | 每日中間價 | 待確認 | [中间价說明頁](https://www.chinamoney.com.cn/chinese/bkccpr/) | 有 JPY；**沒有 TWD**（頁面未列新台幣） |
| TW | 臺灣銀行 牌告匯率 | 官方（公營銀行） | https://rate.bot.com.tw/xrt?Lang=zh-TW | CSV 下載 `https://rate.bot.com.tw/xrt/flcsv/0/day`、文字檔 | 否 | 免費 | 頁面寫明「僅供參考」，不代表實際成交匯率；頁尾有資料開放宣告（內容未讀） | `User-agent: *` 為 `Disallow: /`，但 **Allow `/xrt`** 等路徑 | 營業時間內即時；有歷史查詢 | 現金／即期買賣價 | 可用 | [牌告頁](https://rate.bot.com.tw/xrt?Lang=zh-TW)、[robots.txt](https://rate.bot.com.tw/robots.txt) | 2026-11-30 21:00 非營業時間牌告：JPY 即期賣出 0.209、CNY 即期賣出 4.984（只當格式示例） |
| 跨地 | Frankfurter API | 公開 API（彙整各國央行） | https://frankfurter.dev/ | API（JSON） | 否 | 免費，頁面寫明可商用 | 無配額，有防濫用速率限制；鼓勵快取；預設是多來源混合匯率，各提供者資料仍受其條款約束 | 未查 | 日 | 匯率 | **可用** | [frankfurter.dev](https://frankfurter.dev/)、[幣別清單](https://api.frankfurter.dev/v2/currencies) | TWD、CNY、JPY 都有。要稅務或合規口徑時，官方建議指定單一提供者 |
| 跨地 | 歐洲央行（ECB）參考匯率 | 官方 | — | — | — | — | — | — | — | — | 未查 | — | 本次未查；Frankfurter 可指定只用 ECB 來源 |

### 2.2 車（新車、二手車、油價、稅費）

| 地區 | 名稱 | 類型 | 網址 | 取得 | Key／登入 | 費用 | 條款 | robots.txt | 更新 | 粒度 | 建議 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| JP | Toyota 日本官網 | 官網定價 | https://toyota.jp/ | 頁面 | 否 | 免費 | 未查到條款原文。頁面註明「メーカー希望小売価格（消費税込み）で参考価格」，保險、登錄費等另計，販賣店自訂價格 | `Disallow: /cgi-bin/ /data/ /detail/ /recall-notice/`；車型頁未擋 | 改款時 | 單一車型、等級 | 待確認（條款） | [RAV4 グレード頁](https://toyota.jp/rav4/grade/)、[robots.txt](https://toyota.jp/robots.txt) | 2026-11-30 RAV4 頁只看到一個價格「5,700,000円（税込）」，沒標等級 |
| CN | 一汽丰田官網 | 官網定價 | https://www.ftms.com.cn/ | 頁面 | 不確定 | 不確定 | 未確認 | 未確認（首頁與 robots.txt 都 403） | — | 單一車型 | 待確認 | — | 本次打不開 |
| CN | 汽车之家 | 比價站／聚合 | https://www.autohome.com.cn/ | 頁面 | 否（看指导价不用登入） | 免費 | 用户协议頁文字亂碼（GB2312），條款**未能確認** | `User-agent: *` 只擋 `/chezhan`、`/games` | 改款時 | 車型、等級的指导价 | 待確認 | [robots.txt](https://www.autohome.com.cn/robots.txt)、[用户协议](https://www.autohome.com.cn/about/agreement.html) | 有無反爬驗證未確認。媒體報的 RAV4 荣放指导价區間互相矛盾（16.98–22.88 萬、16.98–29.78 萬等） |
| CN | 懂车帝 | 比價站／聚合 | https://www.dongchedi.com/ | 頁面 | 不確定 | 不確定 | 未查 | robots.txt 回應空白，未確認 | — | — | 待確認 | — | — |
| TW | 和泰汽車 Toyota 台灣官網 | 官網定價 | https://www.toyota.com.tw/ | 頁面 | 否 | 免費 | 未查 | 沒有 robots.txt（回 404 頁） | 改款時 | 單一車型、等級 | 待確認（條款） | [RAV4 頁](https://www.toyota.com.tw/showroom/RAV4/) | RAV4 豪華 HYBRID 104 萬、尊爵 117 萬、尊爵+ 122 萬、旗艦 130 萬、PHEV 149 萬（2026-11-30 頁面） |
| JP | カーセンサー（Recruit） | 比價站（二手車） | https://www.carsensor.net/ | 頁面；舊有 Recruit WEB サービス API | 不確定 | 不確定 | — | `User-agent: *` 擋 `/usedcar/` 下的詢價、收藏、搜尋等頁，另有 `/souba/`（行情）sitemap | — | 單一車輛刊登價、行情 | **暫不可用** | [robots.txt](https://www.carsensor.net/robots.txt)、[停止服務報導](https://kumanichi.com/articles/2048927) | 2026-10-17 起因外部不正存取全部服務停止，最多約 370 萬筆個資可能外洩，再開時間未公布（報導）。API 頁 404，是否仍提供不確定 |
| CN | 二手車 | — | — | — | — | — | — | — | — | — | **未找到** | — | 找過：汽车之家二手車（條款未確認）、懂车帝（robots 讀不到）。瓜子等需要 App 或登入的未查。中國汽車流通協會的二手車資料是成交量，不是單車價格 |
| TW | 8891 汽車交易網 | 比價站（二手車） | https://www.8891.com.tw/ | 頁面 | 否（看刊登不用登入） | 免費 | 未查 | `User-agent: *` 只擋 `/data /include /action /ajax /php`、驗證碼與統計頁 | 即時 | 單一車輛刊登價 | 待確認（條款） | [robots.txt](https://www.8891.com.tw/robots.txt) | 刊登價不是成交價 |
| JP | 資源エネルギー庁 石油製品価格調査 | 官方統計 | https://www.enecho.meti.go.jp/statistics/petroleum_and_lpgas/pl007/ | Excel／PDF（未確認） | 否 | 免費 | 未確認 | 未確認（403） | 週次 | 全國、都道府縣平均價（レギュラー、ハイオク、軽油） | 待確認 | [軽油週次報導（二手）](https://www.logi-today.com/1023383) | 本次打不開。另可用 e-Stat 小売物価統計調査（2026 年 3 月起汽油都市別價格改看「主要品目の都市別小売価格」） |
| CN | 国家发改委 成品油价格调整 | 官方 | https://www.ndrc.gov.cn/ | 頁面（公告） | 否 | 免費 | 未查 | 未查 | 每 10 個工作日一個調價窗口 | 全國每噸調整額；每公升限價由各省公布 | 可用（公告文字） | [2026-11-12 調價報導（新華網）](https://www.news.cn/fortune/20261112/7ce2362ff2814b06a05934ed9ba0322e/c.html) | 2026-11-12 24 時起汽、柴油每噸降 645、625 元。各省每公升價格要看省發改委 |
| TW | 台灣中油 主產品牌價 | 官方開放資料 | https://data.gov.tw/dataset/6339 | XML（WebService）、JSON | 否 | 免費 | 政府資料開放授權條款第 1 版 | — | 每 7 日 | 各油品每公升牌價 | **可用** | [data.gov.tw 6339](https://data.gov.tw/dataset/6339) | 台塑石化另有牌價，未查 |
| JP | 総務省 自動車税（種別割） | 官方（稅率表） | https://www.soumu.go.jp/main_sosiki/jichi_zeisei/czaisei/131410.html | 頁面 | 否 | 免費 | — | 未查 | 稅改時 | 依排氣量的年稅額 | 可用（靜態） | [総務省 2019 改正說明](https://www.soumu.go.jp/main_sosiki/jichi_zeisei/czaisei/131410.html) | 2019-10-01 後新登錄：1,000cc 以下 25,000 円、1,500–2,000cc 36,000 円（搜尋摘錄，頁面本身未逐條核）。自動車重量税、環境性能割未查 |
| CN | 车辆购置税 | 官方（稅率） | https://www.chinatax.gov.cn/ | 頁面 | 否 | 免費 | — | 未查 | 稅改時 | 稅率 10% | 待確認（只有二手） | [新浪汽車報導（二手）](https://auto.sina.cn/2026-08-09/detail-inimswyp1942965.d.html) | 二手報導：2026-01-01 至 2027-12-31 購買的新能源車減半，每輛減稅上限 1.5 萬元。官方公告原文（財政部等 2023 年公告）本次未打開 |
| TW | 財政部 使用牌照稅 | 官方（稅率表） | https://www.etax.nat.gov.tw/etwmain/tax-info/understanding/tax-saving-manual/local/vehicle-license-tax/2Jv5NBY | 頁面 | 否 | 免費 | — | 未查 | 稅改時 | 依排氣量的年稅額 | **可用**（靜態） | [稅務入口網](https://www.etax.nat.gov.tw/etwmain/tax-info/understanding/tax-saving-manual/local/vehicle-license-tax/2Jv5NBY) | 自用小客車 1,801–2,400cc 11,230 元、2,401–3,000cc 15,210 元；純電小客車免徵到民國 119 年（2030）12 月 31 日。燃料費、貨物稅未查 |

### 2.3 房（房價、租金、指數）

| 地區 | 名稱 | 類型 | 網址 | 取得 | Key／登入 | 費用 | 條款 | robots.txt | 更新 | 粒度 | 建議 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| JP | 国土交通省 不動産情報ライブラリ API | 官方／API | https://www.reinfolib.mlit.go.jp/ | API（要在 header 放 key） | **要申請 key**（同意 API 利用規約、填申請、審查後發） | 頁面沒寫費用（不確定） | 另有利用約款（未讀）；沒有公開上限，但同一 key 大量請求會被限制，請隔開請求；不要從瀏覽器直接呼叫 | 未查 | 季 | 單筆取引價格（2005Q3 起）、成約價格（2021Q1 起）、地価公示 | 可用（要先申請） | [API 手冊](https://www.reinfolib.mlit.go.jp/help/apiManual/) | 個人改法人使用要另外聯絡 |
| JP | 国土交通省 不動産価格指数 | 官方統計 | https://www.mlit.go.jp/totikensangyo/totikensangyo_tk5_000085.html | Excel 下載 | 否 | 免費 | 未查 | 未查 | 月 | 指數（住宅、商業；全國、地區） | **可用** | [不動産価格指数](https://www.mlit.go.jp/totikensangyo/totikensangyo_tk5_000085.html) | 2026-11-30 發布到 2026 年 4 月份與 2026Q1 |
| JP | e-Stat 小売物価統計調査（家賃） | 官方統計／API | https://www.e-stat.go.jp/statistics/00200571 | e-Stat API、CSV | e-Stat API **要註冊取得 appId** | 規約頁沒寫費用（不確定） | 禁止短時間大量存取；用 API 做服務要照規定標示出處；appId 不得轉讓 | 未查 | 月 | 品目別、都市別價格 | 可用（要註冊） | [e-Stat 統計頁](https://www.e-stat.go.jp/statistics/00200571)、[API 利用規約](https://www.e-stat.go.jp/api/terms-of-use) | 調查對象含「家賃」。具體表名（民営家賃）未逐表確認 |
| CN | 国家统计局 70 个大中城市商品住宅销售价格 | 官方統計 | https://www.stats.gov.cn/ | 頁面（每月新聞稿與表格） | 否 | 免費 | 未查 | robots.txt 不存在（404） | 月（約每月 15–16 日） | 指數（新建、二手住宅的環比、同比），**沒有每平方米價格** | **可用** | [2026 年 10 月份發布](https://www.stats.gov.cn/sj/zxfb/202611/t20261116_1965836.html) | data.stats.gov.cn 資料庫的 robots 也是 404；有無驗證碼未確認 |
| CN | 租金 | — | — | — | — | — | — | — | — | — | **未找到** | — | 找過：国家统计局 CPI（有居住類指數，「租赁房房租」細項未逐項確認）。官方每平方米租金水準未找到；商業租屋平台需要登入或 App，未查 |
| TW | 內政部 實價登錄開放資料 | 官方開放資料 | https://plvr.land.moi.gov.tw/DownloadOpenData | 批次下載（格式頁面沒寫） | 否 | 免費 | 政府網站資料開放宣告：免費、不可撤回授權，要標示出處、不得惡意竄改 | 未查 | 每月 1、11、21 日 | 單筆交易（買賣、租賃、預售屋） | **可用** | [開放資料下載頁](https://plvr.land.moi.gov.tw/DownloadOpenData) | 頁面說以線上查詢服務網的即時資料為準 |
| TW | 內政部 住宅價格指數 | 官方統計 | https://pip.moi.gov.tw/ | 頁面 | 否 | 免費 | 未確認 | 未確認（網站拒絕） | 季 | 指數 | 待確認 | [中央社 2024Q2 報導（二手）](https://www.cna.com.tw/news/afe/202410240327.aspx) | 本次打不開平台頁 |
| TW | 信義房價指數、國泰房地產指數 | 民間指數 | — | — | — | — | — | — | 季 | 指數 | 未確認 | — | 本次沒找到可開的頁面，只列為候選 |

### 2.4 稅（消費稅、增值稅、營業稅、關稅、所得稅、購屋購車稅）

| 地區 | 名稱 | 類型 | 網址 | 取得 | Key／登入 | 費用 | 條款 | robots.txt | 更新 | 粒度 | 建議 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| JP | 国税庁 No.6303 消費税の税率 | 官方 | https://www.nta.go.jp/taxes/shiraberu/taxanswer/shohi/6303.htm | 頁面 | 否 | 免費 | — | 只擋 `/service_publication/` 路徑 | 稅改時 | 稅率 | **可用** | [No.6303](https://www.nta.go.jp/taxes/shiraberu/taxanswer/shohi/6303.htm)、[robots.txt](https://www.nta.go.jp/robots.txt) | 標準 10%、輕減 8%（飲食料品、報紙）。頁面寫 2027-04-01 至 2029-03-31 食品轉讓暫時適用較低稅率，稅率頁面未寫 |
| JP | 国税庁 No.2260 所得税の税率 | 官方 | https://www.nta.go.jp/taxes/shiraberu/taxanswer/shotoku/2260.htm | 頁面 | 否 | 免費 | — | 同上 | 稅改時 | 級距表 | **可用** | [No.2260](https://www.nta.go.jp/taxes/shiraberu/taxanswer/shotoku/2260.htm) | 5%–45% 七級；另有復興特別所得稅，2027 年起配合防衛特別所得稅調整 |
| JP | 税関 実行関税率表 | 官方（海關稅則） | https://www.customs.go.jp/tariff/index.htm | HTML | 否 | 免費 | — | `User-agent: *` 全部允許 | 不定期（最新 2026-10-31 版） | HS 稅號稅率 | **可用** | [実行関税率表](https://www.customs.go.jp/tariff/index.htm)、[robots.txt](https://www.customs.go.jp/robots.txt) | 沒看到 CSV |
| JP | 購屋稅（不動産取得税、登録免許税） | — | — | — | — | — | — | — | — | — | 未查 | — | 本次沒查 |
| CN | 增值税 | 官方（法律） | https://fgk.chinatax.gov.cn/zcfgk/c100009/c5237365/content.html | 頁面 | 否 | 免費 | — | 未查 | 稅改時 | 稅率 | 已確認 13%（2026-11-30 審查時打開法規庫原文：第十条第一项「税率为百分之十三」）；9／6% 未逐條核對 | [國家稅務總局法規庫 增值税法](https://fgk.chinatax.gov.cn/zcfgk/c100009/c5237365/content.html)、[增值税法實施條例（中國政府網）](https://www.gov.cn/gongbao/2026/issue_12486/202601/content_7054232.html) | 增值税法與實施條例 2026-01-01 施行 |
| CN | 个人所得税 | 官方 | https://www.chinatax.gov.cn/ | 頁面 | 否 | 免費 | — | 未查 | 稅改時 | 級距表 | 待確認 | [2019 年稅務總局公告（政府公報）](https://www.gov.cn/gongbao/content/2019/content_5386991.htm) | 綜合所得 3%–45% 七級（二手整理與 2019 預扣率表一致）。chinatax 原頁未打開 |
| CN | 进口关税（2026 年关税调整方案） | 官方 | 官方公告網址未找到（國務院關稅稅則委員會公告） | 頁面（公告＋附件） | 否 | 免費 | — | 未查 | 年度＋不定期 | 稅號稅率 | 待確認 | [新華網報導](https://www.news.cn/politics/20251229/92f1e016781846d792c33f7fd28dc97e/c.html) | 2026 年對 935 項實施進口暫定稅率，稅目總數 8,972 個（報導）。海關總署網站本次憑證錯誤打不開 |
| CN | 入境物品进口税（行邮税） | 官方 | — | — | — | — | — | — | — | 稅率 | 待確認（只有二手） | [香港貿易署轉載文件](https://www.tid.gov.hk/english/aboutus/tradecircular/cic/asia/2019/files/ci2019279a.pdf) | 2019 年起 13%／20%／50% 三檔（高檔化妝品 50%）。現行是否仍有效未確認 |
| CN | 购房契税 | — | — | — | — | — | — | — | — | — | 未查 | — | 本次沒查 |
| TW | 營業稅 | 官方（法律） | https://law.moj.gov.tw/LawClass/LawSingle.aspx?pcode=G0340080&flno=10 | 頁面 | 否 | 免費 | — | 未查 | 稅改時 | 稅率 | 可用 | [營業稅法第 10 條](https://law.moj.gov.tw/LawClass/LawSingle.aspx?pcode=G0340080&flno=10) | 法條只寫 5%–10% 由行政院定；實徵 5% 為一般認知，本次**未打開**行政院核定文件 |
| TW | 綜合所得稅 115 年度級距 | 官方 | https://www.etax.nat.gov.tw/ | 頁面 | 否 | 免費 | — | 未查 | 每年 | 級距 | 待確認（只有二手） | [中央社](https://www.cna.com.tw/news/afe/202602030292.aspx)、[TVBS（二手）](https://health.tvbs.com.tw/life/359279) | 報導：5% 到 61 萬、12% 到 138 萬、20% 到 277 萬、30% 到 519 萬、以上 40%；免稅額 10.1 萬 |
| TW | 關務署 海關進口稅則 | 官方開放資料 | https://data.gov.tw/dataset/80871 | CSV | 否 | 免費 | 政府資料開放授權條款第 1 版 | — | 不定期 | HS 稅號三欄稅率 | **可用** | [data.gov.tw 80871](https://data.gov.tw/dataset/80871)、[稅則法規](https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=G0350051) | 另有逐年降稅清表（23994） |
| TW | 購屋稅（契稅、房屋稅、房地合一） | — | — | — | — | — | — | — | — | — | 未查 | — | 本次沒查 |

### 2.5 3C／家電

| 地區 | 名稱 | 類型 | 網址 | 取得 | Key／登入 | 費用 | 條款 | robots.txt | 更新 | 粒度 | 建議 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| JP／CN／TW | Apple 官網（apple.com/jp、apple.com.cn、apple.com/tw） | 官網定價 | https://www.apple.com/jp/shop/buy-iphone | 頁面 | 否 | 免費 | **網站條款禁止**用 deep-link、page-scrape、robot、spider 等自動裝置存取、複製或監看網站內容 | `/shop/` 只擋 overlay 子路徑 | 新品發表、調價時 | 單一型號、容量 | **手動**（只能人工打開抄價） | [Apple 網站條款](https://www.apple.com/legal/internet-services/terms/site.html)、[robots.txt](https://www.apple.com/robots.txt) | robots 雖允許，條款禁止機器抓。三地價格都含稅；台灣另寫含運費 |
| JP | Sony 日本（sony.jp、ソニーストア） | 官網定價 | https://www.sony.jp/ | 頁面 | 否 | 免費 | 未查 | 擋 `/QA/`、`store-w` 等；產品頁未擋 | 新品時 | 單一型號 | 待確認（條款） | [robots.txt](https://www.sony.jp/robots.txt)、[WH-1000XM6](https://www.sony.jp/headphone/products/WH-1000XM6/) | 日本產品多為「オープン価格」，要看ソニーストア直販價 |
| TW | Sony 台灣 Store | 官網定價 | https://store.sony.com.tw/ | 頁面 | 否 | 免費 | 未查 | 擋 `/shopping/ /order/ /search/search?` 等；商品頁未擋 | 新品時 | 單一型號 | 待確認（條款） | [robots.txt](https://store.sony.com.tw/robots.txt) | — |
| CN | Sony 中國 | 官網定價 | https://www.sony.com.cn/ | 頁面 | 不確定 | 不確定 | 未查 | robots.txt 不存在（404） | — | — | 待確認 | — | 是否有官方售價頁未確認 |
| JP | 楽天市場 商品検索 API | API（電商） | https://webservice.rakuten.co.jp/ | API | **要 applicationId＋accessKey**（2026 年新規格，二手） | 不確定（官方頁 503） | 官方規約本次打不開（503） | — | 即時 | 單一商品刊登價 | 待確認 | [Qiita 移轉說明（二手）](https://qiita.com/StreamSolty/items/2a2a203cbc37fefdc115) | 二手：舊端點（app.rakuten.co.jp）2026-05-13 停用，新端點 openapi.rakuten.co.jp，還要帶 Referer |
| JP | Yahoo!ショッピング 商品検索 API v3 | API（電商） | https://developer.yahoo.co.jp/webapi/shopping/v3/itemsearch.html | API | **要 Client ID（appid）** | 頁面沒寫費用 | 另有利用約款與指南（未逐條讀）；有「クレジット表示」頁；限 1 查詢／秒，超過回 429；start＋results 不得超過 1,000 | — | 即時 | 單一商品刊登價 | 可用（待讀約款） | [API 文件](https://developer.yahoo.co.jp/webapi/shopping/v3/itemsearch.html) | 2026 年 2 月新增 `is_cross_border_agency` 參數 |
| JP | Amazon.co.jp | 電商 | https://www.amazon.co.jp/ | PA-API 5 已停用，改 Creators API | 要 Amazon 聯盟帳號，新註冊 Creators API 憑證 | 不確定 | PA-API 5 呼叫回 403 | 未查 | — | 單一商品 | **不建議**（要聯盟帳號；資格條件未確認） | [PA-API 5 停用說明](https://affiliate-program.amazon.com/creatorsapi/docs/en-us/paapiv5-deprecation) | — |
| JP | 価格.com | 比價站 | https://kakaku.com/ | 頁面 | 否 | 免費 | 網站利用規約全文**未查到** | `User-agent: *` 擋 `/ksearch/`、`/prdsearch/pricehistory_data/`（價格歷史資料）、`/history/` 等；整站封鎖 Bytespider、AmazonBot | 即時 | 單一型號最低價 | **不建議**自動抓（價格歷史資料路徑被擋，條款未確認） | [robots.txt](https://kakaku.com/robots.txt) | 可人工參考 |
| TW | BigGo | 比價站 | https://biggo.com.tw/ | 頁面 | 否 | 免費 | 條款**未查到** | `User-agent: *` 為 `Allow: /`，只擋 `/r/` | 即時 | 單一商品 | 待確認（條款） | [robots.txt](https://biggo.com.tw/robots.txt) | — |
| TW | PChome 24h | 電商 | https://24h.pchome.com.tw/ | 頁面 | 否 | 免費 | 未查 | 搜尋網域只擋 `/search/v3.3/?q=*.com`、分類搜尋與 `/emon/*` | 即時 | 單一商品 | 待確認（條款） | [robots.txt（ecshweb）](https://ecshweb.pchome.com.tw/robots.txt) | 24h.pchome.com.tw 本身的 robots 未查 |
| TW | momo 購物網 | 電商 | https://www.momoshop.com.tw/ | 頁面 | 否 | 免費 | 未查 | 擋 `/api/* /ajax/* /login/* /order/*` 等；商品頁 `/goods/` 未全擋 | 即時 | 單一商品 | 待確認（條款） | [robots.txt](https://www.momoshop.com.tw/robots.txt) | — |
| TW | Yahoo 奇摩購物中心 | 電商 | https://tw.buy.yahoo.com/ | 頁面 | 否 | 免費 | 未查 | 擋 `/graphql`、`/_gql`、`/member/`、`/checkout/` 等 | 即時 | 單一商品 | 待確認（條款） | [robots.txt](https://tw.buy.yahoo.com/robots.txt) | — |
| CN | 京东 | 電商 | https://www.jd.com/ | 頁面；京东联盟 API | 聯盟 API 要註冊帳號 | 不確定 | 未查 | 未確認（robots.txt 轉址到首頁） | 即時 | 單一商品 | **不建議**（依專案規則：要註冊或可能遇反爬驗證） | — | — |
| CN | 淘宝／天猫 | 電商 | https://www.taobao.com/ | 頁面 | 搜尋與商品頁常要求登入（未本次確認） | — | 未查 | 未確認（工具拒絕連線） | — | — | **不建議** | — | 依專案規則不抓需要登入或驗證的頁面 |
| CN | 什么值得买 | 比價站 | https://www.smzdm.com/ | 頁面 | 否 | 免費 | 未查 | `User-agent: *` 擋 `/*?*`、`/*=*`、`/fenlei/3cjiadian` 等 | 即時 | 單一優惠文 | 待確認（帶參數網址都被擋） | [robots.txt](https://www.smzdm.com/robots.txt) | — |
| JP | Dyson 日本 | 官網定價 | https://www.dyson.co.jp/ | 頁面 | 否 | 免費 | 未查 | **`Disallow: /products/`** | — | — | **不建議**自動抓 | [robots.txt](https://www.dyson.co.jp/robots.txt) | 產品頁被 robots 擋 |

### 2.6 美妝／藥妝

| 地區 | 名稱 | 類型 | 網址 | 取得 | Key／登入 | 費用 | 條款 | robots.txt | 更新 | 粒度 | 建議 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| JP | 楽天市場、Yahoo!ショッピング API | API（電商） | （見 2.5） | API | 要 key | 見 2.5 | 見 2.5 | — | 即時 | 單一商品 | 可用（Yahoo）／待確認（樂天） | 見 2.5 | 日本藥妝多為「オープン価格」，**沒有官方建議價**，只能用通路價 |
| JP | 資生堂 日本官網 | 官網定價 | https://www.shiseido.co.jp/ | 頁面 | 否 | 免費 | 未查 | 只擋 `/listener/html/`、含 `brnd_cd=`、`bi=` 的網址 | 新品時 | 單一品項 | 待確認 | [robots.txt](https://www.shiseido.co.jp/robots.txt) | 官方商品頁價格本次沒打開到 |
| JP | マツモトキヨシ・ココカラ公式通販 | 電商（藥妝） | https://www.matsukiyococokara-online.com/ | 頁面 | 不確定 | — | 未查 | 未確認（403） | — | — | 待確認 | — | — |
| TW | 屈臣氏 | 電商（藥妝） | https://www.watsons.com.tw/ | 頁面 | 不確定 | — | 未查 | 未確認（403） | — | — | 待確認 | — | 康是美未查 |
| TW | SK-II 台灣官網 | 官網 | https://www.sk-ii.com.tw/ | 頁面 | 否 | — | 未查 | 未查 | — | — | 不適用 | [sk-ii.com.tw](https://www.sk-ii.com.tw/) | 首頁沒有標價 |
| CN | 美妝藥妝 | — | — | — | — | — | — | — | — | — | **未找到** | — | 找過：sk-ii.com.cn（網域已停放出售，不是官網）、京東、天貓（需登入或驗證，依規則不建議）。行郵稅高檔化妝品 50%（二手）可做口徑說明 |

### 2.7 食品／零食／飲料

| 地區 | 名稱 | 類型 | 網址 | 取得 | Key／登入 | 費用 | 條款 | robots.txt | 更新 | 粒度 | 建議 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 跨地 | The Economist 大麥克指數（big-mac-data） | 公開資料集（媒體） | https://github.com/TheEconomist/big-mac-data | CSV（GitHub） | 否 | 免費 | 資料 **CC BY 4.0**（要標出處）；程式 MIT | — | 每年約 2 次 | 單一商品（大麥克）當地價格 | **可用** | [GitHub repo](https://github.com/TheEconomist/big-mac-data)、[CSV](https://raw.githubusercontent.com/TheEconomist/big-mac-data/master/output-data/big-mac-full-index.csv) | 2026-07-01：JPN 500 日圓、CHN 26.5 元、TWN 78 元 |
| JP | e-Stat 小売物価統計調査 | 官方統計／API | https://www.e-stat.go.jp/statistics/00200571 | API、CSV | 要 appId | 不確定 | 見 2.3 | — | 月 | 品目別、都市別價格（指定規格） | **可用**（要註冊） | [e-Stat](https://www.e-stat.go.jp/stat-search?toukei=00200571)、[統計局 FAQ](https://www.stat.go.jp/library/faq/faq17/faq17b02.html) | 調查縣廳所在地與人口 15 萬以上市。每個品目都有固定「銘柄」規格，最適合跨地比較 |
| CN | 国家统计局 CPI | 官方統計 | https://www.stats.gov.cn/ | 頁面 | 否 | 免費 | 未查 | robots.txt 不存在 | 月 | **只有漲跌幅** | 可用（只能看趨勢） | [2025 年 11 月 CPI](https://www.stats.gov.cn/sj/zxfb/202512/t20251210_1962015.html) | 「50 城主要食品平均價格」本次沒找到 2026 年的發布 |
| CN | 农业农村部 农产品批发价格 200 指数 | 官方 | — | 頁面 | 否 | 免費 | 未查 | 未查 | 日 | 指數＋部分品項批發均價 | 待確認 | [澎湃轉載（二手）](https://m.thepaper.cn/newsDetail_forward_34247389) | 官方頁面本次沒找到；是批發價不是零售價 |
| TW | 全國單日平均糧價 | 官方開放資料 | https://data.gov.tw/dataset/87817 | JSON | 否 | 免費 | 政府資料開放授權條款第 1 版 | — | 日 | 五種米的零售價（元／公斤）、批發價 | **可用** | [data.gov.tw 87817](https://data.gov.tw/dataset/87817) | — |
| TW | 10 大類民生商品電子發票價格資訊 | 官方開放資料（國發會） | https://data.gov.tw/dataset/22933 | CSV | 否 | 免費 | 政府資料開放授權條款第 1 版 | — | 不定期（最後更新日期各鏡像不一） | 商品名稱＋最低、最高價 | 待確認（更新是否仍持續） | [data.gov.tw 22933](https://data.gov.tw/dataset/22933) | 來自賣場、超商電子發票 |
| TW | 臺北市公有零售市場行情 | 官方開放資料 | https://data.gov.tw/dataset/145841 | CSV（按月） | 否 | 免費 | 政府資料開放授權條款第 1 版 | — | 月檔（頁面寫每年更新） | 品項均價（元／台斤） | 可用 | [data.gov.tw 145841](https://data.gov.tw/dataset/145841) | 只有臺北市 |
| TW | 主計總處 總體統計資料庫（CPI） | 官方統計 | https://nstatdb.dgbas.gov.tw/dgbasall/webMain.aspx?k=dgmain | 頁面查詢 | 否 | 免費 | 未查 | 未查 | 月 | 指數 | 待確認（下載格式未確認） | [總體統計資料庫](https://nstatdb.dgbas.gov.tw/dgbasall/webMain.aspx?k=dgmain) | — |

### 2.8 潮流／戶外用品

| 地區 | 名稱 | 類型 | 網址 | 取得 | Key／登入 | 費用 | 條款 | robots.txt | 更新 | 粒度 | 建議 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| JP／TW | Uniqlo 官網（uniqlo.com/jp、/tw） | 官網定價 | https://www.uniqlo.com/ | 頁面 | 否 | 免費 | 未查 | 未確認（逾時） | 每季 | 單一商品（6 碼商品編號三地共用） | 待確認 | — | 本次打不開 |
| CN | 优衣库 中國官網 | 官網定價 | https://www.uniqlo.cn/ | 頁面 | 否 | 免費 | 未查 | **`User-Agent: *` 為 `Disallow: /`**（只允許 Google、Bing、百度、搜狗等） | 每季 | 單一商品 | **不建議**自動抓（只能手動） | [robots.txt](https://www.uniqlo.cn/robots.txt) | — |
| JP | Snow Peak 日本官網 | 官網定價 | https://www.snowpeak.co.jp/ | 頁面 | 否 | 免費 | 未查 | 只擋 `/limited/` 與測試頁 | 新品時 | 單一型號 | 待確認（條款） | [robots.txt](https://www.snowpeak.co.jp/robots.txt) | — |
| TW／CN | Snow Peak、mont-bell 官方站 | — | — | — | — | — | — | — | — | — | **未找到** | [Yahoo 奇摩購物 Snow Peak 品牌頁](https://tw.buy.yahoo.com/brands/41239159) | 找過 snowpeak.com.tw、snowpeak.com.cn、mont-bell 台灣與中國官網：搜尋都沒出現官方站。台灣可退而用 Yahoo、momo、PChome 的通路價 |
| JP | mont-bell 日本官方網購 | 官網定價 | https://webshop.montbell.jp/ | 頁面 | 否 | 免費 | 未查 | 未查 | — | 單一型號 | 待確認 | [webshop.montbell.jp](https://webshop.montbell.jp/storepickup/) | — |

---

## 三、三地都有、最好直接比的代表商品（13 項）

「已確認價」只寫本次實際打開官方頁看到的數字；其他寫「二手」或「未確認」。價格都是 2026-11-30 查到的，只當示例。

| # | 類別 | 商品（型號／規格） | 日本官方頁 | 中國大陸官方頁 | 台灣官方頁 | 2026-11-30 查到的價格 | 能不能自動抓 |
|---|---|---|---|---|---|---|---|
| 1 | 3C | iPhone 18 Pro 256GB | https://www.apple.com/jp/shop/buy-iphone/iphone-18-pro | https://www.apple.com.cn/shop/buy-iphone/iphone-18-pro | https://www.apple.com/tw/shop/buy-iphone/iphone-18-pro | JP 219,800 円（含稅）／CN 9,999 元（含增值稅）／TW NT$44,900（含稅與運費）—— 三地都**已確認** | 手動（Apple 條款禁止） |
| 2 | 3C | iPhone 18 Pro Max 256GB | 同上 | 同上 | 同上 | JP 239,800 円、TW NT$49,900 已確認；CN 頁面有 9,999／10,999 兩種價，但沒標哪個是 Pro Max（**不確定**） | 手動 |
| 3 | 3C | iPhone 18 Pro 1TB | 同上 | 同上 | 同上 | JP 324,800 円、TW NT$66,900 已確認；CN 15,499 元（同上，型號對應不確定） | 手動 |
| 4 | 3C | Sony WH-1000XM6（黑） | https://www.sony.jp/headphone/products/WH-1000XM6/ | https://www.sony.com.cn/ （產品頁未確認） | https://store.sony.com.tw/ （產品頁未確認） | JP ソニーストア 59,400 円（二手：搜尋摘錄）／TW 建議售價 13,900 元（二手：sogi）／CN 未找到 | 待確認 |
| 5 | 遊戲機 | Nintendo Switch 2（主機） | https://www.nintendo.com/jp/ （產品頁未確認） | 未確認有官方發售 | https://www.nintendo.com/tw/hardware/switch2/accessories/index.html （配件頁；主機價格頁未確認） | 二手：JP「日本語・国内専用」版調為 59,980 円、TW 2026-09-01 起 15,880 元 | 待確認。**日本有語言限定版與多語版兩種規格**，要選同規格比 |
| 6 | 車 | Toyota RAV4 HYBRID（最低與最高等級） | https://toyota.jp/rav4/grade/ | https://www.ftms.com.cn/ （403） | https://www.toyota.com.tw/showroom/RAV4/ | TW 104–149 萬（已確認）；JP 頁面只看到 5,700,000 円（等級不明）；CN 二手報導 16.98 萬起，區間說法互相矛盾 | 待確認。**三地世代、動力、配備可能不同**，要對規格表 |
| 7 | 食品 | 麥當勞 大麥克（單品） | 大麥克指數資料集 | 同左 | 同左 | 2026-07-01：JP 500 円／CN 26.5 元／TW 78 元（已確認） | 可用（CC BY 4.0） |
| 8 | 食品 | 白米（稉種／粳米，每公斤零售） | e-Stat 小売物価（米的指定銘柄） | 未找到官方零售價 | https://data.gov.tw/dataset/87817 | TW 有日更資料；JP 有月資料；CN 未找到 | 部分可用 |
| 9 | 車 | 汽油每公升（JP レギュラー／CN 92 號／TW 92 無鉛） | 資源エネルギー庁 週次調查 | 国家发改委＋各省限價 | https://data.gov.tw/dataset/6339 | 未逐一抄錄 | TW 可用；JP、CN 待確認。**辛烷值標準不同**（見第四節） |
| 10 | 潮流 | Uniqlo HEATTECH 極暖圓領 T 恤（長袖，男裝，同一 6 碼商品編號） | https://www.uniqlo.com/jp/ja/ | https://www.uniqlo.cn/ | https://www.uniqlo.com/tw/zh_TW/ | 未確認（官網打不開或 robots 擋）。二手：TW 原價 690 元 | 手動（CN robots 全擋） |
| 11 | 美妝 | SHISEIDO アルティミューン パワライジング セラム 50mL（台：紅妍超導循環肌活露） | https://www.shiseido.co.jp/ （產品頁未確認） | 未找到官方頁 | 未找到官方標價頁 | 二手：JP 15,180 円（含稅，零售與媒體） | 待確認 |
| 12 | 美妝 | SK-II Facial Treatment Essence 230mL（青春露／神仙水） | https://www.sk-ii.jp/ （產品網址未確認） | 未找到（sk-ii.com.cn 已停放出售） | https://www.sk-ii.com.tw/product/facial-treatment-essence （未標價） | 未確認 | 待確認 |
| 13 | 戶外 | Snow Peak チタンシングルマグ 450（型號 MG-143） | https://www.snowpeak.co.jp/ （產品頁未確認） | 未找到官方站 | 未找到官方站 | 未確認（型號在不同資料庫有 MG-143／MG-043R 兩種寫法） | 待確認 |

小結：**真正三地官方價都已確認的只有 iPhone 18 Pro（第 1 項）與大麥克（第 7 項）**。其他項要等條款確認或人工抄價。

---

## 四、比價要注意的口徑

1. **含稅或未稅**
   - 日本官網價多標「税込」（Apple、Toyota 都是含稅）；舊資料或 B2B 頁可能是「税抜」。消費稅標準 10%、食品 8%。
   - 中國大陸零售標價一般含增值稅（Apple 中國頁寫明「價格包含增值稅」）；汽車「指导价」含增值稅，但**不含车辆购置税**（10%，新能源減半）。
   - 台灣標價依法含營業稅 5%（Apple 台灣另寫含運費）。
   - 汽車：日本價不含保險、登錄費用、重量稅等；台灣價不含牌照稅、燃料費。要比「落地價」時三地另外加稅費，不能只比車價。
2. **匯率取哪一天**
   - 固定規則：用「價格查證當天」的匯率，並把匯率日期、來源一起存。
   - 建議主來源用 Frankfurter（三幣都有、免 key），台銀牌告當對照；不同來源相差可達百分之一以上（買賣價差）。
   - 中國的人民幣中間價**沒有 TWD**，TWD↔CNY 要用交叉匯率，要註明。
3. **規格或容量不同**
   - 同名不同規格：Switch 2 日本有「日本語・国内専用」與多語版；車型三地世代、動力（HYBRID／PHEV）、配備常不同；美妝的容量（50mL／75mL）與「國際航空版」不同。
   - 只比「型號＋容量＋顏色以外全部一致」的商品；不一致就換算單位價（每 mL、每公斤），並在畫面標「規格不同」。
   - 汽油：日本「レギュラー」、中國「92 號」、台灣「92 無鉛」的辛烷值標準不同（日本 JIS 規格與台灣、中國的 RON 標示不同，細節本次未逐條核對），只能當近似比較。
4. **定價 vs 實際售價**：日本家電、藥妝多是「オープン価格」，沒有官方建議價，只能比通路價；通路價天天變動、有點數回饋（樂天、Yahoo 的點數），要決定算不算點數。
5. **運費**：官網價有的含運（Apple 台灣），電商價常不含；比價時存「是否含運」欄位。
6. **保固**：同型號在不同地區保固期、是否全球保固不同（例如 Apple 的保固與 AppleCare 方案三地不同，本次未逐一確認）；跨境購買可能沒有當地保固，要在結論註明。
7. **補貼與優惠**：中國大陸有以舊換新補貼、新能源車購置稅減免；台灣有節能家電退稅、電動車牌照稅免徵；日本有電動車補助金與汽油價格補助（2026 年 3 月起超過 170 円的部分補助）。**官方定價不含補貼**，要另欄記錄。
8. **跨境購買另外的稅**：中國入境物品進口稅（行郵稅）13%／20%／50%（二手、現行性未確認），日本、台灣的入境免稅額也不同；「哪裡買比較便宜」要把這些算進去，第一版先不算，只標示。
9. **資料日期**：每個價格存「查證日期」；官方統計是月或季資料，有 1–2 個月延遲，不能和當天官網價直接混在同一張比較表裡。

---

## 五、建議的第一版範圍

**建議先做 4 類：匯率、3C 代表商品、油價、稅率表；食品先用大麥克＋米價。**

| 優先 | 類別 | 用哪些來源 | 為什麼可行 |
|---|---|---|---|
| 1 | 匯率 | Frankfurter API（主）＋臺灣銀行 CSV（對照） | 免 key、免費、條款明確允許；台銀 robots 允許 `/xrt`。其他所有比價都需要它 |
| 2 | 3C 代表商品 | Apple 三地官網（iPhone 18 Pro 各容量）＋ Sony、Nintendo 官網 | 同型號三地都有官方定價、都含稅，最容易比。**Apple 條款禁止機器抓**，所以做成「手動維護的價格表」（CSV：型號、地區、價格、含稅否、網址、查證日期），一季更新一次，程式只負責換匯和顯示 |
| 3 | 油價 | 中油開放資料（TW，可自動）、資源エネルギー庁（JP）、国家发改委公告（CN） | 生活感強、更新規律；台灣有正式開放資料。日本、中國先手動記錄，之後本機確認 robots 再決定要不要自動 |
| 4 | 稅率表 | 国税庁、税関、關務署 CSV、財政部稅務入口網、中國政府網 | 靜態資料，一年改一次，手動寫成表就好；是「含稅／未稅」換算的基礎 |
| 5 | 食品 | 大麥克指數（三地）、全國單日平均糧價（TW）、e-Stat 小売物価（JP） | 大麥克是唯一三地同規格、授權明確（CC BY 4.0）的食品資料 |

**第二版再做**
- 房：日本要先申請不動産情報ライブラリ API key；中國只有指數、台灣是單筆實價，三地口徑差很多，要先設計「比什麼」（每平方米價？指數漲幅？）。
- 車：新車價可手動放 2–3 款（RAV4 等），但要先對齊規格；二手車三地都沒有可靠可用的來源（カーセンサー停站中）。

**暫緩**
- 美妝／藥妝、潮流／戶外：日本可用 Yahoo!ショッピング API 拿通路價，但中國大陸沒有不用登入的合規來源，台灣電商條款還沒確認，三地湊不齊。
- 中國大陸電商（京東、淘寶、天貓）：依專案規則不建議。

**研究當時待決定的事**（記錄用；目前的做法見 `HOW-IT-WORKS.md`：人工價格每月更新、不申請任何 API key、匯率主來源用 Frankfurter）
1. 3C 價格表接受「手動維護、一季一次」嗎？（Apple 條款不允許自動抓）
2. 要不要申請日本 e-Stat appId、Yahoo! Client ID、不動産情報ライブラリ key？（都要用個人帳號註冊）
3. 匯率主來源用 Frankfurter（混合匯率）還是指定單一央行？
