"""띠별·별자리별 운세 데이터 모델과 날짜 유틸 (ko 12띠 / zh 十二生肖 / en 12별자리)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date, datetime

from . import langs
from .errors import DateParseError

WEEKDAYS_KO = ["월", "화", "수", "목", "금", "토", "일"]

ICON_LABELS: dict[str, str] = {"○": "길", "△": "보통", "!": "주의"}
ALLOWED_ICONS: tuple[str, ...] = ("○", "△", "!")
ICON_SEVERITY: dict[str, int] = {"○": 0, "△": 1, "!": 2}  # 정렬/색상 참고용 (0=좋음)


def icon_label(icon: str, lang: str = "ko") -> str:
    """등급 아이콘 → 언어별 단어 (ko 대길/무난/조심 · zh 大吉/平稳/注意 · en Great/Steady/Careful)."""
    lang = langs.normalize_lang(lang)
    if icon in ("○", "△", "!"):
        label = langs.LANG_GRADES[lang].get(icon)
        if label:
            return label
    return ICON_LABELS.get(icon, "")


@dataclass(frozen=True)
class ZodiacInfo:
    key: str          # 영문 키 (아이콘/내부 식별자)
    name: str         # 표시 이름 (쥐띠 … / 鼠 … / Aries …)
    short: str        # 배지용 짧은 이름 (쥐 / 鼠 / Aries)
    year_mod: int = -1   # 해당 띠 출생연도 % 12 값 (입춘 이후 출생 기준) — 별자리는 -1
    date_range: str = ""  # 별자리 기간 (예: 'Mar 21 – Apr 19') — 12띠는 빈 값
    element: str = ""     # 별자리 원소 (fire/earth/air/water) — 12띠는 빈 값
    branch_idx: int = -1  # 지지 index 0=자(쥐) … 11=해(돼지) — 별자리는 -1


ZODIAC_INFOS: tuple[ZodiacInfo, ...] = (
    ZodiacInfo("rat", "쥐띠", "쥐", 4, branch_idx=0),
    ZodiacInfo("ox", "소띠", "소", 5, branch_idx=1),
    ZodiacInfo("tiger", "호랑이띠", "호", 6, branch_idx=2),
    ZodiacInfo("rabbit", "토끼띠", "토", 7, branch_idx=3),
    ZodiacInfo("dragon", "용띠", "용", 8, branch_idx=4),
    ZodiacInfo("snake", "뱀띠", "뱀", 9, branch_idx=5),
    ZodiacInfo("horse", "말띠", "말", 10, branch_idx=6),
    ZodiacInfo("goat", "양띠", "양", 11, branch_idx=7),
    ZodiacInfo("monkey", "원숭이띠", "원", 0, branch_idx=8),
    ZodiacInfo("rooster", "닭띠", "닭", 1, branch_idx=9),
    ZodiacInfo("dog", "개띠", "개", 2, branch_idx=10),
    ZodiacInfo("pig", "돼지띠", "돼", 3, branch_idx=11),
)

# 🇨🇳 중국 十二生肖 — 같은 지지/출생연도 규칙, 이름만 简体中文
ZH_ZODIAC_INFOS: tuple[ZodiacInfo, ...] = tuple(
    ZodiacInfo(
        key=z.key, name=zh_name, short=zh_name, year_mod=z.year_mod, branch_idx=z.branch_idx,
    )
    for z, zh_name in zip(ZODIAC_INFOS, langs.ZH_ZODIAC_NAMES)
)

# 🇺🇸 미국 12별자리 — 12띠 자리를 그대로 대체 (지지·출생연도 대신 기간·원소)
EN_SIGN_INFOS: tuple[ZodiacInfo, ...] = tuple(
    ZodiacInfo(
        key=s["key"], name=s["name"], short=s["name"], year_mod=-1,
        date_range=s["range"], element=s["element"], branch_idx=-1,
    )
    for s in langs.WESTERN_SIGNS
)

INFOS_BY_LANG: dict[str, tuple[ZodiacInfo, ...]] = {
    "ko": ZODIAC_INFOS,
    "zh": ZH_ZODIAC_INFOS,
    "en": EN_SIGN_INFOS,
}
INDEX_BY_LANG_KEY: dict[str, dict[str, int]] = {
    lang: {info.key: i for i, info in enumerate(infos)} for lang, infos in INFOS_BY_LANG.items()
}

ZODIAC_NAMES: tuple[str, ...] = tuple(z.name for z in ZODIAC_INFOS)
ZODIAC_BY_NAME: dict[str, ZodiacInfo] = {z.name: z for z in ZODIAC_INFOS}
ZODIAC_BY_KEY: dict[str, ZodiacInfo] = {z.key: z for z in ZODIAC_INFOS}


def infos_for_lang(lang: str = "ko") -> tuple[ZodiacInfo, ...]:
    return INFOS_BY_LANG.get(langs.normalize_lang(lang), ZODIAC_INFOS)


def names_for_lang(lang: str = "ko") -> tuple[str, ...]:
    return tuple(z.name for z in infos_for_lang(lang))


def build_aliases(lang: str) -> dict[str, ZodiacInfo]:
    out: dict[str, ZodiacInfo] = {}
    for z in infos_for_lang(lang):
        out[z.name] = z
        out[z.key] = z
        out[z.short] = z
        out[z.name.lower()] = z
        out[z.key.lower()] = z
        if z.name.endswith("띠"):
            out[z.name[:-1]] = z
    return out


_ALIASES_BY_LANG: dict[str, dict[str, ZodiacInfo]] = {lang: build_aliases(lang) for lang in langs.LANG_KEYS}
_ALIASES_BY_LANG["ko"]["양"] = ZODIAC_BY_KEY["goat"]  # '양띠' 축약 (염소 아님)
# 모든 언어 표기를 한 번에 찾을 수 있는 통합 별칭 (이름이 겹치지 않는다: 쥐띠/鼠/Aries)
_ALL_ALIASES: dict[str, ZodiacInfo] = {}
for _lang in ("ko", "zh", "en"):
    for _k, _v in _ALIASES_BY_LANG[_lang].items():
        _ALL_ALIASES.setdefault(_k, _v)
        _ALL_ALIASES.setdefault(_k.lower(), _v)
_ALIASES = _ALIASES_BY_LANG["ko"]


def resolve_item(value: str, lang: str = "ko") -> ZodiacInfo | None:
    """언어별 표기('쥐띠'/'쥐'/'rat' · '鼠' · 'Aries'/'aries')를 해당 언어의 ZodiacInfo로 변환한다."""
    if value is None:
        return None
    text = str(value).strip()
    if not text:
        return None
    lang = langs.normalize_lang(lang)
    table = _ALIASES_BY_LANG[lang]
    if text in table:
        return table[text]
    if text.lower() in table:
        return table[text.lower()]
    # 다른 언어 표기로 들어와도(예: AI 응답이 영문 키/다른 언어 이름) 같은 key의 항목으로 맞춘다
    other = _ALL_ALIASES.get(text) or _ALL_ALIASES.get(text.lower())
    if other is not None:
        return next((z for z in infos_for_lang(lang) if z.key == other.key), None)
    return None


def resolve_zodiac(value: str) -> ZodiacInfo | None:
    """'쥐띠', '쥐', 'rat' 등 다양한 표기를 ZodiacInfo로 변환한다(한국어 기본, 하위 호환)."""
    return resolve_item(value, "ko")


def zodiac_order_index(info: ZodiacInfo, lang: str = "ko") -> int:
    return infos_for_lang(lang).index(info) if info in infos_for_lang(lang) else INFOS_BY_LANG["ko"].index(info) if info in INFOS_BY_LANG["ko"] else 0


@dataclass(frozen=True)
class ZodiacFortune:
    zodiac: ZodiacInfo
    years: tuple[int, ...]
    text: str      # 줄바꿈(\n)으로 구분된 1~2줄 문구
    icon: str      # ○ / △ / !
    basis: str = ""       # 전통 상성 근거 라벨 (예: '인신 상충', '인해 육합', 'Earth trine')
    relation: str = ""    # 본명일 | 육합 | 삼합 | 상충 | 형 | 해 | 파 | 평 (en: trine | boost | …)
    basis_summary: str = ""  # 근거 한 줄 해설
    sub_label: str = ""      # 카드 이름 아래 보조 표기 (en: 'Mar 21 – Apr 19'). 비우면 출생연도로 표시
    lang: str = "ko"

    @property
    def name(self) -> str:
        return self.zodiac.name

    @property
    def key(self) -> str:
        return self.zodiac.key

    @property
    def lines(self) -> list[str]:
        return [ln.strip() for ln in self.text.split("\n") if ln.strip()]

    @property
    def icon_label(self) -> str:
        return icon_label(self.icon, self.lang)

    @property
    def years_short(self) -> str:
        """'48·60·72·84·96년생' (레퍼런스 표기)."""
        suffix = "年生" if self.lang == "zh" else "년생"
        return "·".join(f"{y % 100:02d}" for y in self.years) + suffix

    @property
    def years_full(self) -> str:
        """'1948·1960·1972·1984·1996년생'."""
        suffix = "年生" if self.lang == "zh" else "년생"
        return "·".join(str(y) for y in self.years) + suffix


@dataclass(frozen=True)
class FortuneDay:
    date: date
    fortunes: tuple[ZodiacFortune, ...]  # 항상 12개 순서(쥐→돼지 / Aries→Pisces)로 정렬
    source: str = ""
    day_ganji: str = ""        # 예: '병인(丙寅)일 · 호랑이의 날'
    day_ganji_name: str = ""   # 예: '병인일'
    day_ganji_hanja: str = ""  # 예: '丙寅'
    day_ganji_index: int = -1  # 0..59 (0=갑자)
    daily_tip: str = ""        # 오늘의 일진·계절 생활 한 줄 팁 (45~70자)
    narration_script: str = "" # 오늘의 나레이션 대본 (날짜·일진·오행·대길 띠·팁·CTA)
    lang: str = "ko"

    @property
    def element(self) -> str:
        """오늘 일진 천간의 오행 키(불러오지 않은 경우 날짜로 다시 계산)."""
        from .ganji import day_ganji
        return day_ganji(self.date).element

    @property
    def date_label(self) -> str:
        return format_date_label(self.date, self.lang)

    @property
    def date_long_label(self) -> str:
        return langs.format_date_long(self.date, self.lang)

    @property
    def iso_date(self) -> str:
        return self.date.isoformat()

    def get(self, zodiac: str) -> ZodiacFortune | None:
        info = resolve_item(zodiac, self.lang)
        if info is None:
            return None
        for f in self.fortunes:
            if f.zodiac == info:
                return f
        return None


def format_date_label(d: date, lang: str = "ko") -> str:
    """date → '12월 18일 금요일' (ko) / '12月18日 星期五' (zh) / 'Dec 18 · Fri' (en)."""
    return langs.format_date_label(d, lang)


_ISO_RE = re.compile(r"^(\d{4})[-./](\d{1,2})[-./](\d{1,2})$")
_KO_FULL_RE = re.compile(r"^(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일(\s*([월화수목금토일])요일)?$")
_KO_SHORT_RE = re.compile(r"^(\d{1,2})월\s*(\d{1,2})일(\s*([월화수목금토일])요일)?$")


def _check_weekday(d: date, weekday_token: str | None, raw: str) -> None:
    if weekday_token and WEEKDAYS_KO[d.weekday()] != weekday_token:
        raise DateParseError(
            f"'{raw}'의 요일이 맞지 않습니다. "
            f"{d.year}년 {d.month}월 {d.day}일은 {WEEKDAYS_KO[d.weekday()]}요일입니다."
        )


def parse_date_arg(value: str | None, today: date | None = None) -> date:
    """CLI/데이터의 날짜 표기를 date로 변환한다.

    지원 형식:
      - '2026-12-18', '2026.12.18', '2026/12/18' (ISO)
      - '2026년 12월 18일', '2026년 12월 18일 금요일'
      - '12월 18일', '12월 18일 금요일'  (연도 생략 시 현재 연도)
      - 빈 값/None → 오늘 날짜
    """
    today = today or datetime.now().date()
    if value is None:
        return today
    raw = str(value).strip()
    if not raw or raw.lower() in {"today", "오늘"}:
        return today

    m = _ISO_RE.match(raw)
    if m:
        y, mo, da = map(int, m.groups())
        try:
            return date(y, mo, da)
        except ValueError as exc:
            raise DateParseError(f"존재하지 않는 날짜입니다: '{raw}' ({exc})") from exc

    m = _KO_FULL_RE.match(raw)
    if m:
        y, mo, da = int(m.group(1)), int(m.group(2)), int(m.group(3))
        try:
            d = date(y, mo, da)
        except ValueError as exc:
            raise DateParseError(f"존재하지 않는 날짜입니다: '{raw}' ({exc})") from exc
        _check_weekday(d, m.group(5), raw)
        return d

    m = _KO_SHORT_RE.match(raw)
    if m:
        mo, da = int(m.group(1)), int(m.group(2))
        try:
            d = date(today.year, mo, da)
        except ValueError as exc:
            raise DateParseError(f"존재하지 않는 날짜입니다: '{raw}' ({exc})") from exc
        _check_weekday(d, m.group(4), raw)
        return d

    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise DateParseError(
            f"날짜 형식을 이해하지 못했습니다: '{raw}'. "
            "예: 2026-12-18 또는 '12월 18일 금요일'"
        ) from exc
