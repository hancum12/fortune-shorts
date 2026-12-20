"""전통 명리 기반 60갑자 일진 계산 + 12띠 전통 상성(합·충·형·파·해) 판정.

- 기준일: 2000-01-01 = 무오(戊午, index 54, 0=갑자)
  idx = (54 + (target_date - 2000-01-01).days) % 60
- 천간 10개(갑을병정무기경신임계) × 지지 12개(자축인묘진사오미신유술해)

상성 우선순위: 본명일 > 육합 > 삼합 > 상충 > 형 > 해 > 파 > 평
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date

from . import langs
from .models import EN_SIGN_INFOS, ZODIAC_INFOS, ZodiacInfo, infos_for_lang

REFERENCE_DATE = date(2000, 1, 1)
REFERENCE_INDEX = 54  # 무오(戊午)

STEMS = ["갑", "을", "병", "정", "무", "기", "경", "신", "임", "계"]
STEMS_HANJA = ["甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸"]
BRANCHES = ["자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해"]
BRANCHES_HANJA = ["子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥"]
BRANCH_ANIMALS = ["쥐", "소", "호랑이", "토끼", "용", "뱀", "말", "양", "원숭이", "닭", "개", "돼지"]

# 천간 오행: 갑·을=목(wood), 병·정=화(fire), 무·기=토(earth), 경·신=금(metal), 임·계=수(water)
STEM_ELEMENTS = ["wood", "wood", "fire", "fire", "earth", "earth", "metal", "metal", "water", "water"]
ELEMENTS: dict[str, dict[str, str]] = {
    "wood": {"key": "wood", "ko": "목", "hanja": "木", "name": "나무", "theme": "청록·비취"},
    "fire": {"key": "fire", "ko": "화", "hanja": "火", "name": "불", "theme": "단청 홍색"},
    "earth": {"key": "earth", "ko": "토", "hanja": "土", "name": "흙", "theme": "황금·황토"},
    "metal": {"key": "metal", "ko": "금", "hanja": "金", "name": "쇠", "theme": "먹색·은빛"},
    "water": {"key": "water", "ko": "수", "hanja": "水", "name": "물", "theme": "깊은 남색·청자"},
}
ELEMENT_KEYS: tuple[str, ...] = ("wood", "fire", "earth", "metal", "water")


def stem_element(stem_idx: int) -> str:
    """천간 index(0=갑 … 9=계) → 오행 키(wood|fire|earth|metal|water)."""
    return STEM_ELEMENTS[int(stem_idx) % 10]

# 지지 관계 (지지 index 0=자(쥐) ... 11=해(돼지) — ZODIAC_INFOS 순서와 동일)
_YUKHAP = {(0, 1), (2, 11), (3, 10), (4, 9), (5, 8), (6, 7)}
_SAMHAP_GROUPS = [(8, 0, 4), (11, 3, 7), (2, 6, 10), (5, 9, 1)]  # 신자진, 해묘미, 인오술, 사유축
_CHUNG = {(0, 6), (1, 7), (2, 8), (3, 9), (4, 10), (5, 11)}
# 형(刑): 자묘형, 인사신 삼형, 축술미 삼형, 진·오·유·해 자형
_HYEONG_PAIRS = {(0, 3), (3, 0), (2, 5), (5, 8), (8, 2), (1, 10), (10, 7), (7, 1)}
_HYEONG_SELF = {4, 6, 9, 11}  # 진진·오오·유유·해해 자형
# 해(害): 자미, 축오, 인사, 묘진, 신해, 유술
_HAE = {(0, 7), (1, 6), (2, 5), (3, 4), (8, 11), (9, 10)}
# 파(破): 자유, 축진, 인해, 묘오, 사술, 미신
_PA = {(0, 9), (1, 4), (2, 11), (3, 6), (5, 10), (7, 8)}


@dataclass(frozen=True)
class DayGanji:
    date: date
    index: int  # 0..59 (0=갑자)
    stem_idx: int
    branch_idx: int

    @property
    def stem(self) -> str:
        return STEMS[self.stem_idx]

    @property
    def stem_hanja(self) -> str:
        return STEMS_HANJA[self.stem_idx]

    @property
    def branch(self) -> str:
        return BRANCHES[self.branch_idx]

    @property
    def branch_hanja(self) -> str:
        return BRANCHES_HANJA[self.branch_idx]

    @property
    def animal(self) -> str:
        return BRANCH_ANIMALS[self.branch_idx]

    @property
    def element(self) -> str:
        """천간 오행 키: wood | fire | earth | metal | water."""
        return STEM_ELEMENTS[self.stem_idx]

    @property
    def element_ko(self) -> str:
        """'목' | '화' | '토' | '금' | '수'."""
        return ELEMENTS[self.element]["ko"]

    @property
    def element_hanja(self) -> str:
        return ELEMENTS[self.element]["hanja"]

    @property
    def element_label(self) -> str:
        """'목(木)'."""
        return f"{self.element_ko}({self.element_hanja})"

    @property
    def element_name(self) -> str:
        """'나무' | '불' | '흙' | '쇠' | '물'."""
        return ELEMENTS[self.element]["name"]

    @property
    def name(self) -> str:
        """'갑인'"""
        return f"{self.stem}{self.branch}"

    @property
    def hanja(self) -> str:
        """'甲寅'"""
        return f"{self.stem_hanja}{self.branch_hanja}"

    @property
    def day_label(self) -> str:
        """'갑인(甲寅)일'"""
        return f"{self.name}({self.hanja})일"

    @property
    def animal_label(self) -> str:
        """'호랑이의 날'"""
        return f"{self.animal}의 날"

    @property
    def full_label(self) -> str:
        """'갑인(甲寅)일 · 호랑이의 날'"""
        return f"{self.day_label} · {self.animal_label}"

    def to_dict(self) -> dict[str, object]:
        return {
            "index": self.index,
            "name": self.name,
            "hanja": self.hanja,
            "day_label": self.day_label,
            "animal": self.animal,
            "animal_label": self.animal_label,
            "full_label": self.full_label,
            "element": self.element,
            "element_ko": self.element_ko,
            "element_hanja": self.element_hanja,
            "element_label": self.element_label,
        }


def day_ganji(target: date) -> DayGanji:
    """양력 날짜 → 그날의 60갑자 일진."""
    delta = (target - REFERENCE_DATE).days
    idx = (REFERENCE_INDEX + delta) % 60
    return DayGanji(date=target, index=idx, stem_idx=idx % 10, branch_idx=idx % 12)


# --------------------------------------------------------------------------- #
# 12띠 전통 상성
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ZodiacRelation:
    zodiac: ZodiacInfo
    relation: str      # 본명일 | 육합 | 삼합 | 상충 | 형 | 해 | 파 | 평
    category: str      # same | yukhap | samhap | chung | hyeong | hae | pa | pyeong
    grade: str         # ○ | △ | !
    label: str         # 예: '인신 상충', '인해 육합', '인오술 삼합', '내 띠 날(인일)', '자묘 형'
    summary: str       # 한 줄 해설

    @property
    def grade_label(self) -> str:
        from .models import ICON_LABELS
        return ICON_LABELS.get(self.grade, "")

    def to_dict(self) -> dict[str, str]:
        return {
            "zodiac": self.zodiac.name,
            "relation": self.relation,
            "category": self.category,
            "grade": self.grade,
            "grade_label": self.grade_label,
            "label": self.label,
            "summary": self.summary,
        }


_SUMMARIES: dict[str, str] = {
    "same": "오늘의 일진이 내 띠와 같아 기운과 존재감이 살아나는 날",
    "yukhap": "오늘의 기운과 단짝처럼 잘 맞아 귀인·협력이 따르는 날",
    "samhap": "세 기운이 한 방향으로 모여 추진력과 성취가 잘 붙는 날",
    "chung": "정반대 기운이 부딪히는 날이라 말실수·이동·성급한 결정을 피할 날",
    "hyeong": "기운이 다소 엇갈려 사소한 오해나 컨디션·약속을 한 번 더 살필 날",
    "hae": "기운이 다소 엇갈려 사소한 오해나 컨디션·약속을 한 번 더 살필 날",
    "pa": "기운이 살짝 어긋나 일정·지출을 여유 있게 조정하면 좋은 날",
    "pyeong": "크게 부딪히지 않아 하던 일을 차분히 정리하기 좋은 무난한 날",
}

# 초보자용 상성 관계 이름 풀이 (웹/로그 안내용)
RELATION_HELP: dict[str, str] = {
    "본명일": "내 띠 날(본명일) — 오늘의 일진 지지가 내 띠와 같은 날",
    "육합": "육합 — 오늘 기운과 단짝처럼 잘 맞는 관계",
    "삼합": "삼합 — 세 기운이 한 방향으로 모이는 관계",
    "상충": "상충 — 정반대 기운이 부딪히는 관계",
    "형": "형(刑) — 기운이 서로 얽히며 예민해지기 쉬운 관계",
    "해": "해(害) — 기운이 엇갈려 오해가 생기기 쉬운 관계",
    "파": "파(破) — 기운이 살짝 어긋나는 관계",
    "평": "평(平) — 크게 부딪히지 않는 무난한 관계",
}


def _pair_lookup(pairs: set[tuple[int, int]], a: int, b: int) -> bool:
    return (a, b) in pairs or (b, a) in pairs


# 전통 표기 순서의 쌍 라벨 (예: '자오 상충', '인해 육합')
_YUKHAP_LABELS = {frozenset((a, b)): f"{BRANCHES[a]}{BRANCHES[b]} 육합" for a, b in ((0, 1), (2, 11), (3, 10), (4, 9), (5, 8), (6, 7))}
_CHUNG_LABELS = {frozenset((a, b)): f"{BRANCHES[a]}{BRANCHES[b]} 상충" for a, b in ((0, 6), (1, 7), (2, 8), (3, 9), (4, 10), (5, 11))}
_HYEONG_LABELS = {
    frozenset({0, 3}): "자묘 형", frozenset({2, 5}): "인사 형", frozenset({5, 8}): "사신 형",
    frozenset({2, 8}): "인신 형", frozenset({1, 10}): "축술 형", frozenset({7, 10}): "술미 형",
    frozenset({1, 7}): "축미 형",
}
_HAE_LABELS = {frozenset((a, b)): f"{BRANCHES[a]}{BRANCHES[b]} 해" for a, b in ((0, 7), (1, 6), (2, 5), (3, 4), (8, 11), (9, 10))}
_PA_LABELS = {frozenset((a, b)): f"{BRANCHES[a]}{BRANCHES[b]} 파" for a, b in ((0, 9), (1, 4), (2, 11), (3, 6), (5, 10), (7, 8))}


def _branch_index_of(zodiac: ZodiacInfo) -> int:
    """띠/생초 정보에서 지지 index(0=자 … 11=해)를 찾는다 (ko/zh 공통)."""
    if zodiac.branch_idx >= 0:
        return zodiac.branch_idx
    for i, info in enumerate(ZODIAC_INFOS):
        if info.key == zodiac.key:
            return i
    raise ValueError(f"지지 정보를 찾을 수 없습니다: {zodiac.name}")


def zodiac_relation(ganji: DayGanji, zodiac: ZodiacInfo, lang: str = "ko") -> ZodiacRelation:
    """오늘 일진(지지)과 특정 띠(지지)의 전통 상성을 판정한다 (ko/zh)."""
    lang = langs.normalize_lang(lang)
    d = ganji.branch_idx
    z = _branch_index_of(zodiac)  # 0=자(쥐) ... 11=해(돼지)
    pair = frozenset((d, z))

    if lang == "zh":
        return _zh_zodiac_relation(ganji, zodiac, d, z, pair)

    if d == z:
        return ZodiacRelation(
            zodiac, "본명일", "same", "○",
            f"내 띠 날({ganji.branch}일)",
            _SUMMARIES["same"],
        )
    if pair in _YUKHAP_LABELS:
        return ZodiacRelation(zodiac, "육합", "yukhap", "○", _YUKHAP_LABELS[pair], _SUMMARIES["yukhap"])
    for group in _SAMHAP_GROUPS:
        if d in group and z in group:
            group_str = "".join(BRANCHES[i] for i in group)
            return ZodiacRelation(zodiac, "삼합", "samhap", "○", f"{group_str} 삼합", _SUMMARIES["samhap"])
    if pair in _CHUNG_LABELS:
        return ZodiacRelation(zodiac, "상충", "chung", "!", _CHUNG_LABELS[pair], _SUMMARIES["chung"])
    if pair in _HYEONG_LABELS:
        return ZodiacRelation(zodiac, "형", "hyeong", "!", _HYEONG_LABELS[pair], _SUMMARIES["hyeong"])
    if d == z and d in _HYEONG_SELF:
        return ZodiacRelation(zodiac, "형", "hyeong", "!", f"{BRANCHES[d]}{BRANCHES[d]} 자형", _SUMMARIES["hyeong"])
    if pair in _HAE_LABELS:
        return ZodiacRelation(zodiac, "해", "hae", "!", _HAE_LABELS[pair], _SUMMARIES["hae"])
    if pair in _PA_LABELS:
        return ZodiacRelation(zodiac, "파", "pa", "△", _PA_LABELS[pair], _SUMMARIES["pa"])
    a, b = sorted((d, z))
    return ZodiacRelation(zodiac, "평", "pyeong", "△", f"{BRANCHES[a]}{BRANCHES[b]} 평", _SUMMARIES["pyeong"])


def _zh_zodiac_relation(ganji: DayGanji, zodiac: ZodiacInfo, d: int, z: int, pair: frozenset[int]) -> ZodiacRelation:
    """중국어(简体中文) 상성 라벨 — 같은 전통 상성 규칙을 汉字地支로 표기한다."""
    zb = langs.ZH_BRANCHES
    names = langs.ZH_REL_NAMES
    sums = langs.ZH_REL_SUMMARIES

    def rel(category: str, grade: str, label: str) -> ZodiacRelation:
        return ZodiacRelation(zodiac, names[category], category, grade, label, sums[category])

    if d == z:
        return rel("same", "○", f"本命日({zb[d]}日)")
    if pair in _YUKHAP_LABELS:
        a, b = sorted((d, z))
        return rel("yukhap", "○", f"{zb[a]}{zb[b]}六合")
    for group in _SAMHAP_GROUPS:
        if d in group and z in group:
            return rel("samhap", "○", "".join(zb[i] for i in group) + "三合")
    if pair in _CHUNG_LABELS:
        a, b = sorted((d, z))
        return rel("chung", "!", f"{zb[a]}{zb[b]}相冲")
    if pair in _HYEONG_LABELS:
        a, b = sorted((d, z))
        return rel("hyeong", "!", f"{zb[a]}{zb[b]}相刑")
    if pair in _HAE_LABELS:
        a, b = sorted((d, z))
        return rel("hae", "!", f"{zb[a]}{zb[b]}相害")
    if pair in _PA_LABELS:
        a, b = sorted((d, z))
        return rel("pa", "△", f"{zb[a]}{zb[b]}相破")
    a, b = sorted((d, z))
    return rel("pyeong", "△", f"{zb[a]}{zb[b]}平")


def all_relations(ganji: DayGanji, lang: str = "ko") -> list[ZodiacRelation]:
    lang = langs.normalize_lang(lang)
    return [zodiac_relation(ganji, info, lang) for info in infos_for_lang(lang)]


def relations_by_name(ganji: DayGanji, lang: str = "ko") -> dict[str, ZodiacRelation]:
    return {r.zodiac.name: r for r in all_relations(ganji, lang)}


def describe_day(ganji: DayGanji, lang: str = "ko") -> str:
    """CLI 로그용 요약 문자열."""
    rels = relations_for(ganji.date, lang)
    parts = [f"{r.zodiac.name}={r.grade}({r.relation}:{r.label})" for r in rels]
    return f"오늘의 일진: {ganji.full_label} | " + ", ".join(parts)


# --------------------------------------------------------------------------- #
# 🇺🇸 미국 12별자리 — 웨스턴 4원소 상성 (날짜 + 별자리 원소)
# --------------------------------------------------------------------------- #
def western_relations(target: date, lang: str = "en") -> list[ZodiacRelation]:
    """그날의 웨스턴 데일리 테마(요일 지배 원소 + 일진 천간 오행)와 12별자리 원소의 상성.

    - 같은 원소(오늘 일진 원소) → trine(○ Great)
    - 요일 지배 행성 원소와 같으면 → boost(○ Great)
    - 상생(불↔공기, 흙↔물) → flow(△ Steady)
    - 상극(불↔물, 흙↔공기) → clash(! Careful)
    - 그 밖의 중립 → neutral(△ Steady)
    """
    g = day_ganji(target)
    vibe = langs.day_vibe(target, g.element)
    w_el = vibe["weekday_element"]
    d_el = vibe["day_element"]
    out: list[ZodiacRelation] = []
    for info in EN_SIGN_INFOS:
        el = info.element
        if el == d_el:
            cat = "trine"
        elif el == w_el:
            cat = "boost"
        elif langs.WESTERN_ALLIES.get(d_el) == el:
            cat = "flow"
        elif langs.WESTERN_CONFLICTS.get(d_el) == el:
            cat = "clash"
        else:
            cat = "neutral"
        info_ = langs.western_relation_info(cat, el)
        grade = {"trine": "○", "boost": "○", "flow": "△", "clash": "!", "neutral": "△"}[cat]
        out.append(ZodiacRelation(info, info_["relation"], cat, grade, info_["label"], info_["summary"]))
    return out


def relations_for(target: date, lang: str = "ko") -> list[ZodiacRelation]:
    """언어에 맞는 12개 항목 상성 목록 (ko/zh: 전통 상성, en: 웨스턴 원소 상성)."""
    lang = langs.normalize_lang(lang)
    if lang == "en":
        return western_relations(target, lang)
    return all_relations(day_ganji(target), lang)


if __name__ == "__main__":  # 간단 자가 점검
    for ds in ("2000-01-01", "2026-12-18", "2026-12-19"):
        y, m, dd = map(int, ds.split("-"))
        g = day_ganji(date(y, m, dd))
        print(ds, g.index, g.full_label)
        print("  ", describe_day(g))
