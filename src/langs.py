"""글로벌 3개국 버전(ko / zh / en) 언어 프로필 · 로컬라이즈 문구 · 서양 점성술 규칙.

- ko : 🇰🇷 한국  12띠 (오늘의 띠별 운세) — 기존 동작 그대로
- zh : 🇨🇳 중국  十二生肖 (今日生肖运势) — 简体中文 (60갑자 일진 · 12띠 전통 상성 기반)
- en : 🇺🇸 미국  12별자리 (TODAY'S ZODIAC) — English (요일 지배 행성 + 일진 천간 오행 → 4원소 상성 기반)

이 모듈은 models.py 보다 먼저(의존 없이) 쓸 수 있게 순수 데이터와 날짜/문구 유틸만 둔다.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from . import langs_banks as banks

LANG_KEYS: tuple[str, ...] = ("ko", "zh", "en")
LANG_LABELS: dict[str, str] = {
    "ko": "🇰🇷 한국 (12띠)",
    "zh": "🇨🇳 중국 (十二生肖)",
    "en": "🇺🇸 미국 (Zodiac)",
}
LANG_HTML_TITLES: dict[str, str] = {
    "ko": "띠별 운세 쇼츠 스튜디오 · 오늘의 띠별 운세",
    "zh": "生肖运势短视频工作室 · 今日生肖运势",
    "en": "Zodiac Shorts Studio · Today's Zodiac",
}


def normalize_lang(lang: str | None) -> str:
    key = str(lang or "ko").strip().lower()
    if key in ("kr", "korean", "한국", "한국어"):
        return "ko"
    if key in ("cn", "zh-cn", "zh_cn", "chinese", "중국", "중국어", "中文"):
        return "zh"
    if key in ("us", "en-us", "en_us", "english", "미국", "미국어", "영어"):
        return "en"
    return key if key in LANG_KEYS else "ko"


# --------------------------------------------------------------------------- #
# 요일 · 날짜 표기
# --------------------------------------------------------------------------- #
WEEKDAY_NAMES: dict[str, tuple[str, ...]] = {
    # index 0=월요일 ... 6=일요일
    "ko": ("월", "화", "수", "목", "금", "토", "일"),
    "zh": ("一", "二", "三", "四", "五", "六", "日"),
    "en": ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"),
}
WEEKDAY_LONG_EN: tuple[str, ...] = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MONTH_SHORT_EN: tuple[str, ...] = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
MONTH_LONG_EN: tuple[str, ...] = (
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
)


def weekday_name(d: date, lang: str = "ko") -> str:
    lang = normalize_lang(lang)
    if lang == "zh":
        return f"星期{WEEKDAY_NAMES['zh'][d.weekday()]}"
    if lang == "en":
        return WEEKDAY_NAMES["en"][d.weekday()]
    return f"{WEEKDAY_NAMES['ko'][d.weekday()]}요일"


def format_date_label(d: date, lang: str = "ko") -> str:
    """카드 배지·제목용 짧은 날짜: ko '12월 20일 일요일' / zh '12月20日 星期日' / en 'Dec 20 · Sun'."""
    lang = normalize_lang(lang)
    if lang == "zh":
        return f"{d.month}月{d.day}日 星期{WEEKDAY_NAMES['zh'][d.weekday()]}"
    if lang == "en":
        return f"{MONTH_SHORT_EN[d.month - 1]} {d.day} · {WEEKDAY_NAMES['en'][d.weekday()]}"
    return f"{d.month}월 {d.day}일 {WEEKDAY_NAMES['ko'][d.weekday()]}요일"


def format_date_long(d: date, lang: str = "ko") -> str:
    """나레이션·설명문용 긴 날짜: en 'Sunday, December 20'."""
    lang = normalize_lang(lang)
    if lang == "en":
        return f"{WEEKDAY_LONG_EN[d.weekday()]}, {MONTH_LONG_EN[d.month - 1]} {d.day}"
    return format_date_label(d, lang)


# --------------------------------------------------------------------------- #
# 오행 표기 (동아시아 5행 — ko/zh 12띠 버전, en은 4원소로 변환)
# --------------------------------------------------------------------------- #
ELEMENT_LABELS: dict[str, dict[str, str]] = {
    "ko": {"wood": "목(木)", "fire": "화(火)", "earth": "토(土)", "metal": "금(金)", "water": "수(水)"},
    "zh": {"wood": "木", "fire": "火", "earth": "土", "metal": "金", "water": "水"},
    "en": {"wood": "Wood", "fire": "Fire", "earth": "Earth", "metal": "Metal", "water": "Water"},
}
ELEMENT_NAMES: dict[str, dict[str, str]] = {
    "ko": {"wood": "나무", "fire": "불", "earth": "흙", "metal": "쇠", "water": "물"},
    "zh": {"wood": "木", "fire": "火", "earth": "土", "metal": "金", "water": "水"},
    "en": {"wood": "Wood", "fire": "Fire", "earth": "Earth", "metal": "Metal", "water": "Water"},
}

# --------------------------------------------------------------------------- #
# 12띠 (ko/zh 공통 지지 인덱스 0=자(쥐) … 11=해(돼지))
# --------------------------------------------------------------------------- #
ZH_ZODIAC_NAMES: tuple[str, ...] = ("鼠", "牛", "虎", "兔", "龙", "蛇", "马", "羊", "猴", "鸡", "狗", "猪")
ZH_BRANCHES: tuple[str, ...] = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")
ZH_STEMS: tuple[str, ...] = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")

# --------------------------------------------------------------------------- #
# 미국 12별자리 (Western Zodiac) — 원소(fire/earth/air/water)
# --------------------------------------------------------------------------- #
WESTERN_ELEMENTS: tuple[str, ...] = ("fire", "earth", "air", "water")
WESTERN_ELEMENT_EN: dict[str, str] = {"fire": "Fire", "earth": "Earth", "air": "Air", "water": "Water"}
WESTERN_ELEMENT_KO: dict[str, str] = {"fire": "불", "earth": "흙", "air": "공기", "water": "물"}
WESTERN_ELEMENT_ZH: dict[str, str] = {"fire": "火", "earth": "土", "air": "风", "water": "水"}

# (key, English name, date range, start (month, day), end (month, day), element)
WESTERN_SIGNS: tuple[dict[str, Any], ...] = (
    {"key": "aries", "name": "Aries", "range": "Mar 21 – Apr 19", "start": (3, 21), "end": (4, 19), "element": "fire"},
    {"key": "taurus", "name": "Taurus", "range": "Apr 20 – May 20", "start": (4, 20), "end": (5, 20), "element": "earth"},
    {"key": "gemini", "name": "Gemini", "range": "May 21 – Jun 20", "start": (5, 21), "end": (6, 20), "element": "air"},
    {"key": "cancer", "name": "Cancer", "range": "Jun 21 – Jul 22", "start": (6, 21), "end": (7, 22), "element": "water"},
    {"key": "leo", "name": "Leo", "range": "Jul 23 – Aug 22", "start": (7, 23), "end": (8, 22), "element": "fire"},
    {"key": "virgo", "name": "Virgo", "range": "Aug 23 – Sep 22", "start": (8, 23), "end": (9, 22), "element": "earth"},
    {"key": "libra", "name": "Libra", "range": "Sep 23 – Oct 22", "start": (9, 23), "end": (10, 22), "element": "air"},
    {"key": "scorpio", "name": "Scorpio", "range": "Oct 23 – Nov 21", "start": (10, 23), "end": (11, 21), "element": "water"},
    {"key": "sagittarius", "name": "Sagittarius", "range": "Nov 22 – Dec 21", "start": (11, 22), "end": (12, 21), "element": "fire"},
    {"key": "capricorn", "name": "Capricorn", "range": "Dec 22 – Jan 19", "start": (12, 22), "end": (1, 19), "element": "earth"},
    {"key": "aquarius", "name": "Aquarius", "range": "Jan 20 – Feb 18", "start": (1, 20), "end": (2, 18), "element": "air"},
    {"key": "pisces", "name": "Pisces", "range": "Feb 19 – Mar 20", "start": (2, 19), "end": (3, 20), "element": "water"},
)
WESTERN_SIGN_BY_KEY: dict[str, dict[str, Any]] = {s["key"]: s for s in WESTERN_SIGNS}

# 요일 지배 행성 (월=0 … 일=6) — 행성의 별자리/원소
WEEKDAY_RULERS: tuple[str, ...] = ("moon", "mars", "mercury", "jupiter", "venus", "saturn", "sun")
PLANETS: dict[str, dict[str, str]] = {
    "sun": {"en": "Sun", "ko": "태양", "zh": "太阳", "sign": "leo", "element": "fire"},
    "moon": {"en": "Moon", "ko": "달", "zh": "月亮", "sign": "cancer", "element": "water"},
    "mars": {"en": "Mars", "ko": "화성", "zh": "火星", "sign": "aries", "element": "fire"},
    "mercury": {"en": "Mercury", "ko": "수성", "zh": "水星", "sign": "gemini", "element": "air"},
    "jupiter": {"en": "Jupiter", "ko": "목성", "zh": "木星", "sign": "sagittarius", "element": "fire"},
    "venus": {"en": "Venus", "ko": "금성", "zh": "金星", "sign": "taurus", "element": "earth"},
    "saturn": {"en": "Saturn", "ko": "토성", "zh": "土星", "sign": "capricorn", "element": "earth"},
}
# 천간 오행(5행) → 웨스턴 4원소
STEM_TO_WESTERN: dict[str, str] = {
    "wood": "earth", "fire": "fire", "earth": "earth", "metal": "air", "water": "water",
}
# 웨스턴 원소 상성: 상생(친화) / 상극(충돌)
WESTERN_ALLIES: dict[str, str] = {"fire": "air", "air": "fire", "earth": "water", "water": "earth"}
WESTERN_CONFLICTS: dict[str, str] = {"fire": "water", "water": "fire", "earth": "air", "air": "earth"}


def day_vibe(target: date, stem_element: str) -> dict[str, Any]:
    """그날의 웨스턴 데일리 테마(요일 지배 원소 + 일진 천간 오행 → 4원소).

    예) 2026-12-20(일요일, 戊辰 土일): 요일 지배 태양=Fire, 일진 오행 土=Earth → 'Fire & Earth Vibe'
    """
    planet_key = WEEKDAY_RULERS[target.weekday()]
    planet = PLANETS[planet_key]
    w_el = planet["element"]
    d_el = STEM_TO_WESTERN.get(stem_element, "earth")
    els = [w_el] + ([d_el] if d_el != w_el else [])
    short = " & ".join(WESTERN_ELEMENT_EN[e] for e in els)
    spoken = " and ".join(WESTERN_ELEMENT_EN[e] for e in els)
    return {
        "planet_key": planet_key,
        "planet_en": planet["en"],
        "planet_ko": planet["ko"],
        "planet_zh": planet["zh"],
        "planet_sign_key": planet["sign"],
        "planet_sign_name": WESTERN_SIGN_BY_KEY[planet["sign"]]["name"],
        "weekday_element": w_el,
        "day_element": d_el,
        "elements": els,
        "short": short,
        "spoken": spoken,
        "vibe": f"{short} Vibe",
    }


def western_relation_info(category: str, sign_element: str) -> dict[str, str]:
    """(카테고리, 별자리 원소) → 영어 관계 이름·근거·한 줄 해설."""
    el = WESTERN_ELEMENT_EN[sign_element]
    if category == "trine":
        return {
            "relation": "trine",
            "label": f"{el} trine",
            "summary": f"Your {el} element matches today's energy — momentum is on your side.",
            "help": "Same element as today's day element — a lucky, flowing day (Great)",
        }
    if category == "boost":
        return {
            "relation": "boost",
            "label": f"{el} boost",
            "summary": f"The ruling planet lifts your {el} energy today — confidence comes easily.",
            "help": "Matches the weekday ruler's element — an energized day (Great)",
        }
    if category == "flow":
        return {
            "relation": "flow",
            "label": f"{el} flow",
            "summary": f"A supportive element smooths your day — steady progress and good talks.",
            "help": "Compatible element with today's energy — a balanced, supportive day (Steady)",
        }
    if category == "clash":
        return {
            "relation": "clash",
            "label": f"{el} clash",
            "summary": f"Your element meets a little resistance today — slow down and double-check plans.",
            "help": "Opposite element to today's energy — a day to go slow and stay mindful (Careful)",
        }
    return {
        "relation": "neutral",
        "label": f"{el} balance",
        "summary": f"A calm, neutral day — keep your routine and don't force things.",
        "help": "Neutral element today — an ordinary, steady day (Steady)",
    }


# --------------------------------------------------------------------------- #
# 중국어 상성 표기
# --------------------------------------------------------------------------- #
ZH_REL_NAMES: dict[str, str] = {
    "same": "本命日", "yukhap": "六合", "samhap": "三合", "chung": "相冲",
    "hyeong": "相刑", "hae": "相害", "pa": "相破", "pyeong": "平",
}
ZH_REL_SUMMARIES: dict[str, str] = {
    "same": "今日地支与你的生肖相同，气场与存在感十足的一天",
    "yukhap": "与今日气场如挚友般契合，贵人相助、合作顺利",
    "samhap": "三方气运汇聚，行动力与成果都容易跟上",
    "chung": "气场正冲，容易言语失误、奔波或冲动决定，宜多留意",
    "hyeong": "气场略有摩擦，容易因小事误会或身体、约期需多留心",
    "hae": "气场略有不合，小心误会与口舌，重要约定多确认",
    "pa": "气场稍有小破，行程、开销留点余地为好",
    "pyeong": "与今日气场平和无冲，适合按部就班收拾手头的事",
}
ZH_REL_HELP: dict[str, str] = {
    "same": "本命日 — 今日地支与你的生肖相同",
    "yukhap": "六合 — 与今日气场如挚友般契合的关系 (子丑·寅亥·卯戌·辰酉·巳申·午未)",
    "samhap": "三合 — 三方气运汇聚的关系 (申子辰·亥卯未·寅午戌·巳酉丑)",
    "chung": "相冲 — 气场正面相撞的关系 (子午·丑未·寅申·卯酉·辰戌·巳亥)",
    "hyeong": "相刑 — 气场互相摩擦、容易敏感的关系 (子卯·寅巳申·丑戌未 等)",
    "hae": "相害 — 气场不合、容易误会的关系 (子未·丑午·寅巳·卯辰·申亥·酉戌)",
    "pa": "相破 — 气场稍有破绽的关系 (子酉·丑辰·寅亥·卯午·巳戌·未申)",
    "pyeong": "平 — 平和无冲的普通关系",
}

WESTERN_REL_ORDER: tuple[str, ...] = ("trine", "boost", "flow", "clash", "neutral")


# --------------------------------------------------------------------------- #
# 등급 · 범례 (언어별)
# --------------------------------------------------------------------------- #
LANG_GRADES: dict[str, dict[str, str]] = {
    "ko": {"○": "대길", "△": "무난", "!": "조심"},
    "zh": {"○": "大吉", "△": "平稳", "!": "注意"},
    "en": {"○": "Great", "△": "Steady", "!": "Careful"},
}
LANG_LEGEND: dict[str, tuple[str, str, str]] = {
    "ko": ("대길(합·내 띠 날)", "무난(평·파)", "조심(충·형·해)"),
    "zh": ("大吉(合·本命)", "平稳(平·破)", "注意(冲·刑·害)"),
    "en": ("Great (Lucky)", "Steady (Balanced)", "Careful (Mindful)"),
}

# --------------------------------------------------------------------------- #
# 테마 content 기본값 (언어별) — renderer.py 와 웹 스튜디오가 같은 문구를 쓴다
# --------------------------------------------------------------------------- #
LANG_CONTENT: dict[str, dict[str, Any]] = {
    "ko": {
        "title": "오늘의 띠별 운세",
        "date_badge_format": "{date_label} · {ganji_label}",
        "date_badge_format_plain": "{date_label}",
        "years_format": "short",
        "year_suffix": "년생",
        "cta_text": "내 띠 찾으면 두 번 톡톡! 복 받아 가세요 ♥",
        "cta_emphasis": "두 번 톡톡! 복 받아 가세요",
        "notice_text": "오늘과 내 띠의 전통 풀이 · 출생년도는 입춘 이후 기준",
        "intro_title": "오늘의 일진",
        "intro_big_line": "{ganji_name}일 · {animal}의 날",
        "intro_chip": "천간 오행 · {element_label} {element_name} 기운",
        "intro_tip_title": "오늘의 한 줄 팁",
        "intro_best_label": "오늘 특히 좋은 띠",
        "intro_subtitle": "12띠의 오늘 운세를 하나씩 짚어드립니다",
        "intro_hint": "좋아요·구독하고 내일 운세도 받아보세요",
        "intro_strip_label": "이어서 12띠 운세가 이어집니다",
        "outro_line1": "오늘의 운세는 어떠셨나요?",
        "outro_line2": "내일도 좋은 기운 가득하세요!",
        "outro_cta": "좋아요 · 구독 · 알림 설정",
        "outro_footer": "내일 다시 만나요!",
        "legend_good": "대길(합·내 띠 날)",
        "legend_neutral": "무난(평·파)",
        "legend_caution": "조심(충·형·해)",
    },
    "zh": {
        "title": "今日生肖运势",
        "date_badge_format": "{date_label} · {ganji_label}",
        "date_badge_format_plain": "{date_label}",
        "years_format": "short",
        "year_suffix": "年生",
        "cta_text": "找到你的生肖双击接福 ♥",
        "cta_emphasis": "双击接福",
        "notice_text": "每日生肖运势 · 出生年份以立春为界 · 仅供娱乐参考",
        "intro_title": "今日干支",
        "intro_big_line": "{ganji_hanja}日 · {animal}日",
        "intro_chip": "天干五行 · {element_name}气",
        "intro_tip_title": "今日小贴士",
        "intro_best_label": "今日运势最旺生肖",
        "intro_subtitle": "十二生肖今日运势逐一解析",
        "intro_hint": "点赞订阅 · 明天继续看你的生肖运势",
        "intro_strip_label": "接下来是十二生肖运势",
        "outro_line1": "今天的运势怎么样？",
        "outro_line2": "祝你明天好运满满！",
        "outro_cta": "点赞 · 订阅 · 开启通知",
        "outro_footer": "明天见！",
        "legend_good": "大吉(合·本命)",
        "legend_neutral": "平稳(平·破)",
        "legend_caution": "注意(冲·刑·害)",
    },
    "en": {
        "title": "TODAY'S ZODIAC",
        "date_badge_format": "{date_label} · {vibe}",
        "date_badge_format_plain": "{date_label}",
        "years_format": "range",
        "year_suffix": "",
        "cta_text": "Double-tap your sign for good luck ♥",
        "cta_emphasis": "good luck",
        "notice_text": "Daily Astrology & Zodiac Guide · For Entertainment",
        "intro_title": "TODAY'S ENERGY",
        "intro_big_line": "{vibe_short} Energy",
        "intro_chip": "Day Element · {element_en} · Ruled by the {planet}",
        "intro_tip_title": "Daily Tip",
        "intro_best_label": "Today's luckiest signs",
        "intro_subtitle": "Your daily horoscope for all 12 signs",
        "intro_hint": "Like & subscribe for tomorrow's horoscope",
        "intro_strip_label": "Up next: all 12 signs",
        "outro_line1": "How was your horoscope today?",
        "outro_line2": "Have a lucky day tomorrow!",
        "outro_cta": "Like · Subscribe · Turn on notifications",
        "outro_footer": "See you tomorrow!",
        "legend_good": "Great (Lucky)",
        "legend_neutral": "Steady (Balanced)",
        "legend_caution": "Careful (Mindful)",
    },
}

# --------------------------------------------------------------------------- #
# 나레이션 · 음성 설정 (언어별)
# --------------------------------------------------------------------------- #
LANG_AUDIO: dict[str, dict[str, str]] = {
    "ko": {
        "daily_narration_voice": "ko-KR-SunHiNeural",
        "daily_narration_rate": "+12%",
        "narration_path": "assets/narration_cta.mp3",
        "web_narration_path": "./assets/narration_cta.mp3",
        "gemini_tts_prompt": "한국어로 따뜻하고 자연스럽게 읽어 주세요",
        "gemini_tts_voice": "Kore",
    },
    "zh": {
        "daily_narration_voice": "zh-CN-XiaoxiaoNeural",
        "daily_narration_rate": "+8%",
        "narration_path": "assets/narration_cta_zh.mp3",
        "web_narration_path": "./assets/narration_cta_zh.mp3",
        "gemini_tts_prompt": "请用自然流畅的普通话朗读",
        "gemini_tts_voice": "Aoede",
    },
    "en": {
        "daily_narration_voice": "en-US-JennyNeural",
        "daily_narration_rate": "+5%",
        "narration_path": "assets/narration_cta_en.mp3",
        "web_narration_path": "./assets/narration_cta_en.mp3",
        "gemini_tts_prompt": "Read in natural, warm American English",
        "gemini_tts_voice": "Kore",
    },
}

# 나레이션 읽기 속도(초당 글자 수) — 웹 스튜디오 대본 예상 시간 표시용
SCRIPT_READ_CPS: dict[str, float] = {"ko": 7.8, "zh": 4.6, "en": 14.0}

# 웹 배포용 일별 나레이션 하위 폴더 (ko는 기존 docs/assets/daily/{date}.mp3 그대로)
DAILY_NARRATION_SUBDIR: dict[str, str] = {"ko": "", "zh": "zh", "en": "en"}

# --------------------------------------------------------------------------- #
# 유튜브 쇼츠 복붙 양식 (유튜브 쇼츠 전용)
# --------------------------------------------------------------------------- #
METADATA_CONFIG: dict[str, dict[str, Any]] = {
    "ko": {
        "brand": "운세복주머니",
        "title_suffix": "오늘의 띠별 운세 | 쥐띠~돼지띠 #오늘의운세 #띠별운세",
        "hashtags": ["#오늘의운세", "#띠별운세", "#{month}월운세", "#운세복주머니", "#쇼츠", "#매일운세"],
        "desc1": "{date_label}, {brand}에서 오늘의 띠별 운세를 전해 드립니다.",
        "desc2": "출생연도는 입춘 이후 기준이며, 기분 좋은 하루를 위한 가벼운 참고로 봐 주세요.",
        "link_block": "👉 내 생년월일로 동자님께 무료 사주·삼재 풀이 직접 받아보기 (운명당)\nhttps://hancum12.github.io/unmyeongdang/",
        "pinned": '오늘 내 띠 운세는 어떠셨나요? 댓글에 띠와 함께 "복 받아 갑니다!" 남겨주시면 기분 좋은 하루가 찾아올 거예요 🧧',
        "extra_tags": ["12띠운세", "오늘운세", "운세풀이", "{date_label} 운세", "shorts", "쇼츠"],
    },
    "zh": {
        "brand": "每日生肖运势",
        "title_suffix": "今日生肖运势 | 十二生肖 #今日运势 #十二生肖",
        "hashtags": ["#今日运势", "#十二生肖", "#每日运势", "#接好运", "#Shorts"],
        "desc1": "{date_label}，每日生肖运势为你带来今日十二生肖解析。",
        "desc2": "出生年份以立春为界，内容仅供娱乐参考，愿你今天好运常在。",
        "pinned": "今天你的生肖运势如何？在评论区留下你的生肖，一起“接福”吧！🍀",
        "extra_tags": ["生肖运势", "今日运势", "每日运势", "十二生肖", "daily fortune", "shorts"],
    },
    "en": {
        "brand": "Today's Zodiac",
        "title_suffix": "Today's Zodiac Horoscope | Aries~Pisces #zodiac #horoscope #shorts",
        "hashtags": ["#zodiac", "#horoscope", "#astrology", "#dailyhoroscope", "#Shorts"],
        "desc1": "{date_long} — your daily zodiac horoscope with today's {vibe_short} energy.",
        "desc2": "Daily Astrology & Zodiac Guide · For Entertainment",
        "pinned": "What's your sign? Drop it below and claim your good luck ✨",
        "extra_tags": ["zodiac", "horoscope", "astrology", "daily horoscope", "zodiac signs", "shorts"],
    },
}

# 언어별 Gemini 프롬프트 (시스템/작성 규칙)
GEMINI_SYSTEM_PROMPT: dict[str, str] = {
    "ko": (
        "당신은 한국 전통 명리(60갑자 일진과 12띠 상성)에 밝은 운세 콘텐츠 작가입니다. "
        "따뜻하고 현실적인 구어체로 12띠 생활 운세를 씁니다. 반드시 JSON 객체만 출력하세요."
    ),
    "zh": (
        "You are a fortune content writer who specializes in traditional Chinese zodiac (十二生肖) daily horoscopes. "
        "Write warm, practical, natural Simplified Chinese (简体中文) for short-form videos. Output only JSON."
    ),
    "en": (
        "You are a western astrology content writer who creates warm, modern, natural American English daily "
        "horoscope copy for the 12 zodiac signs. Output only JSON."
    ),
}


__all__ = [name for name in dir() if not name.startswith("_")]
