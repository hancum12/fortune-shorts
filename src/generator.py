"""12띠 운세 자동 생성기 (전통 명리 60갑자 일진 + 12띠 상성 기반).

- src/ganji.py 가 양력 날짜 → 오늘의 60갑자 일진(예: 병인일)과 12띠별 전통 상성
  (본명일·육합·삼합·상충·형·해·파·평)을 계산하고, 그 결과로 등급(○/△/!)과 근거 라벨을 정한다.
- TemplateFortuneSource : API 키 없이도 그 상성에 맞는 두 줄 생활 운세를 문구 뱅크에서 조합한다.
- LLMFortuneSource      : GEMINI_API_KEY / OPENAI_API_KEY 가 있으면 urllib.request 만으로
  Gemini 또는 OpenAI REST API를 호출해 '일진 + 띠별 상성'을 프롬프트에 넣어 운세를 생성한다.
  실패하면 TemplateFortuneSource로 폴백한다.
"""
from __future__ import annotations

import json
import logging
import os
import random
import re
import time
import urllib.error
import urllib.request
from dataclasses import replace
from datetime import date
from pathlib import Path
from typing import Any

from .errors import FortuneDataError, FortuneShortsError
from . import langs
from . import langs_banks as banks
from .ganji import (
    DayGanji,
    ZodiacRelation,
    all_relations,
    day_ganji,
    describe_day,
    relations_for,
    western_relations,
    zodiac_relation,
)
from .loader import MAX_LINE_CHARS, FortuneSource, validate_fortunes
from .models import (
    EN_SIGN_INFOS,
    ZODIAC_INFOS,
    ZODIAC_NAMES,
    FortuneDay,
    format_date_label,
    infos_for_lang,
    resolve_item,
    resolve_zodiac,
)
from .fortune_generator import (
    NARRATION_CTA,
    best_zodiac_names,
    build_daily_tip,
    build_narration_script,
    is_usable_daily_tip,
    is_usable_narration_script,
)
from .theme import ELEMENT_META

logger = logging.getLogger(__name__)


# --------------------------------------------------------------------------- #
# 출생연도 계산 (레퍼런스 이미지와 동일한 규칙)
# --------------------------------------------------------------------------- #
def compute_birth_years(info: Any, target_year: int) -> list[int]:
    """레퍼런스 표기 규칙으로 출생연도 목록을 만든다.

    - target_year 기준 만 27세 이상(성인이 된 세대)의 가장 최근 해당 띠 해를 구한다.
    - 그 해가 1994년 이상이면 5개, 아니면 4개를 12년 간격으로 나열한다.
      (2026년 기준 쥐띠: 1948·60·72·84·96 / 개띠: 1946·58·70·82·94 / 말띠: 1954·66·78·90 — 레퍼런스 이미지와 동일)
    """
    latest = target_year - 27
    while latest % 12 != info.year_mod:
        latest -= 1
    count = 5 if latest >= 1994 else 4
    return [latest - 12 * i for i in range(count - 1, -1, -1)]


# --------------------------------------------------------------------------- #
# 상성(관계)별 두 줄 운세 문구 뱅크 (각 줄 24자 이하 구어체)
#   same=본명일(○), yukhap=육합(○), samhap=삼합(○), chung=상충(!),
#   hyeong=형(!), hae=해(!), pa=파(△), pyeong=평(△)
# --------------------------------------------------------------------------- #
RELATION_BANK: dict[str, list[tuple[str, str]]] = {
    "same": [
        ("내 띠 날, 기운이 활짝 열려요", "하고 싶던 일 자신 있게 해 봐요"),
        ("내 띠 날, 힘과 자신감이 넘쳐요", "평소 망설인 일 도전해 봐요"),
        ("오늘은 내 띠의 날이에요", "기분 좋은 일이 먼저 찾아와요"),
        ("기운이 세게 솟는 날이에요", "중요한 일은 과감하게 밀고 가요"),
        ("내 띠가 힘을 실어 주는 날", "나를 위해 쓰는 돈은 아끼지 마요"),
        ("의욕이 넘쳐 앞만 보게 돼요", "속도를 조금만 조절하면 완벽해요"),
        ("자신감이 차오르는 하루예요", "첫걸음 내딛기에 딱 좋은 날이에요"),
        ("내 기운이 가장 밝게 빛나요", "좋아하는 사람에게 마음 표현해요"),
        ("운이 내 편으로 기우는 날", "잡히는 기회 놓치지 마세요"),
        ("기분이 좋아 웃음이 번져요", "주변에도 좋은 기운 나눠 줘요"),
        ("결정이 빠르고 시원시원한 날", "오래 고민한 일은 오늘 정해요"),
        ("몸이 가볍고 마음도 맑아요", "바깥 활동을 즐겨 보세요"),
    ],
    "yukhap": [
        ("귀인이 도와주는 날이에요", "먼저 손 내밀면 더 좋아요"),
        ("사람과 사람이 잘 이어져요", "오래된 인연에 연락해 봐요"),
        ("도움 주고받기 좋은 날이에요", "부탁할 일은 솔직하게 말해요"),
        ("반가운 소식이 귀를 두드려요", "메시지 한 번 더 확인해 보세요"),
        ("화합이 잘 이루어지는 날", "웃으며 맞장구쳐 주세요"),
        ("누군가의 한마디가 힘이 돼요", "고마운 마음 표현해 봐요"),
        ("팀으로 움직이면 시너지가 나요", "내 역할에 집중해 보세요"),
        ("좋은 인연이 새로 맺어져요", "모임에 나가면 반가운 일 있어요"),
        ("윗사람의 배려가 따뜻해요", "겸손하게 감사 인사해요"),
        ("가족과의 대화가 순조로워요", "저녁에 한 끼 같이 나눠요"),
        ("거래나 계약이 잘 풀리는 날", "조건을 꼼꼼히 확인해 보세요"),
        ("누군가에게 힘을 주는 날이에요", "칭찬 한마디 건네 봐요"),
    ],
    "samhap": [
        ("일이 술술 풀려 나가는 날이에요", "밀려 있던 일 순서대로 해요"),
        ("협력운이 좋아 함께하면 커요", "동료에게 먼저 의논해 봐요"),
        ("추진력이 좋아 결실이 보여요", "중요한 일은 오전에 밀고 가요"),
        ("기회가 여러 길로 열려요", "망설인 제안 받아들여 봐요"),
        ("재물운이 함께 따라오는 날", "계획한 지출을 점검해 봐요"),
        ("사람을 통해 길이 트여요", "모임이나 약속에 나가 보세요"),
        ("집중력이 좋아 성과가 나요", "방해 요소는 잠시 멀리해요"),
        ("꾸준한 노력이 빛을 봐요", "마무리 작업을 끝내면 좋아요"),
        ("문제 해결에 지혜가 생겨요", "하나씩 풀어 가면 돼요"),
        ("앞으로 나아가기 좋은 날", "작은 목표부터 이뤄 나가요"),
        ("좋은 소문이 퍼져 나가요", "자신의 성과를 자랑해도 돼요"),
        ("팀워크가 빛을 발하는 날", "서로의 강점을 살려 봐요"),
        ("협상이나 발표가 잘 돼요", "준비한 자료를 믿고 가요"),
    ],
    "chung": [
        ("변동이 생기기 쉬운 날이에요", "일정은 여유 있게 잡아 두세요"),
        ("말 한마디에 오해가 생겨요", "답장은 한 박자 늦게 보내요"),
        ("길에서 서두르기 쉬워요", "건널목에선 꼭 멈춰요"),
        ("일정이 바뀌거나 어긋날 수 있어요", "확인 문자 한 번 더 보내요"),
        ("감정이 앞서기 쉬운 날이에요", "한숨 쉬고 대답해요"),
        ("이동이나 운전 중 조심하세요", "서두르지 말고 한 번 더 살펴요"),
        ("부딪힘이 있더라도 참아 보세요", "오늘은 한 템포 쉬어가요"),
        ("계획이 틀어질 수 있는 날", "대안을 하나쯤 준비해 둬요"),
        ("약속 시간이 엇갈릴 수 있어요", "조금 일찍 나서면 여유로워요"),
        ("전화나 메시지를 놓치기 쉬워요", "알림을 한 번 더 확인해요"),
        ("물건을 두고 가기 쉬운 날", "나가기 전 주머니 한 번 챙겨요"),
        ("기분 기복이 크면 일이 꼬여요", "중요한 결정은 내일로 미뤄요"),
    ],
    "hyeong": [
        ("감정이 날카로워지기 쉬워요", "말끝에 웃음을 붙여 보세요"),
        ("작은 일에 예민해질 수 있어요", "한숨 쉬고 대답해요"),
        ("약속이나 규칙을 꼭 확인하세요", "서류와 계약은 꼼꼼히 봐요"),
        ("오해가 쌓이지 않게 조심해요", "오늘은 참고 내일 얘기해요"),
        ("사소한 말다툼이 생길 수 있어요", "한 박자 쉬고 말해요"),
        ("몸의 피로가 감정으로 올라와요", "푹 쉬고 천천히 움직여요"),
        ("윗사람과 의견이 부딪힐 수 있어요", "겸손하게 듣고 맞춰 가요"),
        ("실수가 생기지 않게 한 번 더 확인", "서두르지 않는 게 약이에요"),
        ("기분이 가라앉기 쉬운 날이에요", "좋아하는 노래 들으며 기분 전환해요"),
        ("시비가 붙어도 웃어 넘겨요", "말다툼은 피하는 게 이득이에요"),
        ("예민해진 마음을 다스려요", "잠깐 산책하고 오면 괜찮아요"),
        ("규칙을 어기면 일이 꼬여요", "원칙대로만 처리해요"),
    ],
    "hae": [
        ("배신감을 느낄 수 있는 날이에요", "비밀은 가슴에 묻어 두세요"),
        ("뒤에서 말이 오갈 수 있어요", "구설에는 대꾸하지 않아요"),
        ("믿었던 사람에게 서운할 수 있어요", "좋은 쪽으로 들어 보세요"),
        ("귀가 얇아지기 쉬워요", "남의 말에 휘둘리지 마요"),
        ("음식이나 약을 챙겨 먹어요", "자극적인 건 잠깐 참아요"),
        ("신뢰 문제가 생기지 않게 조심", "확인과 소통을 꼼꼼히 해요"),
        ("피싱이나 사기에 조심해요", "돈 얘기는 한 번 더 의심해요"),
        ("서운한 일이 있어도 티 내지 마요", "한숨 쉬고 넘기면 괜찮아요"),
        ("약속이 어긋날 수 있어요", "확인 문자 한 번 더 보내요"),
        ("오해받기 쉬운 날이에요", "표현을 조금 더 친절하게 해요"),
        ("소문에 휘둘리지 않으려 노력해요", "사실만 확인하고 판단해요"),
        ("혼자보다 함께일 때 실수를 줄여요", "동료와 서로 확인해요"),
    ],
    "pa": [
        ("작은 일이 살짝 어긋날 수 있어요", "순서를 바꾸면 오히려 수월해요"),
        ("계획이 조금 틀어져도 전진하세요", "여유를 두고 다시 맞춰요"),
        ("컨디션이 들쑥날쑥한 날이에요", "무리하지 말고 페이스 조절해요"),
        ("일이 중간에 끊길 수 있어요", "하던 것부터 마무리해요"),
        ("지출이 살짝 새어 나갈 수 있어요", "필요한 것만 골라서 써요"),
        ("집중이 잘 안 되는 시간 있어요", "짧게 쉬고 다시 시작해요"),
        ("주변이 어수선해 정신이 없어요", "하나씩만 처리해요"),
        ("기대만큼은 아닐 수 있어요", "작은 것에도 만족해 보세요"),
        ("약속이 미뤄질 수 있어요", "다른 일을 먼저 해 두면 좋아요"),
        ("생각이 많아지는 하루예요", "머릿속을 종이에 적어 내려요"),
        ("오후로 갈수록 기운이 빠져요", "물 한 잔 마시고 스트레칭해요"),
        ("컨디션 챙기며 오늘을 버텨내요", "일찍 자고 푹 쉬는 게 최고예요"),
    ],
    "pyeong": [
        ("무난하게 흘러가는 하루예요", "서두르지 않고 순서대로 해요"),
        ("몸이 조금 무거운 날이에요", "따뜻하게 입고 천천히 걸어요"),
        ("익숙한 길이 편하게 느껴져요", "새 일은 다음 주로 미뤄도 돼요"),
        ("평소처럼만 하면 괜찮아요", "루틴을 지키면 마음이 편해요"),
        ("해야 할 일을 쌓아 두는 날", "중요한 것부터 하나만 잡아요"),
        ("감정 기복이 살짝 있는 날", "결정은 저녁 이후로 미뤄요"),
        ("주변이 분주해 정신이 없어요", "잠깐 숨 고르고 내 속도로 가요"),
        ("작은 실수로 마음이 쓰여요", "누구나 있는 일, 툭툭 털어요"),
        ("생각이 많아지는 하루예요", "머릿속을 종이에 적어 내려요"),
        ("무난하지만 조용한 하루예요", "차 한 잔의 여유를 즐겨요"),
        ("일이 제 속도로 안 풀려요", "재촉하지 말고 기다려 봐요"),
        ("주변과 비교하기 쉬운 날이에요", "내 걸음이면 충분해요"),
        ("평범한 하루라 심심해도 괜찮아요", "좋아하는 노래 한 곡 들어요"),
    ],
}


# --------------------------------------------------------------------------- #
# 오프라인 생성기 (일진 + 상성 기반)
# --------------------------------------------------------------------------- #
class TemplateFortuneSource(FortuneSource):
    """날짜의 60갑자 일진과 12띠 상성(또는 웨스턴 별자리 원소 상성)에 따라 내장 문구 뱅크에서 운세를 조합한다."""

    name = "local"

    def __init__(self, seed_salt: str = "", lang: str = "ko") -> None:
        self.seed_salt = seed_salt
        self.lang = langs.normalize_lang(lang)

    def describe(self) -> str:
        if self.lang == "zh":
            return "TemplateFortuneSource (十二生肖 일진·상성 기반 내장 생성기)"
        if self.lang == "en":
            return "TemplateFortuneSource (Western zodiac element 기반 내장 생성기)"
        return "TemplateFortuneSource (일진·상성 기반 내장 생성기)"

    def _bank(self) -> dict[str, list[tuple[str, str]]]:
        if self.lang == "zh":
            return banks.ZH_RELATION_BANK
        if self.lang == "en":
            return banks.EN_RELATION_BANK
        return RELATION_BANK

    def generate_entries(self, target: date) -> list[dict[str, Any]]:
        lang = self.lang
        g = day_ganji(target)
        rng = random.Random(f"fortune-shorts-ganji-v1:{self.seed_salt}:{target.isoformat()}:{g.index}")
        used: dict[str, set[int]] = {}
        entries: list[dict[str, Any]] = []
        if lang == "en":
            rels = western_relations(target, "en")
            bank_all = self._bank()
            for info, rel in zip(EN_SIGN_INFOS, rels):
                bank = bank_all[rel.category]
                already = used.setdefault(rel.category, set())
                choices = [i for i in range(len(bank)) if i not in already] or list(range(len(bank)))
                idx = rng.choice(choices)
                already.add(idx)
                line1, line2 = bank[idx]
                entries.append(
                    {
                        "zodiac": info.name,
                        "years": [],
                        "text": f"{line1}\n{line2}",
                        "icon": rel.grade,
                        "basis": rel.label,
                        "relation": rel.relation,
                        "basis_summary": rel.summary,
                        "range": info.date_range,
                    }
                )
            return entries

        infos = infos_for_lang(lang)
        bank_all = self._bank()
        for info in infos:
            rel: ZodiacRelation = zodiac_relation(g, info, lang)
            bank = bank_all[rel.category]
            already = used.setdefault(rel.category, set())
            choices = [i for i in range(len(bank)) if i not in already] or list(range(len(bank)))
            idx = rng.choice(choices)
            already.add(idx)
            line1, line2 = bank[idx]
            entries.append(
                {
                    "zodiac": info.name,
                    "years": compute_birth_years(info, target.year),
                    "text": f"{line1}\n{line2}",
                    "icon": rel.grade,
                    "basis": rel.label,
                    "relation": rel.relation,
                    "basis_summary": rel.summary,
                }
            )
        return entries

    def get_day(self, target: date) -> FortuneDay:
        lang = self.lang
        g = day_ganji(target)
        entries = self.generate_entries(target)
        source_label = {
            "ko": f"일진·상성 내장 생성기 ({target.isoformat()})",
            "zh": f"十二生肖 内置生成器 ({target.isoformat()})",
            "en": f"Western zodiac built-in generator ({target.isoformat()})",
        }.get(lang, f"일진·상성 내장 생성기 ({target.isoformat()})")
        day = validate_fortunes(
            entries, target, source_label,
            day_ganji=g.full_label, day_ganji_name=g.day_label, day_ganji_hanja=g.hanja, day_ganji_index=g.index,
            lang=lang,
        )
        return day


# --------------------------------------------------------------------------- #
# LLM 생성기 (Gemini / OpenAI REST, urllib만 사용)
# --------------------------------------------------------------------------- #
# 2026-12 기준: gemini-2.0-flash는 API에서 종료(404)됐고, Gemini 3.8 Flash를 권장한다.
DEFAULT_GEMINI_MODEL = "gemini-3.8-flash"
DEFAULT_OPENAI_MODEL = "gpt-4o-mini"

# HTTP 429(할당량·과부하) / 5xx 일시 오류 / 연결 실패는 잠시 후 재시도
_TRANSIENT_HINTS = (
    "HTTP 429", "HTTP 500", "HTTP 502", "HTTP 503", "HTTP 504", "UNAVAILABLE", "high demand",
    "연결 실패", "응답 시간 초과", "timed out",
)


def _is_transient_error(message: str) -> bool:
    return any(h in message for h in _TRANSIENT_HINTS)


_SYSTEM_PROMPT = langs.GEMINI_SYSTEM_PROMPT["ko"]


def _build_prompt_ko(target: date, g: DayGanji, relations: list[ZodiacRelation]) -> str:
    label = format_date_label(target)
    rel_lines = []
    for r in relations:
        rel_lines.append(
            f"- {r.zodiac.name}: {r.grade}({r.grade_label}) / {r.relation} / 근거: {r.label} / 해설: {r.summary}"
        )
    rel_text = "\n".join(rel_lines)
    return (
        f"날짜: {target.isoformat()} ({label})\n"
        f"오늘의 60갑자 일진: {g.full_label} (일진 index {g.index}, 천간 {g.stem}{g.stem_hanja}, 지지 {g.branch}{g.branch_hanja})\n"
        f"오늘 천간의 오행: {g.element_label} {ELEMENT_META[g.element]['name']} 기운 · 계절: {target.month}월 ({target.month}월의 계절감 반영)\n"
        "아래는 오늘 일진의 지지와 각 띠(지지)의 전통 상성 판정 결과입니다. 이미 등급(○ 길 / △ 보통 / ! 주의)과 근거는 확정되어 있으니, "
        "각 띠의 두 줄 운세 문구를 이 상성 근거에 딱 맞게 써 주세요.\n"
        f"{rel_text}\n\n"
        "작성 규칙:\n"
        "1) 위 12띠를 빠짐없이 정확히 한 번씩 포함합니다.\n"
        "2) 각 띠의 운세는 두 줄, 한 줄에 8~16자의 한국어 구어체 문장입니다. "
        "예: '일이 술술 풀려 나가는 날이에요' / '밀려 있던 일 순서대로 해요'. 이모지/영문/따옴표 금지.\n"
        "3) 반드시 상성 근거와 어울리게 씁니다: 본명일·육합·삼합·길(○)은 좋은 기운과 추천 행동, "
        "상충·형·해·주의(!)는 조심할 점과 한 템포 쉬어가는 조언, 파·평·보통(△)은 무난한 흐름과 루틴·정리 조언.\n"
        "4) 특정인의 죽음·질병·사고 같은 불안한 예언이나 단정적 위험 문구는 쓰지 않습니다.\n"
        "5) daily_tip: 오늘의 일진(천간 오행·지지 띠)과 계절(월)에 맞는 다정하고 실용적인 생활 한 줄 팁. "
        "공백 포함 45~70자, 두 문장 이내, 날짜마다 달라야 합니다. "
        "예: '정묘일인 오늘은 따뜻한 말 한마디가 큰 복을 부르는 날이에요. 서두르지 말고 오후 약속을 한 번 더 챙겨 보세요.' "
        "이모지/영문/따옴표 금지.\n"
        "6) narration_script: 쇼츠 인트로에서 읽을 낭독용 대본. "
        "'12월 19일 토요일, 오늘은 정묘일이에요. 따뜻한 불기운이 도는 토끼의 날이라 토끼띠와 양띠, 개띠, 돼지띠가 특히 좋습니다. "
        "{daily_tip} 두 번 톡톡 누르고, 무료 사주는 고정 댓글 운명당에서 받아 보세요!' 와 같은 형식으로, "
        "날짜·일진·오행·가장 좋은(○ 대길) 띠·daily_tip·마무리 CTA를 자연스러운 구어체로 담습니다. 따옴표 금지.\n"
        "7) 출력은 아래 JSON 스키마와 정확히 같은 JSON 객체 하나만 출력합니다. icon은 위에서 확정된 등급을 그대로 적습니다.\n"
        '{"daily_tip":"...","narration_script":"...","fortunes":[{"zodiac":"쥐띠","text":"첫째 줄\\n둘째 줄","icon":"○"}, ...]}'
    )


def _build_prompt_zh(target: date, g: DayGanji, relations: list[ZodiacRelation]) -> str:
    label = langs.format_date_label(target, "zh")
    zh_animal = langs.ZH_ZODIAC_NAMES[g.branch_idx % 12]
    rel_lines = []
    for r in relations:
        rel_lines.append(f"- {r.zodiac.name}: {r.grade}（{r.grade_label}） / {r.relation} / 依据: {r.label} / 解读: {r.summary}")
    rel_text = "\n".join(rel_lines)
    return (
        f"日期: {target.isoformat()}（{label}）\n"
        f"今日六十甲子日干支: {g.hanja}日（{zh_animal}日，index {g.index}，天干 {g.stem_hanja}，地支 {g.branch_hanja}）\n"
        f"今日天干五行: {langs.ELEMENT_LABELS['zh'][g.element]} · 季节: {target.month}月\n"
        "下面是今日地支与十二生肖的传统合冲关系判定结果。等级（○ 大吉 / △ 平稳 / ! 注意）与依据已经确定，请按这些关系统计为每个生肖写两句运势。\n"
        f"{rel_text}\n\n"
        "写作规则:\n"
        "1) 十二生肖全部列出，每个准确出现一次，zodiac 使用简体中文单字名：鼠、牛、虎、兔、龙、蛇、马、羊、猴、鸡、狗、猪。\n"
        "2) 每个生肖的运势写两行，每行 6~12 个汉字的自然简体中文短句。例：'贵人暗中相助' / '主动开口更顺利'。不要用表情符号、英文、引号。\n"
        "3) 必须与合冲依据相符：本命日·六合·三合·大吉(○)写好运和推荐行动，相冲·相刑·相害·注意(!)写需留意之处和缓一缓的建议，相破·平·平稳(△)写平顺的节奏和整理·日常建议。\n"
        "4) 不要写某人死亡、疾病、事故这类令人不安的预言或绝对的危险语句。\n"
        "5) daily_tip: 贴合今日干支五行与季节的贴心实用生活小贴士，中文 15~45 字，两句话以内，每天不同。不要用表情符号、英文、引号。\n"
        "6) narration_script: 短视频开头朗读用口播稿。格式例：'12月20日 星期日，今天是戊辰日，稳重的土气环绕的龙日。属鼠、属龙、属猴、属鸡的朋友运势最旺。{daily_tip 的行动句} 找到你的生肖，双击接福！'，需包含日期、干支、五行、最旺的生肖（○ 大吉）、daily_tip、结尾 CTA。不要用引号。\n"
        "7) 只输出一个符合下方 JSON 结构的 JSON 对象。icon 直接使用上面已确定的等级（○ / △ / !）。\n"
        '{"daily_tip":"...","narration_script":"...","fortunes":[{"zodiac":"鼠","text":"第一行\\n第二行","icon":"○"}, ...]}'
    )


def _build_prompt_en(target: date, g: DayGanji, relations: list[ZodiacRelation]) -> str:
    label = langs.format_date_label(target, "en")
    vibe = langs.day_vibe(target, g.element)
    rel_lines = []
    for r in relations:
        rel_lines.append(f"- {r.zodiac.name}: {r.grade} ({r.grade_label}) / {r.relation} / basis: {r.label} / note: {r.summary}")
    rel_text = "\n".join(rel_lines)
    return (
        f"Date: {target.isoformat()} ({label}) — {vibe['vibe']}\n"
        f"Weekday ruler: {vibe['planet_en']} ({vibe['planet_sign_name']}, {langs.WESTERN_ELEMENT_EN[vibe['weekday_element']]} element) · "
        f"Day element: {langs.WESTERN_ELEMENT_EN[vibe['day_element']]} · Month: {target.month}\n"
        "Below is the Western element compatibility result for all 12 zodiac signs today. "
        "The grade (○ Great / △ Steady / ! Careful) and basis are already fixed — write two fortune lines per sign that match its basis.\n"
        f"{rel_text}\n\n"
        "Rules:\n"
        "1) Include all 12 signs exactly once using these English names: Aries, Taurus, Gemini, Cancer, Leo, Virgo, Libra, Scorpio, Sagittarius, Capricorn, Aquarius, Pisces.\n"
        "2) Two lines per sign, each a natural, friendly American English sentence of 3–7 words (about 15–34 characters). "
        "Example: 'Your element is in full flow today' / 'Go after what you really want'. No emoji, no quotes, no hashtags.\n"
        "3) Match the basis: trine·boost·Great (○) = lucky energy and a bold suggestion; flow·neutral·Steady (△) = balanced pace, routine, calm advice; clash·Careful (!) = something to be mindful of and a slower, softer approach.\n"
        "4) Never predict death, illness, accidents or anything scary or absolute.\n"
        "5) daily_tip: a warm, practical daily tip that fits today's Fire/Earth/Air/Water energy and the season. Two sentences max, 60–140 characters, different every day. No emoji, no quotes.\n"
        "6) narration_script: short spoken script for the video intro. Format example: \"It's Sunday, December 20 — a Fire and Earth day. Earth signs Taurus, Virgo, and Capricorn are in harmony, and Fire signs Aries, Leo, and Sagittarius get a boost from the Sun. {daily_tip action sentence} Double-tap your sign for good luck!\" Include date, day energy, the luckiest (○ Great) signs, daily_tip and the closing CTA. No quotes.\n"
        "7) Output only one JSON object matching the schema below. icon must repeat the fixed grade (○ / △ / !).\n"
        '{"daily_tip":"...","narration_script":"...","fortunes":[{"zodiac":"Aries","text":"First line\\nSecond line","icon":"○"}, ...]}'
    )


def _build_prompt(target: date, g: DayGanji, relations: list[ZodiacRelation], lang: str = "ko") -> str:
    lang = langs.normalize_lang(lang)
    if lang == "zh":
        return _build_prompt_zh(target, g, relations)
    if lang == "en":
        return _build_prompt_en(target, g, relations)
    return _build_prompt_ko(target, g, relations)


class LLMFortuneSource(FortuneSource):
    """Gemini / OpenAI REST API로 12띠 운세를 생성. 실패 시 fallback(기본: 내장 생성기)."""

    def __init__(
        self,
        provider: str,
        api_key: str | None = None,
        model: str | None = None,
        fallback: FortuneSource | None = None,
        timeout: int = 120,
        max_retries: int = 3,
        retry_backoff_sec: float = 1.5,
        logger_: logging.Logger | None = None,
        lang: str = "ko",
    ) -> None:
        self.lang = langs.normalize_lang(lang)
        self.provider = provider.lower().strip()
        if self.provider == "auto":
            if os.environ.get("GEMINI_API_KEY"):
                self.provider = "gemini"
            elif os.environ.get("OPENAI_API_KEY"):
                self.provider = "openai"
            else:
                self.provider = "local"
        self.api_key = (api_key or "").strip() or None
        if self.provider == "gemini":
            self.api_key = self.api_key or os.environ.get("GEMINI_API_KEY", "").strip() or None
            self.model = model or os.environ.get("GEMINI_MODEL", "").strip() or DEFAULT_GEMINI_MODEL
        elif self.provider == "openai":
            self.api_key = self.api_key or os.environ.get("OPENAI_API_KEY", "").strip() or None
            self.model = model or os.environ.get("OPENAI_MODEL", "").strip() or DEFAULT_OPENAI_MODEL
        else:
            self.model = model or ""
        self.fallback = fallback
        self.timeout = timeout
        self.max_retries = max(1, int(max_retries))
        self.retry_backoff_sec = max(0.0, float(retry_backoff_sec))
        self.logger = logger_ or logger
        self.last_provider_used = self.provider

    def describe(self) -> str:
        return f"LLMFortuneSource(provider={self.provider}, model={self.model}, lang={self.lang})"

    def _system_prompt(self) -> str:
        return langs.GEMINI_SYSTEM_PROMPT.get(self.lang, langs.GEMINI_SYSTEM_PROMPT["ko"])

    # ---- HTTP ------------------------------------------------------------ #
    def _http_post_json(self, url: str, payload: dict[str, Any], headers: dict[str, str]) -> dict[str, Any]:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")
        req.add_header("Content-Type", "application/json")
        for k, v in headers.items():
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                body = resp.read().decode("utf-8", errors="replace")
        except urllib.error.HTTPError as exc:
            detail = ""
            try:
                detail = exc.read().decode("utf-8", errors="replace")[:500]
            except Exception:  # noqa: BLE001
                pass
            raise FortuneShortsError(f"{self.provider} API 오류 HTTP {exc.code}: {detail or exc.reason}") from exc
        except TimeoutError as exc:
            raise FortuneShortsError(f"{self.provider} API 응답 시간 초과 ({self.timeout}초): {exc}") from exc
        except urllib.error.URLError as exc:
            if isinstance(exc.reason, TimeoutError) or "timed out" in str(exc.reason).lower():
                raise FortuneShortsError(f"{self.provider} API 응답 시간 초과 ({self.timeout}초): {exc.reason}") from exc
            raise FortuneShortsError(f"{self.provider} API 연결 실패: {exc.reason}") from exc
        try:
            return json.loads(body)
        except json.JSONDecodeError as exc:
            raise FortuneShortsError(f"{self.provider} API 응답이 JSON이 아닙니다: {body[:200]}") from exc

    def _call_gemini(self, prompt: str) -> str:
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        # Gemini 3.x Flash는 기본 thinking에 수십 초 이상 걸릴 수 있어, 문구 생성에는 thinking을 끈다(빠르고 저렴).
        try:
            thinking_budget = int(os.environ.get("GEMINI_THINKING_BUDGET", "0"))
        except ValueError:
            thinking_budget = 0
        payload = {
            "system_instruction": {"parts": [{"text": self._system_prompt()}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 0.95,
                "responseMimeType": "application/json",
                "thinkingConfig": {"thinkingBudget": thinking_budget},
            },
        }
        res = self._http_post_json(url, payload, {})
        try:
            parts = res["candidates"][0]["content"]["parts"]
            return "".join(p.get("text", "") for p in parts)
        except (KeyError, IndexError, TypeError) as exc:
            raise FortuneShortsError(f"Gemini 응답 구조가 예상과 다릅니다: {str(res)[:300]}") from exc

    def _call_openai(self, prompt: str) -> str:
        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": self.model,
            "temperature": 0.95,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": self._system_prompt()},
                {"role": "user", "content": prompt},
            ],
        }
        res = self._http_post_json(url, payload, {"Authorization": f"Bearer {self.api_key}"})
        try:
            return res["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise FortuneShortsError(f"OpenAI 응답 구조가 예상과 다릅니다: {str(res)[:300]}") from exc

    # ---- 응답 파싱 -------------------------------------------------------- #
    @staticmethod
    def _extract_json(text: str) -> Any:
        cleaned = text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            start = cleaned.find("{")
            end = cleaned.rfind("}")
            if start != -1 and end > start:
                try:
                    return json.loads(cleaned[start : end + 1])
                except json.JSONDecodeError:
                    pass
        raise FortuneShortsError(f"LLM 응답에서 JSON을 찾지 못했습니다: {text[:200]!r}")

    def _entries_from_response(self, raw_text: str, target: date, g: DayGanji) -> tuple[list[dict[str, Any]], str, str]:
        lang = self.lang
        max_line = 46 if lang == "en" else (24 if lang == "zh" else MAX_LINE_CHARS)
        payload = self._extract_json(raw_text)
        items = payload.get("fortunes") if isinstance(payload, dict) else payload
        if not isinstance(items, list):
            raise FortuneShortsError("LLM 응답에 fortunes 목록이 없습니다.")
        llm_tip = ""
        llm_script = ""
        if isinstance(payload, dict):
            llm_tip = " ".join(str(payload.get("daily_tip") or payload.get("dailyTip") or "").replace('"', '').split())
            llm_script = " ".join(str(payload.get("narration_script") or payload.get("narrationScript") or "").replace('"', '').split())
        texts: dict[str, str] = {}
        for item in items:
            if not isinstance(item, dict):
                continue
            info = resolve_item(item.get("zodiac") or item.get("name") or "", lang)
            if info is None or info.name in texts:
                continue
            text = str(item.get("text", "")).replace("\r", "").strip()
            if "\n" not in text:
                text = re.sub(r"\s*[|/]\s*", "\n", text)
            lines = [_clip_fortune_line(ln.strip(), max_line) for ln in text.split("\n") if ln.strip()][:2]
            if lines:
                texts[info.name] = "\n".join(lines)

        # 등급/근거/출생연도는 전통 상성(또는 웨스턴 원소 상성) 엔진 결과로 확정한다 (LLM은 문구만 작성).
        local_source = TemplateFortuneSource(lang=lang)
        local_entries = {e["zodiac"]: e for e in local_source.generate_entries(target)}
        infos = infos_for_lang(lang)
        rels = relations_for(target, lang)
        rel_by_name = {r.zodiac.name: r for r in rels}
        entries: list[dict[str, Any]] = []
        llm_used = 0
        for info in infos:
            rel = rel_by_name[info.name]
            t = texts.get(info.name)
            if t:
                llm_used += 1
            else:
                t = local_entries[info.name]["text"]
            entry: dict[str, Any] = {
                "zodiac": info.name,
                "years": [] if lang == "en" else compute_birth_years(info, target.year),
                "text": t,
                "icon": rel.grade,
                "basis": rel.label,
                "relation": rel.relation,
                "basis_summary": rel.summary,
            }
            if lang == "en":
                entry["range"] = info.date_range
            entries.append(entry)
        self.logger.info("LLM 문구 사용: %d/12 (나머지는 내장 문구로 보완)", llm_used)
        return entries, llm_tip, llm_script

    # ---- 공개 API --------------------------------------------------------- #
    def get_day(self, target: date) -> FortuneDay:
        lang = self.lang
        g = day_ganji(target)
        if self.provider == "local":
            return (self.fallback or TemplateFortuneSource(lang=lang)).get_day(target)
        if not self.api_key:
            env_name = "GEMINI_API_KEY" if self.provider == "gemini" else "OPENAI_API_KEY"
            raise FortuneDataError(
                f"{self.provider} 자동 생성을 선택했지만 API 키가 없습니다. "
                f"환경변수 {env_name}를 설정하거나 --provider local(기본 폴백)을 사용하세요."
            )
        prompt = _build_prompt(target, g, relations_for(target, lang), lang)
        try:
            raw = ""
            for attempt in range(1, self.max_retries + 1):
                try:
                    if self.provider == "gemini":
                        raw = self._call_gemini(prompt)
                    elif self.provider == "openai":
                        raw = self._call_openai(prompt)
                    else:
                        raise FortuneDataError(f"지원하지 않는 provider입니다: {self.provider} (gemini | openai | local | auto)")
                    break
                except FortuneShortsError as call_exc:
                    transient = _is_transient_error(str(call_exc))
                    if not transient or attempt >= self.max_retries:
                        raise
                    wait = self.retry_backoff_sec * attempt
                    self.logger.warning(
                        "%s API 일시 오류(%s) → %.1f초 후 재시도 (%d/%d)",
                        self.provider, str(call_exc).splitlines()[0][:140], wait, attempt, self.max_retries - 1,
                    )
                    time.sleep(wait)
            if not raw:
                raise FortuneShortsError(f"{self.provider} API가 빈 응답을 반환했습니다.")
            entries, llm_tip, llm_script = self._entries_from_response(raw, target, g)
            daily_tip = llm_tip if is_usable_daily_tip(llm_tip, lang) else build_daily_tip(target, g, lang)
            if not is_usable_daily_tip(llm_tip, lang):
                self.logger.info("LLM daily_tip 미사용/보완 → 규칙 기반 팁 사용")
            composed = build_narration_script(target, g, daily_tip, lang=lang)
            # 낭독 대본은 8~20초 분량으로 짧게 유지한다(너무 길면 영상 초반이 늘어진다).
            if lang == "zh":
                ok_script = is_usable_narration_script(llm_script, lang) and (g.hanja in llm_script or g.name in llm_script) and 20 <= len(llm_script) <= 120
                cta_ok = ("接福" in llm_script) or ("双击" in llm_script)
                cta_add = banks.ZH_NARRATION_CTA
            elif lang == "en":
                ok_script = is_usable_narration_script(llm_script, lang) and 60 <= len(llm_script) <= 320
                cta_ok = ("Double-tap" in llm_script) or ("good luck" in llm_script.lower())
                cta_add = banks.EN_NARRATION_CTA
            else:
                ok_script = is_usable_narration_script(llm_script, lang) and g.name in llm_script and 30 <= len(llm_script) <= 130
                cta_ok = ("복 받아" in llm_script) or ("두 번" in llm_script) or ("운명당" in llm_script)
                cta_add = NARRATION_CTA
            if ok_script:
                narration_script = llm_script if cta_ok else f"{llm_script} {cta_add}"
            else:
                if llm_script:
                    self.logger.info(
                        "LLM 나레이션 대본(%d자)은 길이/형식 기준을 벗어나 규칙 기반 대본으로 정리했습니다.", len(llm_script)
                    )
                narration_script = composed
            source_label = {
                "ko": f"{self.provider} LLM 생성 ({target.isoformat()})",
                "zh": f"{self.provider} LLM 生成 ({target.isoformat()})",
                "en": f"{self.provider} LLM generated ({target.isoformat()})",
            }.get(lang, f"{self.provider} LLM 생성 ({target.isoformat()})")
            day = validate_fortunes(
                entries, target, source_label,
                day_ganji=g.full_label, day_ganji_name=g.day_label, day_ganji_hanja=g.hanja, day_ganji_index=g.index,
                daily_tip=daily_tip, narration_script=narration_script, lang=lang,
            )
            self.last_provider_used = self.provider
            self.logger.info("LLM(%s/%s)으로 %s(%s) 운세를 생성했습니다.", self.provider, self.model, target.isoformat(), lang)
            return day
        except Exception as exc:  # noqa: BLE001 - 어떤 실패든 폴백으로 이어 간다
            if self.fallback is None:
                raise
            self.logger.warning("LLM 생성 실패(%s): %s → 내장 생성기로 폴백합니다.", type(exc).__name__, exc)
            self.last_provider_used = "local-fallback"
            return self.fallback.get_day(target)


def _clip_fortune_line(line: str, max_chars: int) -> str:
    """LLM이 조금 길게 쓴 한 줄을 카드 폭 제한에 맞춰 단어(영문) 또는 글자(중문) 단위로 자른다."""
    line = " ".join(str(line or "").split())
    if len(line) <= max_chars:
        return line
    cut = line[:max_chars]
    if " " in cut and " " in line[: max_chars + 1]:
        sp = cut.rfind(" ")
        if sp > max_chars * 0.55:
            cut = cut[:sp]
    return cut.rstrip(" ,;:—-·")


# --------------------------------------------------------------------------- #
# JSON 저장 / 자동 생성 진입점
# --------------------------------------------------------------------------- #
def day_to_payload(day: FortuneDay) -> dict[str, Any]:
    lang = langs.normalize_lang(getattr(day, "lang", "ko"))
    g = day_ganji(day.date)
    rels = relations_for(day.date, lang)
    payload: dict[str, Any] = {
        "date": day.iso_date,
        "date_label": day.date_label,
        "lang": lang,
        "source": day.source,
        "day_ganji": g.to_dict(),
        "daily_tip": day.daily_tip or build_daily_tip(day.date, g, lang),
        "narration_script": day.narration_script or build_narration_script(day.date, g, day.daily_tip, lang=lang),
        "narration_script_short": build_narration_script(day.date, g, day.daily_tip, compact=True, lang=lang),
        "fortunes": [
            {
                "zodiac": f.name,
                "years": list(f.years),
                **(({"range": f.sub_label or f.zodiac.date_range}) if lang == "en" else {}),
                "text": f.text,
                "icon": f.icon,
                "basis": f.basis or rels[i].label,
                "relation": f.relation or rels[i].relation,
                "basis_summary": f.basis_summary or rels[i].summary,
            }
            for i, f in enumerate(day.fortunes)
        ],
    }
    return payload


def save_day_json(day: FortuneDay, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fp:
        json.dump(day_to_payload(day), fp, ensure_ascii=False, indent=2)
        fp.write("\n")
    return path


def generate_day(
    target: date,
    data_dir: str | Path,
    provider: str = "auto",
    api_key: str | None = None,
    model: str | None = None,
    save: bool = True,
    logger_: logging.Logger | None = None,
    lang: str = "ko",
) -> tuple[FortuneDay, str]:
    """자동 생성 → (FortuneDay, 사용된 provider) 반환. 기본은 data/fortunes_YYYY-MM-DD.json(ko) / _zh / _en에 저장."""
    log = logger_ or logger
    lang = langs.normalize_lang(lang)
    provider = (provider or "auto").lower()
    if provider == "auto":
        if os.environ.get("GEMINI_API_KEY", "").strip():
            provider = "gemini"
        elif os.environ.get("OPENAI_API_KEY", "").strip():
            provider = "openai"
        else:
            provider = "local"

    g = day_ganji(target)
    log.info("오늘의 일진 계산: %s (index=%d, 2000-01-01 무오 기준)", g.full_label, g.index)
    log.info("%s", describe_day(g, lang))

    if provider == "local":
        source: FortuneSource = TemplateFortuneSource(lang=lang)
        used = "local"
    elif provider in ("gemini", "openai"):
        env_name = "GEMINI_API_KEY" if provider == "gemini" else "OPENAI_API_KEY"
        if not ((api_key or "").strip() or os.environ.get(env_name, "").strip()):
            raise FortuneDataError(
                f"--provider {provider} 자동 생성에는 API 키가 필요합니다.\n"
                f"해결: 환경변수 {env_name}를 설정하거나, 키 없이 생성하려면 --provider local "
                f"(또는 --provider auto)로 실행하세요."
            )
        src = LLMFortuneSource(provider, api_key=api_key, model=model, fallback=TemplateFortuneSource(lang=lang), logger_=log, lang=lang)
        source = src
        used = provider
    else:
        raise FortuneDataError(f"지원하지 않는 provider입니다: {provider} (gemini | openai | local | auto)")

    day = source.get_day(target)
    if isinstance(source, LLMFortuneSource):
        used = source.last_provider_used
    if not day.day_ganji:
        day = replace(
            day, day_ganji=g.full_label, day_ganji_name=g.day_label, day_ganji_hanja=g.hanja, day_ganji_index=g.index
        )

    if save:
        suffix = "" if lang == "ko" else f"_{lang}"
        out = Path(data_dir) / f"fortunes_{target.isoformat()}{suffix}.json"
        save_day_json(day, out)
        log.info("자동 생성된 운세를 저장했습니다: %s (provider=%s, lang=%s)", out, used, lang)
    return day, used
