"""띠별 운세 데이터 모델과 날짜 유틸."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date, datetime

from .errors import DateParseError

WEEKDAYS_KO = ["월", "화", "수", "목", "금", "토", "일"]

ICON_LABELS: dict[str, str] = {"○": "길", "△": "보통", "!": "주의"}
ALLOWED_ICONS: tuple[str, ...] = ("○", "△", "!")
ICON_SEVERITY: dict[str, int] = {"○": 0, "△": 1, "!": 2}  # 정렬/색상 참고용 (0=좋음)


@dataclass(frozen=True)
class ZodiacInfo:
    key: str        # 영문 키 (아이콘/내부 식별자)
    name: str       # 한글 띠 이름 (쥐띠 ...)
    short: str      # 배지용 한 글자 (쥐, 소 ...)
    year_mod: int   # 해당 띠 출생연도 % 12 값 (입춘 이후 출생 기준)


ZODIAC_INFOS: tuple[ZodiacInfo, ...] = (
    ZodiacInfo("rat", "쥐띠", "쥐", 4),
    ZodiacInfo("ox", "소띠", "소", 5),
    ZodiacInfo("tiger", "호랑이띠", "호", 6),
    ZodiacInfo("rabbit", "토끼띠", "토", 7),
    ZodiacInfo("dragon", "용띠", "용", 8),
    ZodiacInfo("snake", "뱀띠", "뱀", 9),
    ZodiacInfo("horse", "말띠", "말", 10),
    ZodiacInfo("goat", "양띠", "양", 11),
    ZodiacInfo("monkey", "원숭이띠", "원", 0),
    ZodiacInfo("rooster", "닭띠", "닭", 1),
    ZodiacInfo("dog", "개띠", "개", 2),
    ZodiacInfo("pig", "돼지띠", "돼", 3),
)

ZODIAC_NAMES: tuple[str, ...] = tuple(z.name for z in ZODIAC_INFOS)
ZODIAC_BY_NAME: dict[str, ZodiacInfo] = {z.name: z for z in ZODIAC_INFOS}
ZODIAC_BY_KEY: dict[str, ZodiacInfo] = {z.key: z for z in ZODIAC_INFOS}
_ALIASES: dict[str, ZodiacInfo] = {}
for _z in ZODIAC_INFOS:
    _ALIASES[_z.name] = _z
    _ALIASES[_z.key] = _z
    _ALIASES[_z.short] = _z
    if _z.name.endswith("띠"):
        _ALIASES[_z.name[:-1]] = _z
_ALIASES["양"] = ZODIAC_BY_KEY["goat"]  # '양띠' 축약 (염소 아님)


def resolve_zodiac(value: str) -> ZodiacInfo | None:
    """'쥐띠', '쥐', 'rat' 등 다양한 표기를 ZodiacInfo로 변환한다."""
    if value is None:
        return None
    text = str(value).strip()
    if text in _ALIASES:
        return _ALIASES[text]
    if text.lower() in ZODIAC_BY_KEY:
        return ZODIAC_BY_KEY[text.lower()]
    return None


def zodiac_order_index(info: ZodiacInfo) -> int:
    return ZODIAC_INFOS.index(info)


@dataclass(frozen=True)
class ZodiacFortune:
    zodiac: ZodiacInfo
    years: tuple[int, ...]
    text: str      # 줄바꿈(\n)으로 구분된 1~2줄 문구
    icon: str      # ○ / △ / !
    basis: str = ""       # 전통 상성 근거 라벨 (예: '인신 상충', '인해 육합', '내 띠 날(인일)')
    relation: str = ""    # 본명일 | 육합 | 삼합 | 상충 | 형 | 해 | 파 | 평
    basis_summary: str = ""  # 근거 한 줄 해설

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
        return ICON_LABELS[self.icon]

    @property
    def years_short(self) -> str:
        """'48·60·72·84·96년생' (레퍼런스 표기)."""
        return "·".join(f"{y % 100:02d}" for y in self.years) + "년생"

    @property
    def years_full(self) -> str:
        """'1948·1960·1972·1984·1996년생'."""
        return "·".join(str(y) for y in self.years) + "년생"


@dataclass(frozen=True)
class FortuneDay:
    date: date
    fortunes: tuple[ZodiacFortune, ...]  # 항상 12띠 순서(쥐→돼지)로 정렬
    source: str = ""
    day_ganji: str = ""        # 예: '병인(丙寅)일 · 호랑이의 날'
    day_ganji_name: str = ""   # 예: '병인일'
    day_ganji_hanja: str = ""  # 예: '丙寅'
    day_ganji_index: int = -1  # 0..59 (0=갑자)
    daily_tip: str = ""        # 오늘의 일진·계절 생활 한 줄 팁 (45~70자)
    narration_script: str = "" # 오늘의 나레이션 대본 (날짜·일진·오행·대길 띠·팁·CTA)

    @property
    def element(self) -> str:
        """오늘 일진 천간의 오행 키(불러오지 않은 경우 날짜로 다시 계산)."""
        from .ganji import day_ganji
        return day_ganji(self.date).element

    @property
    def date_label(self) -> str:
        return format_date_label(self.date)

    @property
    def iso_date(self) -> str:
        return self.date.isoformat()

    def get(self, zodiac: str) -> ZodiacFortune | None:
        info = resolve_zodiac(zodiac)
        if info is None:
            return None
        for f in self.fortunes:
            if f.zodiac == info:
                return f
        return None


def format_date_label(d: date) -> str:
    """date → '12월 18일 금요일'."""
    return f"{d.month}월 {d.day}일 {WEEKDAYS_KO[d.weekday()]}요일"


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
