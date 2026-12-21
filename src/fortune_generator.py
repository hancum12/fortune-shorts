"""오늘의 일진 한 줄 팁(daily_tip)과 나레이션 대본(narration_script) 생성기.

- `daily_tip`          : 그날의 60갑자 일진(천간 오행)과 계절(월)에 맞춘 다정하고 실용적인
                         생활 한 줄 팁(공백 포함 45~70자 안팎). 날짜·일진·계절마다 고유하게 생성된다.
- `narration_script`   : 날짜·일진·오행·가장 좋은 대길 띠·daily_tip·CTA를 자연스러운 구어체로 묶은
                         낭독용 대본(쇼츠 인트로 나레이션·‘내 목소리 녹음’ 읽기용).

Gemini 같은 LLM을 쓸 때도 이 모듈의 규칙으로 문장 길이·구성을 검증하고,
LLM 응답이 비었거나 규칙에 어긋나면 아래 규칙 기반 문장으로 폴백한다.
웹 스튜디오(docs/index.html)의 buildDailyTip()/buildNarrationScript() 와 같은 문구 뱅크를 쓴다.
"""
from __future__ import annotations

from datetime import date
from typing import Any

from . import langs
from . import langs_banks as banks
from .ganji import DayGanji, all_relations, day_ganji, western_relations

# 하루의 낭독 대본 마무리 문구(모든 날짜 공통 CTA — 아웃트로 고정 CTA 나레이션 narration_cta.mp3와 같은 문구)
NARRATION_CTA = "두 번 톡톡 누르고, 무료 사주는 고정 댓글 운명당에서 받아 보세요!"
# 5~8초 분량의 아주 짧은 대본용 마무리 멘트
NARRATION_CTA_SHORT = "내 띠를 찾으면 두 번 눌러 주세요!"

# 천간 오행별 낭독 표현
ELEMENT_SPOKEN: dict[str, str] = {
    "wood": "싱그러운 나무 기운이 도는",
    "fire": "따뜻한 불기운이 도는",
    "earth": "든든한 흙기운이 도는",
    "metal": "단단한 쇠기운이 도는",
    "water": "맑은 물기운이 도는",
}

# 계절(월) 구분: 봄 3~5, 여름 6~8, 가을 9~11, 겨울 12·1·2
SEASON_BY_MONTH: dict[int, str] = {
    12: "winter", 1: "winter", 2: "winter",
    3: "spring", 4: "spring", 5: "spring",
    6: "summer", 7: "summer", 8: "summer",
    9: "autumn", 10: "autumn", 11: "autumn",
}
SEASON_KO: dict[str, str] = {"spring": "봄", "summer": "여름", "autumn": "가을", "winter": "겨울"}

# 오행 × 계절별 도입 문장(각 4개) — 너무 길지 않게 18~25자
TIP_OPENERS: dict[str, dict[str, list[str]]] = {
    "wood": {
        "spring": [
            "새싹처럼 마음이 쑥쑥 트이는 날이에요",
            "봄볕처럼 기분이 환해지는 날이에요",
            "새 학기처럼 설레는 하루예요",
            "꽃샘추위를 이겨 낼 힘이 생기는 날이에요",
        ],
        "summer": [
            "푸른 나무 그늘이 반가운 날이에요",
            "초록빛처럼 생각이 맑아지는 날이에요",
            "쑥쑥 자라듯 기분이 좋아지는 날이에요",
            "싱그러운 바람이 반기는 날이에요",
        ],
        "autumn": [
            "결실을 향해 한 뼘 자라기 좋은 날이에요",
            "가을 나무처럼 차분히 익어 가는 날이에요",
            "알찬 열매를 맺기 좋은 날이에요",
            "단풍처럼 곱게 물드는 날이에요",
        ],
        "winter": [
            "겨울 나무처럼 속을 단단히 채우는 날이에요",
            "눈 덮인 소나무처럼 곧은 마음이 드는 날이에요",
            "새해를 준비하듯 씨앗을 심기 좋은 날이에요",
            "추위 속에도 푸른 기운이 살아 있는 날이에요",
        ],
    },
    "fire": {
        "spring": [
            "따뜻한 봄 햇살처럼 기분이 오르는 날이에요",
            "활기찬 하루가 새 시작을 돕는 날이에요",
            "따뜻한 말 한마디가 큰 복을 부르는 날이에요",
            "꽃샘추위를 녹이는 온기가 도는 날이에요",
        ],
        "summer": [
            "뜨거운 열정이 잘 통하는 날이에요",
            "마음의 온도를 조절하면 좋은 날이에요",
            "활기찬 기분이 주변까지 번지는 날이에요",
            "뜨거운 햇살만큼 의욕이 넘치는 날이에요",
        ],
        "autumn": [
            "따뜻한 온기가 결실을 밝혀 주는 날이에요",
            "차분히 빛을 내기 좋은 날이에요",
            "따뜻한 한마디가 복을 부르는 날이에요",
            "가을 햇살처럼 포근한 날이에요",
        ],
        "winter": [
            "찬 바람 속에 온기를 나누기 좋은 날이에요",
            "따뜻한 말 한마디가 큰 복을 부르는 날이에요",
            "모닥불처럼 마음이 따뜻해지는 날이에요",
            "찬 날씨를 녹이는 온기가 반기는 날이에요",
        ],
    },
    "earth": {
        "spring": [
            "새 흙을 만지는 듯 마음이 든든해지는 날이에요",
            "묵묵히 자리를 지키면 복이 오는 날이에요",
            "중심을 잡고 천천히 가기 좋은 날이에요",
            "씨앗을 품은 흙처럼 넉넉한 날이에요",
        ],
        "summer": [
            "넉넉한 마음이 편안해지는 날이에요",
            "땀 흘린 만큼 든든히 채워지는 날이에요",
            "그늘처럼 포근한 하루예요",
            "대지처럼 묵직한 중심이 잡히는 날이에요",
        ],
        "autumn": [
            "알찬 결실을 차분히 거두기 좋은 날이에요",
            "재물을 지키기 좋은 날이에요",
            "가을 들판처럼 넉넉한 날이에요",
            "낟알처럼 차곡차곡 쌓이는 날이에요",
        ],
        "winter": [
            "따뜻한 방처럼 포근한 날이에요",
            "겨울 창고를 채우듯 차곡차곡 쌓기 좋은 날이에요",
            "몸을 따뜻이 돌보면 복이 따르는 날이에요",
            "언 땅 아래 뿌리처럼 힘이 차는 날이에요",
        ],
    },
    "metal": {
        "spring": [
            "단단한 마음이 새 결심을 벼려 주는 날이에요",
            "깔끔하게 정리하면 길이 열리는 날이에요",
            "가위처럼 또렷한 결단이 빛을 보는 날이에요",
            "반짝이는 마음으로 새 출발을 돕는 날이에요",
        ],
        "summer": [
            "반짝이는 기운이 재물을 부르는 날이에요",
            "정리정돈이 시원한 성과로 이어지는 날이에요",
            "칼날처럼 맑은 집중력이 돋는 날이에요",
            "쇠처럼 단단한 의지가 빛을 보는 날이에요",
        ],
        "autumn": [
            "가을 서리처럼 매사가 또렷해지는 날이에요",
            "결실을 단단히 묶기 좋은 날이에요",
            "깔끔한 마무리가 빛을 보는 날이에요",
            "가을 바람처럼 머리가 맑아지는 날이에요",
        ],
        "winter": [
            "차가운 바람이 마음을 맑게 해 주는 날이에요",
            "한 해를 가지런히 정리하기 좋은 날이에요",
            "단단한 마음으로 결정하기 좋은 날이에요",
            "서릿발처럼 또렷한 판단이 서는 날이에요",
        ],
    },
    "water": {
        "spring": [
            "맑은 봄물처럼 생각이 잘 흐르는 날이에요",
            "유유히 흐르는 물처럼 여유가 필요한 날이에요",
            "물길이 트이듯 길이 열리는 날이에요",
            "봄비처럼 부드럽게 스며드는 날이에요",
        ],
        "summer": [
            "시원한 물줄기가 더위를 식혀 주는 날이에요",
            "물처럼 유연하게 움직이면 이기는 날이에요",
            "맑은 기운이 지혜를 불러오는 날이에요",
            "계곡물처럼 시원하게 트이는 날이에요",
        ],
        "autumn": [
            "고요한 호수처럼 마음이 맑아지는 날이에요",
            "흐르는 물처럼 유연하게 풀리는 날이에요",
            "깊은 물처럼 생각이 익어 가는 날이에요",
            "가을 물빛처럼 차분한 하루예요",
        ],
        "winter": [
            "얼음 밑 흐르는 물처럼 조용히 힘이 차는 날이에요",
            "따뜻한 차 한 잔이 복을 부르는 날이에요",
            "맑은 물줄기가 마음을 씻어 주는 날이에요",
            "눈 녹은 물처럼 길이 트이는 날이에요",
        ],
    },
}

# 오행별 실천 조언(각 8개) — 25~31자
TIP_ACTIONS: dict[str, list[str]] = {
    "wood": [
        "서두르지 말고 오늘 할 일 하나를 새로 시작해 보세요.",
        "오래 미뤄 둔 공부나 연락을 하나씩 챙겨 보세요.",
        "따뜻한 말 한마디를 먼저 건네 보세요.",
        "초록빛 바깥 공기를 잠깐 마셔 보세요.",
        "작은 계획을 세워 차근차근 키워 보세요.",
        "주변 사람에게 고마운 마음을 표현해 보세요.",
        "몸을 가볍게 움직여 기운을 깨워 보세요.",
        "새로 배우고 싶던 것에 첫걸음을 떼어 보세요.",
    ],
    "fire": [
        "서두르지 말고 오후 약속을 한 번 더 챙겨 보세요.",
        "화가 날 땐 한 박자 쉬고 부드럽게 말해 보세요.",
        "고마운 마음을 솔직하게 표현해 보세요.",
        "따뜻한 차 한 잔으로 마음을 가라앉혀 보세요.",
        "귀한 사람에게 먼저 안부를 전해 보세요.",
        "일은 하나씩 순서대로 처리하면 좋아요.",
        "즐거운 약속을 하나 잡아 기분을 올려 보세요.",
        "무리한 지출은 잠시 참아 두면 좋아요.",
    ],
    "earth": [
        "식사를 정해진 시간에 챙겨 먹어 보세요.",
        "집안 곳곳을 조금만 정돈하면 기운이 밝아져요.",
        "큰 결정은 서두르지 말고 하루 더 생각해 보세요.",
        "가족이나 오랜 친구에게 연락해 보세요.",
        "몸을 따뜻하게 하고 일찍 쉬는 게 좋아요.",
        "돈은 필요한 곳에만 차분히 써 보세요.",
        "하던 일을 끝까지 마무리하면 복이 와요.",
        "고집을 살짝 내려놓고 남의 말을 들어 보세요.",
    ],
    "metal": [
        "책상과 서류를 깔끔하게 정리해 보세요.",
        "미뤄 둔 결정은 오늘 또렷하게 내려 보세요.",
        "말은 짧고 다정하게 하면 금상첨화예요.",
        "지출 내역을 한 번 점검해 보세요.",
        "약속 시간은 5분 일찍 움직여 보세요.",
        "불필요한 물건 하나를 정리하면 기분이 좋아요.",
        "중요한 서류와 계약은 꼼꼼히 확인해 보세요.",
        "날카로운 말은 삼가고 웃음을 더해 보세요.",
    ],
    "water": [
        "물 한 잔을 자주 마시고 잠깐 쉬어 가세요.",
        "망설이던 일은 작은 것부터 시작해 보세요.",
        "생각이 많을 땐 종이에 적어 정리해 보세요.",
        "흐름에 맡기고 유연하게 대처해 보세요.",
        "조용히 산책하며 마음을 비워 보세요.",
        "주변의 조언을 귀담아들어 보세요.",
        "중요한 답장은 한 박자 늦게 보내 보세요.",
        "따뜻한 물로 몸을 풀고 푹 쉬어 보세요.",
    ],
}

# daily_tip 길이 안내(공백 포함)
TIP_MIN_CHARS = 40
TIP_MAX_CHARS = 74


def season_key(target: date) -> str:
    return SEASON_BY_MONTH.get(target.month, "winter")


def season_ko(target: date) -> str:
    return SEASON_KO[season_key(target)]


def _pick_tip_candidate(target: date, g: DayGanji) -> str:
    """날짜·일진·계절로 결정되는 고유 조합(결정적 — 웹 스튜디오 JS와 같은 계산식)."""
    season = season_key(target)
    openers = TIP_OPENERS[g.element][season]
    actions = TIP_ACTIONS[g.element]
    yday = target.timetuple().tm_yday
    # 60갑자 index + 올해 일수 + 연도를 섞어 60일 주기로 같은 문장이 반복되지 않게 한다.
    seed1 = g.index * 37 + yday * 13 + target.year * 3
    seed2 = g.index * 53 + yday * 17 + target.year * 7
    opener = openers[seed1 % len(openers)]
    action = actions[seed2 % len(actions)]
    if not opener.endswith((".", "!", "?", "요")):
        opener = opener + "."
    elif opener.endswith("요"):
        opener = opener + "."
    return f"{g.name}일인 오늘은 {opener} {action}"


def _clip_tip(text: str, g: DayGanji) -> str:
    """45~70자 안팎으로 맞춘다(너무 짧으면 오행에 맞는 짧은 덧붙임, 너무 길면 두 번째 조언으로 교체)."""
    text = " ".join(str(text).split())
    if TIP_MIN_CHARS <= len(text) <= TIP_MAX_CHARS:
        return text
    if len(text) < TIP_MIN_CHARS:
        tails = {
            "wood": "작은 시작이 복을 불러요.",
            "fire": "따뜻한 마음이 복을 불러요.",
            "earth": "차분함이 복을 지켜 줘요.",
            "metal": "깔끔함이 복을 불러요.",
            "water": "여유가 복을 불러요.",
        }
        cand = f"{text} {tails.get(g.element, '좋은 기운이 함께해요.')}"
        if len(cand) <= TIP_MAX_CHARS:
            return cand
        return text
    # 너무 길면 다른(짧은) 조언으로 교체
    season = season_key(g.date)
    for opener in TIP_OPENERS[g.element][season]:
        for action in TIP_ACTIONS[g.element]:
            cand = f"{g.name}일인 오늘은 {opener} {action}"
            if TIP_MIN_CHARS <= len(cand) <= TIP_MAX_CHARS:
                return cand
    return text[: TIP_MAX_CHARS].rstrip()


def build_daily_tip(target: date, g: DayGanji | None = None, lang: str = "ko") -> str:
    """날짜의 60갑자 일진·천간 오행·계절에 맞는 오늘의 한 줄 팁을 만든다(ko/zh/en)."""
    lang = langs.normalize_lang(lang)
    g = g or day_ganji(target)
    if lang == "zh":
        return _build_daily_tip_zh(target, g)
    if lang == "en":
        return _build_daily_tip_en(target, g)
    return _clip_tip(_pick_tip_candidate(target, g), g)


def _build_daily_tip_zh(target: date, g: DayGanji) -> str:
    """중국어 오늘의 팁 — 일진 천간 오행 × 계절 문구 뱅크(결정적)."""
    season = season_key(target)
    openers = banks.ZH_TIP_OPENERS[g.element][season]
    actions = banks.ZH_TIP_ACTIONS[g.element]
    yday = target.timetuple().tm_yday
    seed1 = g.index * 37 + yday * 13 + target.year * 3
    seed2 = g.index * 53 + yday * 17 + target.year * 7
    opener = openers[seed1 % len(openers)]
    action = actions[seed2 % len(actions)]
    text = f"{g.hanja}日，{opener}。{action}"
    if len(text) < 20:
        text = f"{text}{banks.ZH_TIP_TAILS.get(g.element, '好运常伴。')}"
    if len(text) > 70:
        for opener2 in openers:
            cand = f"{g.hanja}日，{opener2}。{action}"
            if 18 <= len(cand) <= 70:
                return cand
        return text[:70].rstrip()
    return text


def _build_daily_tip_en(target: date, g: DayGanji) -> str:
    """영어 오늘의 팁 — 웨스턴 4원소(일진 천간 오행 변환) × 계절 문구 뱅크(결정적)."""
    season = season_key(target)
    el = langs.STEM_TO_WESTERN.get(g.element, "earth")
    openers = banks.EN_TIP_OPENERS[el][season]
    actions = banks.EN_TIP_ACTIONS[el]
    yday = target.timetuple().tm_yday
    seed1 = g.index * 37 + yday * 13 + target.year * 3
    seed2 = g.index * 53 + yday * 17 + target.year * 7
    opener = openers[seed1 % len(openers)]
    action = actions[seed2 % len(actions)]
    text = f"{opener}. {action}"
    if len(text) < 50:
        text = f"{text} {banks.EN_TIP_TAILS.get(el, 'Good energy is with you today.')}"
    if len(text) > 160:
        return text[:157].rstrip() + "…"
    return text


def _join_zodiacs(names: list[str]) -> str:
    """['토끼띠','양띠','개띠','돼지띠'] → '토끼띠와 양띠, 개띠, 돼지띠'."""
    names = [str(n).strip() for n in names if str(n).strip()]
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    # '~띠'는 모두 모음(ㅣ)으로 끝나므로 '와'를 쓴다.
    return f"{names[0]}와 " + ", ".join(names[1:])


def best_zodiac_names(relations: list[Any]) -> list[str]:
    """오늘 가장 좋은(대길 ○) 띠 이름 목록 — 최소한 일진과 같은 띠(본명일)가 포함된다."""
    best = [r.zodiac.name for r in relations if r.grade == "○"]
    if not best:
        # 이론상 없을 수 없지만(본명일 ○), 방어적으로 △ 등급으로 채운다.
        best = [r.zodiac.name for r in relations if r.grade == "△"][:2]
    return best


def _tip_action_clause(daily_tip: str) -> str:
    """daily_tip의 둘째 문장(실천 조언)을 이어 읽기 좋은 '~보시고,' 형태로 다듬는다."""
    text = " ".join(str(daily_tip or "").split())
    if not text:
        return ""
    parts = [p.strip() for p in text.split(". ") if p.strip()]
    action = parts[-1] if len(parts) > 1 else text
    action = action.rstrip(".。")
    for tail, repl in (
        ("보세요", "보시고"),
        ("하세요", "하시고"),
        ("마세요", "마시고"),
        ("좋아요", "좋고"),
        ("좋습니다", "좋고"),
        ("예요", "이고"),
    ):
        if action.endswith(tail):
            action = action[: -len(tail)] + repl
            break
    return action + ","


def compose_narration_script(
    date_label: str,
    ganji_name: str,
    element_key: str,
    animal: str,
    best_names: list[str],
    daily_tip: str,
    compact: bool = False,
) -> str:
    """날짜·일진·오행·대길 띠·daily_tip·CTA를 구어체 낭독용 대본으로 묶는다.

    예: "12월 19일 토요일, 오늘은 정묘일이에요. 따뜻한 불기운이 도는 토끼의 날이라
        토끼띠와 양띠, 개띠, 돼지띠가 특히 좋습니다. {daily_tip의 실천 조언},
        내 띠를 찾으셨다면 화면을 두 번 눌러 복 받아 가세요!"
    compact=True 면 약 8~10초 분량의 짧은 버전(날짜·일진·오행·대길 띠·CTA)을 만든다.
    """
    spoken = ELEMENT_SPOKEN.get(element_key, "좋은 기운이 도는")
    z = _join_zodiacs(best_names)
    if compact:
        # 5~8초 분량 — 띠 이름은 가운뎃점으로 줄여 읽는다.
        zs = "·".join(str(n).replace("띠", "") for n in (best_names or [])[:4])
        head = f"{date_label}, {ganji_name}일이에요."
        mid = f" {zs}띠가 특히 좋아요." if zs else ""
        return f"{head}{mid} {NARRATION_CTA_SHORT}"
    parts = [f"{date_label}, 오늘은 {ganji_name}일이에요."]
    if z:
        parts.append(f"{spoken} {animal}의 날이라 {z}가 특히 좋습니다.")
    else:
        parts.append(f"{spoken} {animal}의 날이에요.")
    action = _tip_action_clause(daily_tip)
    if action:
        parts.append(action)
    parts.append(NARRATION_CTA)
    return " ".join(parts)


def build_narration_script(
    target: date, g: DayGanji | None = None, daily_tip: str | None = None, compact: bool = False, lang: str = "ko"
) -> str:
    """날짜와 일진으로 낭독용 나레이션 대본을 만든다(규칙 기반 · ko/zh/en)."""
    from .models import format_date_label

    lang = langs.normalize_lang(lang)
    g = g or day_ganji(target)
    tip = daily_tip if (daily_tip is not None and str(daily_tip).strip()) else build_daily_tip(target, g, lang)
    if lang == "zh":
        return _build_narration_zh(target, g, tip, compact)
    if lang == "en":
        return _build_narration_en(target, g, tip, compact)
    rels = all_relations(g)
    return compose_narration_script(
        format_date_label(target), g.name, g.element, g.animal, best_zodiac_names(rels), tip, compact=compact
    )


def _last_sentence(text: str, lang: str = "ko") -> str:
    """오늘의 팁에서 실천 조언 문장(마지막 문장)을 꺼낸다."""
    t = " ".join(str(text or "").split())
    if not t:
        return ""
    if lang == "zh":
        parts = [p.strip() for p in t.split("。") if p.strip()]
        return (parts[-1] if len(parts) > 1 else t) + "。"
    if lang == "en":
        parts = [p.strip() for p in t.split(". ") if p.strip()]
        out = parts[-1] if len(parts) > 1 else t
        return out if out.endswith((".", "!", "?")) else out + "."
    return _tip_action_clause(t)


def _zh_animal_of(g: DayGanji) -> str:
    return langs.ZH_ZODIAC_NAMES[g.branch_idx % 12]


def _build_narration_zh(target: date, g: DayGanji, daily_tip: str, compact: bool = False) -> str:
    label = langs.format_date_label(target, "zh")
    rels = all_relations(g, "zh")
    names = best_zodiac_names(rels)
    if compact:
        zs = "、".join(f"属{n}" for n in names[:4])
        mid = f"{zs}运势最旺。" if zs else ""
        return f"{label}，{g.hanja}日。{mid}{banks.ZH_NARRATION_CTA_SHORT}"
    spoken = banks.ZH_ELEMENT_SPOKEN.get(g.element, "平和的气场")
    animal = _zh_animal_of(g)
    parts = [f"{label}，今天是{g.hanja}日，{spoken}环绕的{animal}日。"]
    if names:
        parts.append(f"{'、'.join('属' + n for n in names[:4])}的朋友运势最旺。")
    action = _last_sentence(daily_tip, "zh")
    if action:
        parts.append(action)
    parts.append(banks.ZH_NARRATION_CTA)
    return "".join(parts)


def _join_and_en(names: list[str]) -> str:
    names = [n for n in names if n]
    if not names:
        return ""
    if len(names) == 1:
        return names[0]
    if len(names) == 2:
        return f"{names[0]} and {names[1]}"
    return ", ".join(names[:-1]) + f", and {names[-1]}"


def _build_narration_en(target: date, g: DayGanji, daily_tip: str, compact: bool = False) -> str:
    label = langs.format_date_long(target, "en")
    vibe = langs.day_vibe(target, g.element)
    rels = western_relations(target)
    trine = [r.zodiac.name for r in rels if r.category == "trine"]
    boost = [r.zodiac.name for r in rels if r.category == "boost"]
    if compact:
        best = trine + boost
        return (
            f"{label} — a {vibe['spoken']} day. {_join_and_en(best[:4])} shine today. "
            f"{banks.EN_NARRATION_CTA_SHORT}"
        )
    parts = [f"It's {label} — a {vibe['spoken']} day."]
    el_day = langs.WESTERN_ELEMENT_EN[vibe["day_element"]]
    el_week = langs.WESTERN_ELEMENT_EN[vibe["weekday_element"]]
    if trine and boost:
        parts.append(
            f"{el_day} signs {_join_and_en(trine)} are in harmony, and {el_week} signs {_join_and_en(boost)} "
            f"get a boost from the {vibe['planet_en']}."
        )
    elif trine:
        parts.append(f"{el_day} signs {_join_and_en(trine)} are in harmony today.")
    action = _last_sentence(daily_tip, "en")
    if action:
        parts.append(action)
    parts.append(banks.EN_NARRATION_CTA)
    return " ".join(parts)


def is_usable_daily_tip(text: str | None, lang: str = "ko") -> bool:
    s = " ".join(str(text or "").split())
    lang = langs.normalize_lang(lang)
    if lang == "zh":
        return 12 <= len(s) <= 120
    if lang == "en":
        return 20 <= len(s) <= 220
    return 20 <= len(s) <= 140


def is_usable_narration_script(text: str | None, lang: str = "ko") -> bool:
    s = " ".join(str(text or "").split())
    lang = langs.normalize_lang(lang)
    if lang == "zh":
        return len(s) >= 20
    if lang == "en":
        return len(s) >= 40
    return len(s) >= 30


__all__ = [
    "NARRATION_CTA",
    "NARRATION_CTA_SHORT",
    "ELEMENT_SPOKEN",
    "SEASON_BY_MONTH",
    "SEASON_KO",
    "TIP_OPENERS",
    "TIP_ACTIONS",
    "season_key",
    "season_ko",
    "build_daily_tip",
    "best_zodiac_names",
    "compose_narration_script",
    "build_narration_script",
    "is_usable_daily_tip",
    "is_usable_narration_script",
]
