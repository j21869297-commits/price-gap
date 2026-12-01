"""常見外國人名／地名／機構的譯名對照（日文片假名、台灣譯名、中國大陸譯名、英文）。

只用在「便宜的候選篩選」：標題裡出現表中任一寫法，就加一個實體特徵（例如 &trump），
讓「トランプ」「川普」「特朗普」「Trump」可以互相找到。不會直接判定配對，配對仍由 claude 確認。

收錄原則：只收譯名固定、不容易誤判的寫法；單一個字或常見詞（例如「タイ」「マスク」「米」「俄」）不收。
"""

from __future__ import annotations

import re
import unicodedata

from .hanconv import to_canonical

# (實體 id, 寫法…)。中文寫法同時給台灣與中國大陸常用譯名；比對前都會轉成統一字形。
ENTITIES: tuple[tuple[str, tuple[str, ...]], ...] = (
    # 人物
    ("trump", ("トランプ", "川普", "特朗普", "trump")),
    ("biden", ("バイデン", "拜登", "biden")),
    ("putin", ("プーチン", "普丁", "普京", "putin")),
    ("zelensky", ("ゼレンスキー", "澤倫斯基", "泽连斯基", "zelensky", "zelenskyy")),
    ("macron", ("マクロン", "馬克宏", "马克龙", "macron")),
    ("starmer", ("スターマー", "施凱爾", "斯塔默", "starmer")),
    ("netanyahu", ("ネタニヤフ", "納坦雅胡", "内塔尼亚胡", "netanyahu")),
    ("modi", ("モディ", "莫迪", "modi")),
    ("rubio", ("ルビオ", "盧比歐", "鲁比奥", "rubio")),
    ("musk", ("イーロン・マスク", "マスク氏", "馬斯克", "马斯克", "musk")),
    ("duterte", ("ドゥテルテ", "杜特蒂", "杜特尔特", "duterte")),
    # 國家／地區
    ("usa", ("アメリカ", "米国", "美國", "美国")),
    ("russia", ("ロシア", "俄羅斯", "俄罗斯", "russia")),
    ("ukraine", ("ウクライナ", "烏克蘭", "乌克兰", "ukraine")),
    ("north-korea", ("北朝鮮", "北韓", "朝鲜")),
    ("israel", ("イスラエル", "以色列", "israel")),
    ("iran", ("イラン", "伊朗", "iran")),
    ("gaza", ("ガザ", "加薩", "加沙", "gaza")),
    ("hamas", ("ハマス", "哈瑪斯", "哈马斯", "hamas")),
    ("philippines", ("フィリピン", "菲律賓", "菲律宾", "philippines")),
    ("vietnam", ("ベトナム", "越南", "vietnam")),
    ("indonesia", ("インドネシア", "印尼", "印度尼西亚", "indonesia")),
    ("malaysia", ("マレーシア", "馬來西亞", "马来西亚", "malaysia")),
    ("singapore", ("シンガポール", "新加坡", "singapore")),
    ("australia", ("オーストラリア", "澳洲", "澳大利亚", "australia")),
    ("germany", ("ドイツ", "德國", "德国", "germany")),
    ("france", ("フランス", "法國", "法国", "france")),
    ("uk", ("イギリス", "英國", "英国")),
    ("spain", ("スペイン", "西班牙", "spain")),
    ("italy", ("イタリア", "義大利", "意大利", "italy")),
    ("canada", ("カナダ", "加拿大", "canada")),
    ("brazil", ("ブラジル", "巴西", "brazil")),
    ("mexico", ("メキシコ", "墨西哥", "mexico")),
    ("saudi", ("サウジアラビア", "サウジ", "沙烏地阿拉伯", "沙烏地", "沙特阿拉伯", "沙特")),
    ("turkey", ("トルコ", "土耳其")),
    # 城市
    ("washington", ("ワシントン", "華盛頓", "华盛顿", "washington")),
    ("new-york", ("ニューヨーク", "紐約", "纽约")),
    ("moscow", ("モスクワ", "莫斯科", "moscow")),
    ("seoul", ("ソウル", "首爾", "首尔", "seoul")),
    ("kyiv", ("キーウ", "キエフ", "基輔", "基辅", "kyiv")),
    ("london", ("ロンドン", "倫敦", "伦敦", "london")),
    ("paris", ("パリ", "巴黎", "paris")),
    # 企業／機構／活動
    ("nvidia", ("エヌビディア", "輝達", "英伟达", "nvidia")),
    ("tesla", ("テスラ", "特斯拉", "tesla")),
    ("google", ("グーグル", "谷歌", "google")),
    ("ebola", ("エボラ", "伊波拉", "埃博拉", "ebola")),
    ("nobel", ("ノーベル", "諾貝爾", "诺贝尔", "nobel")),
    ("olympics", ("オリンピック", "五輪", "奧運", "奥运", "olympic")),
)


def _norm(text: str) -> str:
    return to_canonical(unicodedata.normalize("NFKC", text).lower())


def _matcher(form: str):
    f = _norm(form)
    if f.isascii():  # 英文寫法要整個字相符（可加複數 s），避免 modi 命中 commodity
        pat = re.compile(r"(?<![a-z])" + re.escape(f) + r"s?(?![a-z])")
        return lambda t: pat.search(t) is not None
    return lambda t: f in t


_FORMS = tuple((eid, _matcher(form)) for eid, forms in ENTITIES for form in forms)


def entity_ids(title: str) -> set[str]:
    t = _norm(title)
    return {eid for eid, match in _FORMS if match(t)}


def entity_tokens(title: str) -> list[str]:
    return sorted("&" + eid for eid in entity_ids(title))
