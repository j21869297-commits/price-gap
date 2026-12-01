# 三地新聞來源清單（日本／中國大陸／台灣）

- 查證日期：全部為 2026-11-30（除非另註）。
- 機器可讀版：`sources/news-sources.csv`。CSV 比本表多 `region`、`verified_date` 兩欄（本表以分節表示地區、日期統一寫在這裡）；CSV 另有 `rss_status` 欄。GreatFire 在中國大陸的連線測試結果以本表「備註」為準，CSV `notes` 只放簡短摘要。
- 「RSS 狀態」另有 **不可用**：網址回 404 等錯誤（例：China Daily）、回應不是有效 RSS（例：36氪），或 robots.txt 不允許抓（例：NHK、Google ニュース／Google 新聞）。
- 查證方法：用 WebFetch 實際打開 RSS 網址與首頁；用 WebSearch 找官方說明頁。2026-11-30 另用本機 Python 實測（先讀 robots.txt，UA `info-gap/0.1 (personal research)`），結果見 `data/feed-check-2026-11-30.md`；表中標「本機實測」的即來自這份。
- 「RSS 狀態」說明：
  - **已確認**：2026-11-30 實際打開，是有效 RSS／Atom，且有當天或近日項目。
  - **可開但停更**／**可開但為空**：能開，但最新項目很舊或項目沒有內容，不建議用。
  - **未確認**：網址來自第三方目錄或官方舊公告，但本次無法打開（工具被拒、403、驗證頁）。之後要在本機用 Python 實際抓一次才能算確認。
  - **未找到**：本次打開首頁沒看到 RSS 連結（不代表一定沒有）。
  - **不確定**：本次沒有查到任何一手資訊。
- 本次工具限制：以下網域 WebFetch 直接拒絕連線，所以它們的 RSS 與條款都只能寫「未確認／不確定」：`nhk.or.jp`、`asahi.com`、`mainichi.jp`、`sankei.com`、`yomiuri.co.jp`、`ntv.co.jp`、`newsdig.tbs.co.jp`、`47news.jp`、`english.kyodonews.net`、`kyodonews.jp`。另外 `thepaper.cn`、`chinatimes.com`、`ptt.cc`、`dcard.tw`、`jiji.com/rss/` 回 403；`36kr.com` 回安全驗證頁。（其中朝日、NHK、中時、PTT、36氪 已在 2026-11-30 本機實測補上結果。）

---

## 日本（16）

| 名稱 | 類型 | 語言 | 網址 | RSS 網址 | RSS 狀態 | 公開 API | 需登入 | 條款對抓取的限制 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|
| NHK | 官方／公營（公共放送） | ja | https://www.nhk.or.jp/ | https://www.nhk.or.jp/rss/news/cat0.xml | 不可用（robots.txt 有 `Disallow: /*.xml$`；本機實測未請求 feed） | 不確定 | 不確定（2025 年起改為 NHK ONE，登入／確認機制未查證） | robots.txt 不允許抓 `.xml`（2026-11-30 本機實測） | info-gap 本機實測（data/feed-check-2026-11-30.md）、[feeder.co 目錄](https://feeder.co/ja/knowledge-base/popular-rss-feeds/)、[NHK ONE 說明](https://resemom.jp/release/prtimes/20250729/152500.html) | RSS 網址原本來自第三方目錄。新聞頁網域現為 `news.web.nhk`。GreatFire 測得 http://www.nhk.or.jp 在中國大陸可開（2026-11-29 測試，HTTPS 為間歇） [GreatFire](https://en.greatfire.org/www.nhk.or.jp) |
| 共同通信 | 通訊社（社團法人＋株式会社） | ja | https://www.kyodo.co.jp/ | — | 未找到（首頁未見 RSS） | 不確定 | 不確定 | 不確定 | [kyodo.co.jp](https://www.kyodo.co.jp/) | 首頁列出 47NEWS（加盟地方報入口）為關聯網站；47news.jp 本次無法連線。日文版公開 RSS 本次搜尋也沒找到；英文版見下一列 |
| 共同通信（英文版 Kyodo News） | 通訊社（英文） | en | https://english.kyodonews.net/ | https://english.kyodonews.net/list/feed/rss4kyodonews-fzone | 不可用（404；本機實測 2026-11-30，網址來自第三方目錄 FeedSpot，已失效） | 不確定 | 不確定 | 不確定 | [FeedSpot Kyodo News 目錄](https://rss.feedspot.com/kyodonews_rss_feeds/) | 查證日 2026-11-30。FeedSpot 其他 10 條（Japan、World 等）只列網頁，沒有 feed 網址。要在本機用 Python 實測一次 |
| 時事通信 | 通訊社（商業） | ja | https://www.jiji.com/ | https://www.jiji.com/rss/ranking.rdf | 已確認（RSS 1.0，存取排行，最新項 2026-11-30 16:29 JST） | 不確定 | 不確定 | 不確定（RSS 說明頁 `/rss/` 回 403） | [RSS 實測](https://www.jiji.com/rss/ranking.rdf) | 排行榜 feed，不是全部新聞。2026-11-30 再找其他公開 RSS（新着／速報、英文版 jen.jiji.com）：沒找到；jen.jiji.com 首頁無 RSS 連結。jiji.com robots.txt 對 `User-agent: *` 沒有擋 `/rss/`，但點名封鎖 ClaudeBot、Claude-User、GPTBot 等 AI 爬蟲 [robots.txt](https://www.jiji.com/robots.txt) |
| 朝日新聞 | 商業—報紙 | ja | https://www.asahi.com/ | https://www.asahi.com/rss/asahi/newsheadlines.rdf | 已確認（本機實測 HTTP 200、RSS 1.0、39 項，最新項 2026-11-30） | 不確定 | 不確定 | 不確定（未查到現行條款原文；robots.txt 允許） | info-gap 本機實測（data/feed-check-2026-11-30.md）、[Internet Watch 2004 開始 RSS 配信](https://internet.watch.impress.co.jp/cda/news/2004/03/01/2268.html)、[feeder.co 目錄](https://feeder.co/ja/discover/7fe1a832f5/asahi-com) | 2004 年報導指當時 RSS 免費提供；現行狀況不確定 |
| 読売新聞 | 商業—報紙 | ja | https://www.yomiuri.co.jp/ | — | 不確定（工具無法連線） | 不確定 | 不確定 | 不確定 | — | 本次完全無法查證，後續要在本機確認 |
| 毎日新聞 | 商業—報紙 | ja | https://mainichi.jp/ | — | 不確定（工具無法連線；搜尋也沒找到官方 RSS 一覽） | 不確定 | 不確定 | 不確定 | [搜尋結果：第三方說英文版無官方 feed](https://feeder.co/discover/85a2de56fa/mainichi-jp-english) | — |
| 日本経済新聞 | 商業—報紙（經濟） | ja | https://www.nikkei.com/ | 官方：未找到；第三方鏡像 https://assets.wor.jp/rss/rdf/nikkei/news.rdf | 官方未找到；第三方鏡像可開（非日經官方，不建議當正式來源） | 不確定 | 是（部分「会員限定記事」，有付費訂閱） | 頁尾有「利用規約」「記事利用」「著作権」頁，並寫「No reproduction without permission」 | [nikkei.com 首頁](https://www.nikkei.com/) | 條款細節未逐條讀，抓全文前要先讀「記事利用」頁 |
| 産経新聞 | 商業—報紙 | ja | https://www.sankei.com/ | — | 不確定（工具無法連線） | 不確定 | 不確定 | 不確定 | — | — |
| 東京新聞 | 商業—報紙（中日新聞社） | ja | https://www.tokyo-np.co.jp/ | — | 未找到（首頁未見 RSS） | 不確定 | 不確定 | 不確定 | [tokyo-np.co.jp](https://www.tokyo-np.co.jp/) | 頁尾著作權為中日新聞社 |
| 日本テレビ（日テレNEWS） | 商業—電視 | ja | https://news.ntv.co.jp/ | — | 不確定（工具無法連線） | 不確定 | 不確定 | 不確定 | — | — |
| TBS NEWS DIG | 商業—電視 | ja | https://newsdig.tbs.co.jp/ | — | 不確定（工具無法連線） | 不確定 | 不確定 | 不確定 | — | — |
| 東洋経済オンライン | 商業—網媒／雜誌 | ja | https://toyokeizai.net/ | https://toyokeizai.net/list/feed/rss | 已確認（RSS 2.0，最新項 2026-11-30） | 不確定 | 不確定 | 不確定 | [RSS 實測](https://toyokeizai.net/list/feed/rss) | `lastBuildDate` 比最新項目舊，格式小瑕疵 |
| Yahoo!ニュース | 平台／聚合 | ja | https://news.yahoo.co.jp/ | https://news.yahoo.co.jp/rss/topics/top-picks.xml（另有 categories／media 多條） | 已確認（RSS 2.0，最新項 2026-11-30） | 不確定 | 否（RSS 不需登入） | **RSS 僅限個人利用；禁止用來建置並公開網站／App；禁止再配信**；可能無預告停止 | [Yahoo!ニュース RSS 說明頁](https://news.yahoo.co.jp/rss) | 營運：LY Corporation。info-gap 若只在本機個人使用，是否落在「個人利用」範圍要使用者判斷 |
| LINE NEWS | 平台／聚合 | ja | https://news.line.me/ | — | 未找到（首頁未見 RSS） | 不確定 | 不確定（主要透過 LINE App 使用） | 不確定 | [news.line.me](https://news.line.me/) | © LY Corporation |
| Google ニュース（日本版） | 平台／聚合 | ja | https://news.google.com/?hl=ja&gl=JP&ceid=JP:ja | https://news.google.com/rss?hl=ja&gl=JP&ceid=JP:ja | 不可用（robots 禁止） | 不確定 | 否 | **feed 內文寫明：僅供在個人 feed reader 顯示、個人非商業使用，其他用途禁止**；robots.txt 對 `User-agent: *` 是 `Disallow: /`，不允許抓 /rss | info-gap 本機實測（data/feed-check-2026-11-30.md）、[robots.txt](https://news.google.com/robots.txt)、[RSS 實測](https://news.google.com/rss?hl=ja&gl=JP&ceid=JP:ja) | feed 本身能開（RSS 2.0，最新項 2026-11-30），但 robots 不允許自動抓。原本可用來看「各家怎麼下標題」，項目標題後綴為來源媒體名 |

## 中國大陸（15）

| 名稱 | 類型 | 語言 | 網址 | RSS 網址 | RSS 狀態 | 公開 API | 需登入 | 條款對抓取的限制 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|
| 新华社／新华网 | 官方（國家通訊社） | zh-Hans | https://www.news.cn/ | http://www.xinhuanet.com/politics/news_politics.xml | 可開但停更（最新項 2022-12-14，日期沒放在 `<pubDate>`） | 不確定 | 不確定 | 不確定 | [RSS 實測](http://www.xinhuanet.com/politics/news_politics.xml) | 現行主網域為 news.cn；本次未找到新版 RSS |
| 人民日报／人民网 | 官方（中共中央機關報） | zh-Hans | https://www.people.com.cn/ | http://www.people.com.cn/rss/politics.xml | 可開但停更（最新項 2025-06-05） | 不確定 | 不確定 | 頁尾：「人民网股份有限公司版权所有，未经书面授权禁止使用」 | [首頁頁尾](https://www.people.com.cn/)、[RSS 實測](http://www.people.com.cn/rss/politics.xml) | 頁尾另有「网站声明」「版权服务」頁，本次未讀全文 |
| 中央广播电视总台／央视网 | 官方（國家廣播電視） | zh-Hans | https://news.cctv.com/ | — | 未找到（新聞頻道首頁未見 RSS） | 不確定 | 不確定 | 不確定 | [news.cctv.com](https://news.cctv.com/) | — |
| 中国新闻社／中新网 | 官方（國家通訊社） | zh-Hans | https://www.chinanews.com.cn/ | https://www.chinanews.com.cn/rss/scroll-news.xml | 已確認（RSS 2.0「中新网即时新闻」，最新項 2026-11-30） | 不確定 | 不確定 | 不確定 | [RSS 實測](https://www.chinanews.com.cn/rss/scroll-news.xml) | 中國大陸來源中，本次唯一確認仍在更新的 RSS |
| 中国日报 China Daily | 官方（英文） | en | https://www.chinadaily.com.cn/ | http://www.chinadaily.com.cn/rss/china_rss.xml | 不可用（404） | 不確定 | 不確定 | 不確定 | [RSS 實測 404](http://www.chinadaily.com.cn/rss/china_rss.xml) | 對外英文媒體，可對照「對外 vs 對內」說法 |
| 环球时报／环球网 | 官方媒體系 | zh-Hans | https://www.huanqiu.com/ | — | 未找到（首頁未見 RSS） | 不確定 | 不確定 | 不確定 | [huanqiu.com 首頁](https://www.huanqiu.com/) | 首頁自稱「环球时报旗下网站」；營運公司：环球时报在线（北京）文化传播有限公司 |
| 财新网 | 商業—財經媒體 | zh-Hans | https://www.caixin.com/ | — | 未找到（首頁未見 RSS） | 不確定 | 部分內容需訂閱（首頁有「订阅／升级」「在线订阅」） | 不確定 | [caixin.com 首頁](https://www.caixin.com/) | — |
| 澎湃新闻 | 網媒 | zh-Hans | https://www.thepaper.cn/ | — | 不確定（工具 403） | 不確定 | 不確定 | 不確定 | — | 本次無法查證 |
| 新京报 | 報紙 | zh-Hans | https://www.bjnews.com.cn/ | — | 未找到（首頁未見 RSS） | 不確定 | 不確定 | 不確定 | [bjnews.com.cn](https://www.bjnews.com.cn/) | — |
| 界面新闻 | 商業—網媒（財經） | zh-Hans | https://www.jiemian.com/ | — | 未找到（首頁未見 RSS） | 不確定 | 不確定 | 不確定 | [jiemian.com](https://www.jiemian.com/) | 營運：上海界面财联社科技股份有限公司 |
| 36氪 | 商業—科技網媒 | zh-Hans | https://36kr.com/ | https://36kr.com/feed | 不可用（回應不是有效 RSS） | 不確定 | 不確定 | 不確定 | info-gap 本機實測（data/feed-check-2026-11-30.md）、[實測回驗證頁](https://36kr.com/feed) | WebFetch 回傳火山引擎安全驗證頁；本機實測 HTTP 200 但回應不是有效的 RSS（推測是驗證頁）。自動抓取會被反爬機制擋 |
| 新浪新闻 | 商業—入口網站 | zh-Hans | https://news.sina.com.cn/ | — | 未找到（首頁未見 RSS） | 不確定 | 否（首頁可看） | 不確定 | [news.sina.com.cn](https://news.sina.com.cn/) | © SINA Corporation |
| 今日头条 | 平台／聚合（演算法推薦） | zh-Hans | https://www.toutiao.com/ | — | 未找到 | 不確定 | 不確定 | 不確定 | [toutiao.com](https://www.toutiao.com/) | 網頁幾乎無靜態內容，主要靠 App |
| 百度热搜 | 平台（搜尋熱榜） | zh-Hans | https://top.baidu.com/board?tab=realtime | — | 未找到 | 不確定 | 否（實測不登入可看完整熱榜） | 不確定 | [實測](https://top.baidu.com/board?tab=realtime) | 適合當「中國大陸當天在關注什麼」的指標 |
| 微博热搜 | 平台（社群熱榜） | zh-Hans | https://s.weibo.com/top/summary | — | 未找到 | 不確定 | 實測會 302 轉到 `passport.weibo.com/visitor`（訪客驗證），未必能直接抓 | 不確定 | [實測](https://s.weibo.com/top/summary) | 微博 2026-09 MAU 5.51 億 |

## 台灣（15）

| 名稱 | 類型 | 語言 | 網址 | RSS 網址 | RSS 狀態 | 公開 API | 需登入 | 條款對抓取的限制 | 來源連結 | 備註 |
|---|---|---|---|---|---|---|---|---|---|---|
| 中央通訊社（中央社） | 官方／公營（國家通訊社） | zh-Hant | https://www.cna.com.tw/ | https://feeds.feedburner.com/rsscna/politics（另有 intworld、mainland、finance、technology、lifehealth、social、local、culture、sport、stars 共 11 條） | 已確認（politics，最新項 2026-11-30） | 不確定 | 否 | **RSS 限個人及非營利組織非商業使用；須註明「中央通訊社」；不得刪除電頭；RSS 只給標題、導言、連結，未經同意引用全文屬侵權** | [中央社 RSS 說明頁](https://www.cna.com.tw/about/rss.aspx) | GreatFire 測得 www.cna.com.tw 在中國大陸被封鎖（2026-10-04） [GreatFire](https://en.greatfire.org/www.cna.com.tw) |
| 公視新聞網（PTS） | 官方／公營（公共電視） | zh-Hant | https://news.pts.org.tw/ | https://news.pts.org.tw/xml/newsfeed.xml | 已確認（Atom，最新項 2026-11-30） | 不確定 | 否 | 不確定 | [RSS 實測](https://news.pts.org.tw/xml/newsfeed.xml) | author 欄全為空 |
| Rti 中央廣播電臺 | 官方／公營（國際廣播） | zh-Hant（另有多語） | https://www.rti.org.tw/ | https://www.rti.org.tw/rss | 已確認（RSS 2.0，最新項 2026-11-30） | 不確定 | 否 | 不確定 | [RSS 實測](https://www.rti.org.tw/rss) | 只確認中文 feed；其他語言版本未查 |
| 自由時報 | 商業—報紙 | zh-Hant | https://news.ltn.com.tw/ | https://news.ltn.com.tw/rss/all.xml | 已確認（RSS 2.0，最新項 2026-11-30） | 不確定 | 否 | 不確定（feed 內無條款文字；RSS 說明頁 404） | [RSS 實測](https://news.ltn.com.tw/rss/all.xml) | GreatFire 測得 news.ltn.com.tw 在中國大陸被封鎖（2026-10-12） [GreatFire](https://en.greatfire.org/news.ltn.com.tw) |
| 聯合新聞網（udn） | 商業—報紙／網 | zh-Hant | https://udn.com/ | https://udn.com/rssfeed/news/2/6638?ch=news | 可開但為空（項目無標題、日期為 1970） | 不確定 | 不確定 | 不確定 | [RSS 實測](https://udn.com/rssfeed/news/2/6638?ch=news) | 要另找可用 feed；RSS 一覽頁 `/rssfeed/lists/2` 404 |
| 中時新聞網 | 商業—報紙／網 | zh-Hant | https://www.chinatimes.com/ | https://www.chinatimes.com/rss/realtimenews.xml | 不可用（404） | 不確定 | 不確定 | 不確定（robots.txt 允許） | info-gap 本機實測（data/feed-check-2026-11-30.md） | WebFetch 回 403；本機實測回 404，網址可能已失效，要另找 feed |
| TVBS 新聞 | 商業—電視 | zh-Hant | https://news.tvbs.com.tw/ | — | 不確定（試過的網址 404） | 不確定 | 不確定 | 不確定 | [Reuters DNR 2026 台灣頁](https://reutersinstitute.politics.ox.ac.uk/digital-news-report/2026/taiwan) | 路透 DNR 2026：TVBS 為台灣數位新聞使用第一（31%） |
| 三立新聞網（SETN） | 商業—電視 | zh-Hant | https://www.setn.com/ | — | 未找到（`/rss.aspx` 回傳的是首頁 HTML） | 不確定 | 否 | 不確定（頁尾只有隱私權聲明與自律守則連結） | [實測](https://www.setn.com/rss.aspx) | — |
| ETtoday 新聞雲 | 商業—網媒 | zh-Hant | https://www.ettoday.net/ | https://feeds.feedburner.com/ettoday/realtime | 已確認（最新項 2026-11-30；pubDate 格式不標準） | 不確定 | 否 | 不確定 | [RSS 實測](https://feeds.feedburner.com/ettoday/realtime) | 解析日期要容錯 |
| 報導者 | 非營利—網媒 | zh-Hant | https://www.twreporter.org/ | https://public.twreporter.org/rss/twreporter-rss.xml（舊址 /a/rss2.xml 會 301 轉過來） | 已確認（最新項 Sat, 28 Nov 2026 16:00:00 GMT＝台灣時間 2026-11-29 00:00） | 不確定 | 否 | feed 標示授權 **CC BY-NC-ND 3.0**（非商業、不可改作、須標示） | [RSS 實測](https://public.twreporter.org/rss/twreporter-rss.xml) | 深度報導，更新頻率低 |
| Yahoo奇摩新聞 | 平台／聚合 | zh-Hant | https://tw.news.yahoo.com/ | https://tw.news.yahoo.com/rss/ | 已確認（RSS 2.0，最新項 2026-11-30） | 不確定 | 否 | feed 只有「Copyright (c) 2026 Yahoo! Inc. All rights reserved.」；正式條款未查 → 不確定 | [RSS 實測](https://tw.news.yahoo.com/rss/) | — |
| LINE TODAY | 平台／聚合 | zh-Hant | https://today.line.me/tw/ | — | 未找到（首頁未見 RSS） | 不確定 | 否（網頁版可看） | 不確定（頁尾有服務條款，未讀全文） | [today.line.me](https://today.line.me/tw/v3/tab) | © LINE Plus Corporation |
| Google 新聞（台灣版） | 平台／聚合 | zh-Hant | https://news.google.com/?hl=zh-TW&gl=TW&ceid=TW:zh-Hant | https://news.google.com/rss?hl=zh-TW&gl=TW&ceid=TW:zh-Hant | 不可用（robots 禁止） | 不確定 | 否 | **已確認**：feed 版權文字寫明僅供在個人 feed reader 顯示、個人非商業使用（personal feed reader for personal, non-commercial use）；robots.txt 對 `User-agent: *` 是 `Disallow: /`，不允許抓 /rss | info-gap 本機實測（data/feed-check-2026-11-30.md）、[robots.txt](https://news.google.com/robots.txt)、[RSS 實測](https://news.google.com/rss?hl=zh-TW&gl=TW&ceid=TW:zh-Hant) | feed 本身能開（RSS 2.0，最新項 2026-11-30），但 robots 不允許自動抓 |
| PTT | 論壇（BBS） | zh-Hant | https://www.ptt.cc/bbs/ | https://www.ptt.cc/atom/Gossiping.xml（各板 atom） | 已確認（本機實測 HTTP 200、Atom、20 項，最新項 2026-11-30；用 UA `info-gap/0.1 (personal research)` 可開） | 不確定 | atom feed 不需登入（本機實測）；網頁版是否有年齡確認：不確定 | 不確定（robots.txt 允許） | info-gap 本機實測（data/feed-check-2026-11-30.md） | WebFetch 回 403，本機 Python 可開。GreatFire 測得 www.ptt.cc 在中國大陸被封鎖（2026-10-10） [GreatFire](https://en.greatfire.org/www.ptt.cc) |
| Dcard | 論壇 | zh-Hant | https://www.dcard.tw/ | — | 不確定（403） | 不確定 | 不確定 | 不確定 | — | GreatFire 測得 www.dcard.tw 在中國大陸自 2014-11-16 起被封鎖（2026-10-19 測試） [GreatFire](https://en.greatfire.org/www.dcard.tw) |

---

## 小結

| 地區 | 來源數 | RSS 已確認 | 可開但停更／為空 | 未確認 | 不可用 | 未找到 | 不確定 |
|---|---|---|---|---|---|---|---|
| 日本 | 16 | 4（時事、朝日、東洋経済、Yahoo!ニュース） | 0 | 0 | 3（NHK、Google ニュース：robots 禁止；共同英文版：404） | 4（共同日文、日経官方、東京新聞、LINE NEWS） | 5（読売、毎日、産経、日テレ、TBS） |
| 中國大陸 | 15 | 1（中新网） | 2（新华网、人民网） | 0 | 2（China Daily 404、36氪 非有效 RSS） | 9（央视网、环球网、财新、新京报、界面、新浪、今日头条、百度热搜、微博热搜） | 1（澎湃） |
| 台灣 | 15 | 8（中央社、公視、Rti、自由時報、ETtoday、報導者、Yahoo奇摩新聞、PTT） | 1（udn） | 0 | 2（中時 404、Google 新聞台灣版 robots 禁止） | 2（三立、LINE TODAY） | 2（TVBS、Dcard） |

各列合計：日本 4+0+0+3+4+5＝16；中國大陸 1+2+0+2+9+1＝15；台灣 8+1+0+2+2+2＝15。總計 46。

## 給 pipeline 的注意事項

0. **robots.txt**：每次抓之前先讀 robots.txt。NHK（`Disallow: /*.xml$`）與 Google ニュース／Google 新聞（`User-agent: *` 為 `Disallow: /`）都不允許抓 RSS，已改為「不可用」，pipeline 不要抓。
1. **條款**：Yahoo!ニュース、Google ニュース、中央社 RSS 都明寫限個人／非商業使用；報導者為 CC BY-NC-ND。info-gap 目前是本機個人工具，只存標題＋連結＋日期最安全；不要存全文、不要公開再發布。
2. **中國大陸 RSS 很少**：只有中新网確認可用。其他來源要靠網頁抓取，條款大多不確定，且有反爬（36氪）或訪客驗證（微博）。是否抓網頁要先問使用者。
3. **日本多家網域本次無法查證**（見最上方工具限制），要在本機用 Python 實際請求一次再更新本表。朝日已在 2026-11-30 本機實測確認；共同英文版 feed（`english.kyodonews.net/list/feed/rss4kyodonews-fzone`）本機實測 404，已改不可用，官網現行 feed 待找。
