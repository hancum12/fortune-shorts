"""웹 스튜디오(docs/index.html)가 쓰는 글로벌 3개국 데이터를 docs/i18n-data.js로 내보낸다.

Python 쪽 문구 뱅크·언어 설정(langs.py, langs_banks.py)을 단일 원천으로 삼아
JS가 같은 문구·규칙·메타데이터를 쓰도록 한다.

실행: python3 -m src.export_web_i18n
"""
from __future__ import annotations

import json
from pathlib import Path

from . import langs
from . import langs_banks as banks
from .ganji import all_relations, day_ganji

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "i18n-data.js"

ZH_REL_GRADES = {
    "same": "○", "yukhap": "○", "samhap": "○",
    "chung": "!", "hyeong": "!", "hae": "!", "pa": "△", "pyeong": "△",
}


def build_payload() -> dict:
    zh_audio = {
        "ctaPath": langs.LANG_AUDIO["zh"]["web_narration_path"],
        "dailySubdir": langs.DAILY_NARRATION_SUBDIR["zh"],
        "voice": langs.LANG_AUDIO["zh"]["daily_narration_voice"],
        "cps": langs.SCRIPT_READ_CPS["zh"],
        "geminiPrompt": langs.LANG_AUDIO["zh"]["gemini_tts_prompt"],
        "geminiVoice": langs.LANG_AUDIO["zh"]["gemini_tts_voice"],
    }
    ko_audio = {
        "ctaPath": langs.LANG_AUDIO["ko"]["web_narration_path"],
        "dailySubdir": langs.DAILY_NARRATION_SUBDIR["ko"],
        "voice": langs.LANG_AUDIO["ko"]["daily_narration_voice"],
        "cps": langs.SCRIPT_READ_CPS["ko"],
        "geminiPrompt": langs.LANG_AUDIO["ko"]["gemini_tts_prompt"],
        "geminiVoice": langs.LANG_AUDIO["ko"]["gemini_tts_voice"],
    }
    en_audio = {
        "ctaPath": langs.LANG_AUDIO["en"]["web_narration_path"],
        "dailySubdir": langs.DAILY_NARRATION_SUBDIR["en"],
        "voice": langs.LANG_AUDIO["en"]["daily_narration_voice"],
        "cps": langs.SCRIPT_READ_CPS["en"],
        "geminiPrompt": langs.LANG_AUDIO["en"]["gemini_tts_prompt"],
        "geminiVoice": langs.LANG_AUDIO["en"]["gemini_tts_voice"],
    }
    en_rel_info: dict = {}
    for cat in langs.WESTERN_REL_ORDER:
        grade = {"trine": "○", "boost": "○", "flow": "△", "clash": "!", "neutral": "△"}[cat]
        labels, summaries, helps = {}, {}, ""
        for el in langs.WESTERN_ELEMENTS:
            info = langs.western_relation_info(cat, el)
            labels[el] = info["label"]
            summaries[el] = info["summary"]
            helps = info["help"]
        en_rel_info[cat] = {"grade": grade, "label": labels, "summary": summaries, "help": helps}

    payload = {
        "langs": list(langs.LANG_KEYS),
        "labels": langs.LANG_LABELS,
        "grades": langs.LANG_GRADES,
        "legend": {k: list(v) for k, v in langs.LANG_LEGEND.items()},
        "content": langs.LANG_CONTENT,
        "audio": {"ko": ko_audio, "zh": zh_audio, "en": en_audio},
        "metadata": langs.METADATA_CONFIG,
        "systemPrompt": langs.GEMINI_SYSTEM_PROMPT,
        "zh": {
            "zodiac": list(langs.ZH_ZODIAC_NAMES),
            "branches": list(langs.ZH_BRANCHES),
            "elementNames": langs.ELEMENT_NAMES["zh"],
            "elementSpoken": banks.ZH_ELEMENT_SPOKEN,
            "relOrder": ["same", "yukhap", "samhap", "chung", "hyeong", "hae", "pa", "pyeong"],
            "relNames": langs.ZH_REL_NAMES,
            "relSummaries": langs.ZH_REL_SUMMARIES,
            "relHelp": langs.ZH_REL_HELP,
            "relGrades": ZH_REL_GRADES,
            "relationBank": {k: [list(p) for p in v] for k, v in banks.ZH_RELATION_BANK.items()},
            "tipOpeners": banks.ZH_TIP_OPENERS,
            "tipActions": banks.ZH_TIP_ACTIONS,
            "tipTails": banks.ZH_TIP_TAILS,
            "narrationCta": banks.ZH_NARRATION_CTA,
            "narrationCtaShort": banks.ZH_NARRATION_CTA_SHORT,
        },
        "en": {
            "signs": [
                {"key": s["key"], "name": s["name"], "range": s["range"], "element": s["element"]}
                for s in langs.WESTERN_SIGNS
            ],
            "elementEn": langs.WESTERN_ELEMENT_EN,
            "stemToWestern": langs.STEM_TO_WESTERN,
            "weekdayRulers": ["sun", "moon", "mars", "mercury", "jupiter", "venus", "saturn"],  # getUTCDay 0=Sun
            "planets": langs.PLANETS,
            "allies": langs.WESTERN_ALLIES,
            "conflicts": langs.WESTERN_CONFLICTS,
            "relOrder": list(langs.WESTERN_REL_ORDER),
            "relInfo": en_rel_info,
            "relationBank": {k: [list(p) for p in v] for k, v in banks.EN_RELATION_BANK.items()},
            "tipOpeners": banks.EN_TIP_OPENERS,
            "tipActions": banks.EN_TIP_ACTIONS,
            "tipTails": banks.EN_TIP_TAILS,
            "narrationCta": banks.EN_NARRATION_CTA,
            "narrationCtaShort": banks.EN_NARRATION_CTA_SHORT,
        },
    }
    return payload


def main() -> int:
    payload = build_payload()
    text = (
        "/* 자동 생성 파일 — python3 -m src.export_web_i18n 로 만듭니다 (직접 고치지 마세요).\n"
        "   Python 쪽 src/langs.py · src/langs_banks.py 문구 뱅크를 웹 스튜디오와 공유한다. */\n"
        "window.FORTUNE_I18N = "
        + json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
        + ";\n"
    )
    OUT.write_text(text, encoding="utf-8")
    print(f"wrote {OUT} ({len(text):,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
