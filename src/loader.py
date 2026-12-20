"""운세 데이터 로드/검증 및 FortuneSource 추상화.

새로운 데이터 원천(외부 API, LLM 생성 등)을 추가하려면 FortuneSource를 상속해
get_day(target: date) -> FortuneDay 만 구현하면 된다. 예:

    class APIFortuneSource(FortuneSource):
        def get_day(self, target: date) -> FortuneDay: ...

    class LLMFortuneSource(FortuneSource):
        def get_day(self, target: date) -> FortuneDay: ...
"""
from __future__ import annotations

import csv
import json
import logging
import re
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from collections.abc import Iterable
from dataclasses import dataclass, field, replace

from .errors import DateParseError, FortuneDataError, FortuneValidationError
from . import langs
from .models import (
    ALLOWED_ICONS,
    ICON_LABELS,
    ZODIAC_INFOS,
    ZODIAC_NAMES,
    FortuneDay,
    ZodiacFortune,
    infos_for_lang,
    names_for_lang,
    resolve_item,
    resolve_zodiac,
    zodiac_order_index,
    parse_date_arg,
)

logger = logging.getLogger(__name__)

MAX_LINES = 2
MAX_LINE_CHARS = 24
MIN_YEAR = 1900
MAX_YEAR = 2100

# CSV 헤더 별칭 (영문/한글 모두 허용)
_COLUMN_ALIASES: dict[str, tuple[str, ...]] = {
    "date": ("date", "날짜", "일자", "날"),
    "zodiac": ("zodiac", "zodiac_name", "띠", "띠이름", "띠 이름"),
    "years": ("years", "birth_years", "출생연도", "출생 연도", "연도", "년생"),
    "text": ("text", "fortune", "운세", "운세문구", "운세 문구", "문구"),
    "icon": ("icon", "status", "아이콘", "상태", "구분"),
}

_LINE_SPLIT_RE = re.compile(r"\s*(?:\n|/|\|)\s*")
_YEARS_SPLIT_RE = re.compile(r"[\s,;|/·]+")


# --------------------------------------------------------------------------- #
# 정규화 / 검증
# --------------------------------------------------------------------------- #
def normalize_fortune_text(raw: Any) -> str:
    """운세 문구를 1~2줄 텍스트로 정리한다.

    줄 구분은 줄바꿈, ' / ', '|' 를 모두 허용한다.
    예: '한 주 마무리가 편해요 / 밀린 연락 해 봐요' → '한 주 마무리가 편해요\n밀린 연락 해 봐요'
    """
    if raw is None:
        return ""
    text = str(raw).replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return ""
    # 줄바꿈이 없을 때만 '/' 또는 '|' 를 줄 구분자로 사용한다.
    if "\n" not in text:
        parts = [p.strip() for p in _LINE_SPLIT_RE.split(text) if p.strip()]
    else:
        parts = [p.strip() for p in text.split("\n") if p.strip()]
    return "\n".join(parts)


def _parse_years(raw: Any, label: str, issues: list[str]) -> tuple[int, ...]:
    values: list[Any]
    if raw is None or (isinstance(raw, str) and not raw.strip()):
        issues.append(f"{label}: 출생연도(years)가 비어 있습니다.")
        return ()
    if isinstance(raw, (list, tuple)):
        values = list(raw)
    elif isinstance(raw, (int, float)):
        values = [raw]
    else:
        values = [v for v in _YEARS_SPLIT_RE.split(str(raw).strip()) if v]

    years: list[int] = []
    for v in values:
        try:
            if isinstance(v, str):
                cleaned = v.strip().rstrip("년생").strip()
                if not cleaned:
                    continue
                if len(cleaned) == 2 and cleaned.isdigit():
                    # '48' 같은 2자리 표기는 1900년대로 해석 (레퍼런스: 48·60·72...)
                    cleaned = f"19{cleaned}"
                y = int(cleaned)
            else:
                y = int(v)
        except (TypeError, ValueError):
            issues.append(f"{label}: 출생연도 '{v}'가 숫자가 아닙니다.")
            continue
        if not (MIN_YEAR <= y <= MAX_YEAR):
            issues.append(f"{label}: 출생연도 {y}는 범위({MIN_YEAR}~{MAX_YEAR})를 벗어났습니다.")
            continue
        years.append(y)
    if not years and not any(label in i for i in issues):
        issues.append(f"{label}: 출생연도(years)가 비어 있습니다.")
    if len(set(years)) != len(years):
        issues.append(f"{label}: 출생연도 목록에 중복이 있습니다: {years}")
    return tuple(years)


def validate_fortunes(
    entries: Iterable[dict[str, Any]],
    target: date,
    source_label: str,
    day_ganji: str = "",
    day_ganji_name: str = "",
    day_ganji_hanja: str = "",
    day_ganji_index: int = -1,
    daily_tip: str = "",
    narration_script: str = "",
    lang: str = "ko",
) -> FortuneDay:
    """정규화된 띠/별자리 항목들을 검증해 FortuneDay를 만든다."""
    lang = langs.normalize_lang(lang)
    infos = infos_for_lang(lang)
    lang_names = names_for_lang(lang)
    issues: list[str] = []
    entries = list(entries)
    parsed: dict[str, ZodiacFortune] = {}

    if len(entries) != len(infos):
        if lang == "en":
            issues.append(f"12별자리 데이터가 정확히 12개여야 합니다 (현재 {len(entries)}개).")
        else:
            issues.append(f"12띠 데이터가 정확히 12개여야 합니다 (현재 {len(entries)}개).")

    for idx, entry in enumerate(entries, start=1):
        raw_name = entry.get("zodiac")
        info = resolve_item(raw_name, lang)
        if info is None:
            issues.append(
                f"{idx}번째 항목: 알 수 없는 이름 '{raw_name}' "
                f"(가능한 값: {', '.join(lang_names)})"
            )
            continue
        label = f"{info.name}"
        if info.name in parsed:
            issues.append(f"{label}: 항목이 중복되었습니다.")
            continue

        if lang == "en":
            raw_years = entry.get("years")
            has_years = not (raw_years is None or (isinstance(raw_years, str) and not raw_years.strip()) or raw_years == [] or raw_years == ())
            years = _parse_years(raw_years, label, issues) if has_years else ()
        else:
            years = _parse_years(entry.get("years"), label, issues)
        for y in years:
            if info.year_mod >= 0 and y % 12 != info.year_mod:
                issues.append(
                    f"{label}: {y}년은 {info.name} 출생연도가 아닙니다 "
                    f"(출생연도는 입춘 이후 기준, {y % 12:02d} ≠ {info.year_mod:02d} mod 12)."
                )

        text = normalize_fortune_text(entry.get("text"))
        if not text:
            issues.append(f"{label}: 운세 문구(text)가 비어 있습니다.")
        else:
            lines = text.split("\n")
            if len(lines) > MAX_LINES:
                issues.append(f"{label}: 운세 문구는 최대 {MAX_LINES}줄까지입니다 (현재 {len(lines)}줄).")
            for li, line in enumerate(lines, start=1):
                max_chars = 46 if lang == "en" else MAX_LINE_CHARS
                if len(line) > max_chars:
                    issues.append(
                        f"{label}: {li}번째 줄이 너무 깁니다 ({len(line)}자 > {max_chars}자): '{line}'"
                    )

        icon_raw = entry.get("icon")
        icon = "" if icon_raw is None else str(icon_raw).strip()
        if icon not in ALLOWED_ICONS:
            issues.append(
                f"{label}: 아이콘 '{icon_raw}'이(가) 올바르지 않습니다 "
                f"(허용: {' '.join(f'{k}({ICON_LABELS[k]})' for k in ALLOWED_ICONS)})."
            )

        if info.name not in parsed and text and icon in ALLOWED_ICONS and (years or lang == "en"):
            parsed[info.name] = ZodiacFortune(
                zodiac=info,
                years=years,
                text=text,
                icon=icon,
                basis=str(entry.get("basis") or "").strip(),
                relation=str(entry.get("relation") or "").strip(),
                basis_summary=str(entry.get("basis_summary") or entry.get("summary") or "").strip(),
                sub_label=str(entry.get("range") or entry.get("sub_label") or info.date_range or "").strip(),
                lang=lang,
            )

    missing = [name for name in lang_names if name not in parsed and not any(name in i for i in issues)]
    if missing:
        issues.append(f"누락된 항목: {', '.join(missing)}")

    if issues:
        raise FortuneValidationError(source_label, issues)

    ordered = tuple(sorted(parsed.values(), key=lambda f: zodiac_order_index(f.zodiac, lang)))
    tip = " ".join(str(daily_tip or "").split())
    script = " ".join(str(narration_script or "").split())
    if not tip or not script:
        # 데이터 파일에 팁·대본이 없으면(예: 예전 JSON·CSV) 일진·상성으로 규칙 기반 생성해 붙인다.
        from .fortune_generator import build_daily_tip, build_narration_script
        from .ganji import DayGanji, day_ganji as _day_ganji

        if day_ganji_index >= 0:
            idx = day_ganji_index % 60
            g = DayGanji(date=target, index=idx, stem_idx=idx % 10, branch_idx=idx % 12)
        else:
            g = _day_ganji(target)
        if not tip:
            tip = build_daily_tip(target, g, lang)
        if not script:
            script = build_narration_script(target, g, tip, lang=lang)
    return FortuneDay(
        date=target,
        fortunes=ordered,
        source=source_label,
        day_ganji=day_ganji,
        day_ganji_name=day_ganji_name,
        day_ganji_hanja=day_ganji_hanja,
        day_ganji_index=day_ganji_index,
        daily_tip=tip,
        narration_script=script,
        lang=lang,
    )


# --------------------------------------------------------------------------- #
# 파일 로드 (JSON / CSV)
# --------------------------------------------------------------------------- #
@dataclass
class _RawDay:
    date: date
    entries: list[dict[str, Any]]
    ganji: dict[str, Any] = field(default_factory=dict)
    daily_tip: str = ""
    narration_script: str = ""


def _parse_ganji_meta(item: dict[str, Any]) -> dict[str, Any]:
    """JSON의 day_ganji 메타(딕셔너리 또는 문자열)를 정규화한다."""
    g = item.get("day_ganji")
    full = ""
    name = ""
    hanja = ""
    index = -1
    if isinstance(g, dict):
        full = str(g.get("full_label") or "")
        name = str(g.get("day_label") or g.get("name") or "")
        hanja = str(g.get("hanja") or "")
        try:
            index = int(g.get("index", -1))
        except (TypeError, ValueError):
            index = -1
    elif isinstance(g, str):
        full = g.strip()
        name = g.strip()
    if not full:
        full = str(item.get("day_ganji_label") or name)
    return {"day_ganji": full, "day_ganji_name": name, "day_ganji_hanja": hanja, "day_ganji_index": index}


def _with_ganji(day: FortuneDay) -> FortuneDay:
    """데이터에 일진 메타가 없으면 양력 날짜로 60갑자 일진을 계산해 붙인다."""
    if day.day_ganji:
        return day
    from .ganji import day_ganji

    g = day_ganji(day.date)
    return replace(
        day,
        day_ganji=g.full_label,
        day_ganji_name=g.day_label,
        day_ganji_hanja=g.hanja,
        day_ganji_index=g.index,
    )


def _pick_key(mapping: dict[str, Any], alts: tuple[str, ...]) -> Any:
    lowered = {str(k).strip().lower(): k for k in mapping}
    for alt in alts:
        if alt.lower() in mapping and mapping[alt.lower()] is not None:
            return mapping[alt.lower()]
        if alt.lower() in lowered:
            return mapping[lowered[alt.lower()]]
    return None


def _parse_json_days(payload: Any, path: Path) -> list[_RawDay]:
    if isinstance(payload, dict) and "days" in payload and isinstance(payload["days"], list):
        payload = payload["days"]
    if isinstance(payload, dict):
        payload = [payload]
    if not isinstance(payload, list):
        raise FortuneDataError(f"JSON 구조가 올바르지 않습니다 ({path.name}): 날짜/운세 객체 또는 배열이어야 합니다.")

    days: list[_RawDay] = []
    for i, item in enumerate(payload, start=1):
        if not isinstance(item, dict):
            raise FortuneDataError(f"JSON {i}번째 날짜 항목이 객체가 아닙니다 ({path.name}).")
        raw_date = _pick_key(item, ("date", "날짜", "일자"))
        raw_list = _pick_key(item, ("fortunes", "items", "zodiacs", "띠운세", "운세"))
        if raw_date is None:
            raise FortuneDataError(f"JSON {i}번째 항목에 date(날짜)가 없습니다 ({path.name}).")
        if not isinstance(raw_list, list):
            raise FortuneDataError(f"JSON {i}번째 항목에 fortunes(띠별 목록)가 없습니다 ({path.name}).")
        try:
            day_date = parse_date_arg(str(raw_date))
        except DateParseError as exc:
            raise FortuneDataError(f"JSON 날짜 오류 ({path.name}): {exc}") from exc
        entries = []
        for f in raw_list:
            if not isinstance(f, dict):
                raise FortuneDataError(f"fortunes 항목이 객체가 아닙니다 ({path.name}).")
            entries.append(
                {
                    "zodiac": _pick_key(f, ("zodiac", "zodiac_name", "name", "띠", "띠이름")),
                    "years": _pick_key(f, ("years", "birth_years", "출생연도", "연도")),
                    "text": _pick_key(f, ("text", "fortune", "운세", "문구")),
                    "icon": _pick_key(f, ("icon", "status", "아이콘", "상태")),
                    "basis": _pick_key(f, ("basis", "근거")),
                    "relation": _pick_key(f, ("relation", "상성")),
                    "basis_summary": _pick_key(f, ("basis_summary", "summary", "해설")),
                    "range": _pick_key(f, ("range", "date_range", "sub_label")),
                }
            )
        raw_tip = _pick_key(item, ("daily_tip", "dailytip", "오늘의팁", "한줄팁", "팁"))
        raw_script = _pick_key(item, ("narration_script", "narrationscript", "나레이션대본", "대본"))
        days.append(_RawDay(
            date=day_date, entries=entries, ganji=_parse_ganji_meta(item),
            daily_tip=str(raw_tip or "").strip(), narration_script=str(raw_script or "").strip(),
        ))
    return days


def _build_csv_column_map(fieldnames: list[str]) -> dict[str, str | None]:
    available = {str(name).strip(): name for name in fieldnames if name is not None}
    mapping: dict[str, str | None] = {}
    for canonical, aliases in _COLUMN_ALIASES.items():
        found = None
        for alias in aliases:
            if alias in available:
                found = available[alias]
                break
            for name in available:
                if name.lower() == alias.lower():
                    found = available[name]
                    break
            if found:
                break
        mapping[canonical] = found
    return mapping


def _parse_csv_days(path: Path) -> list[_RawDay]:
    with path.open("r", encoding="utf-8-sig", newline="") as fp:
        reader = csv.DictReader(fp)
        if reader.fieldnames is None:
            raise FortuneDataError(f"CSV 파일이 비어 있습니다: {path}")
        colmap = _build_csv_column_map(list(reader.fieldnames))
        missing_cols = [c for c in ("date", "zodiac", "years", "text", "icon") if not colmap.get(c)]
        if missing_cols:
            raise FortuneDataError(
                f"CSV 헤더에 필요한 열이 없습니다 ({path.name}): 누락={missing_cols}. "
                "필요한 열: date, zodiac, years, text, icon "
                "(years는 48|60|72 형식, text는 '첫째 줄 / 둘째 줄' 형식)."
            )
        grouped: dict[date, list[dict[str, Any]]] = {}
        order: list[date] = []
        for row_no, row in enumerate(reader, start=2):
            if row.get(None):
                raise FortuneDataError(
                    f"CSV {row_no}행: 열 개수가 헤더보다 많습니다. "
                    "운세 문구에 쉼표(,)가 있으면 큰따옴표(\"...\")로 감싸 주세요."
                )
            raw_date = (row.get(colmap["date"]) or "").strip()
            if not raw_date:
                continue  # 빈 줄
            try:
                d = parse_date_arg(raw_date)
            except DateParseError as exc:
                raise FortuneDataError(f"CSV {row_no}행 날짜 오류: {exc}") from exc
            if d not in grouped:
                grouped[d] = []
                order.append(d)
            grouped[d].append(
                {
                    "zodiac": row.get(colmap["zodiac"]),
                    "years": row.get(colmap["years"]),
                    "text": row.get(colmap["text"]),
                    "icon": row.get(colmap["icon"]),
                }
            )
    if not grouped:
        raise FortuneDataError(f"CSV 파일에 데이터 행이 없습니다: {path}")
    return [_RawDay(date=d, entries=grouped[d]) for d in order]


def load_raw_days(path: Path) -> list[_RawDay]:
    """JSON/CSV 파일을 읽어 날짜별 원시 항목 목록으로 반환한다."""
    if not path.exists():
        raise FortuneDataError(f"데이터 파일을 찾을 수 없습니다: {path}")
    suffix = path.suffix.lower()
    try:
        if suffix == ".json":
            with path.open("r", encoding="utf-8-sig") as fp:
                payload = json.load(fp)
            return _parse_json_days(payload, path)
        if suffix == ".csv":
            return _parse_csv_days(path)
    except json.JSONDecodeError as exc:
        raise FortuneDataError(f"JSON 문법 오류 ({path}): {exc}") from exc
    raise FortuneDataError(f"지원하지 않는 데이터 형식입니다: {path.name} (.json 또는 .csv만 지원)")


# --------------------------------------------------------------------------- #
# FortuneSource 추상화
# --------------------------------------------------------------------------- #
class FortuneSource(ABC):
    """띠별 운세 데이터 원천의 추상 인터페이스."""

    @abstractmethod
    def get_day(self, target: date) -> FortuneDay:
        """target 날짜의 검증된 FortuneDay를 반환한다."""

    @abstractmethod
    def describe(self) -> str:
        """로그/오류 메시지용 원천 설명."""


class LocalFileFortuneSource(FortuneSource):
    """로컬 JSON/CSV 파일에서 운세를 읽는 기본 구현.

    - data_file을 지정하면 해당 파일 전체(여러 날짜 가능)에서 target 날짜를 뽑는다.
    - data_dir만 지정하면 fortunes_YYYY-MM-DD.json → .csv 순서로 찾는다.
      (zh/en은 fortunes_YYYY-MM-DD_zh.json / _en.json 을 먼저 찾는다)
    """

    def __init__(self, data_dir: Path | None = None, data_file: Path | None = None, lang: str = "ko") -> None:
        self.data_dir = data_dir
        self.data_file = data_file
        self.lang = langs.normalize_lang(lang)
        self._cache: dict[Path, list[_RawDay]] = {}

    def describe(self) -> str:
        suffix = "" if self.lang == "ko" else f", lang={self.lang}"
        if self.data_file:
            return f"LocalFileFortuneSource(file={self.data_file}{suffix})"
        return f"LocalFileFortuneSource(dir={self.data_dir}{suffix})"

    def _read(self, path: Path) -> list[_RawDay]:
        if path not in self._cache:
            self._cache[path] = load_raw_days(path)
        return self._cache[path]

    def available_dates(self) -> list[date]:
        if self.data_file:
            return [d.date for d in self._read(self.data_file)]
        return []

    def _candidate_files(self, target: date) -> list[Path]:
        assert self.data_dir is not None
        iso = target.isoformat()
        names: list[str] = []
        if self.lang != "ko":
            names += [f"fortunes_{iso}_{self.lang}.json", f"fortunes_{iso}_{self.lang}.csv"]
        names += [f"fortunes_{iso}.json", f"fortunes_{iso}.csv"]
        return [self.data_dir / n for n in names]

    def get_day(self, target: date) -> FortuneDay:
        if self.data_file is not None:
            path = Path(self.data_file)
            days = self._read(path)
            for raw in days:
                if raw.date == target:
                    day = validate_fortunes(
                        raw.entries, target, f"{path.name} ({target.isoformat()})", **raw.ganji,
                        daily_tip=raw.daily_tip, narration_script=raw.narration_script, lang=self.lang,
                    )
                    return _with_ganji(day)
            dates = ", ".join(sorted(d.date.isoformat() for d in days))
            raise FortuneDataError(
                f"'{path}' 파일에 {target.isoformat()} 데이터가 없습니다. "
                f"(파일에 있는 날짜: {dates})"
            )

        if self.data_dir is None:
            raise FortuneDataError("데이터 디렉토리(data_dir)가 지정되지 않았습니다.")
        candidates = self._candidate_files(target)
        found_any = False
        for path in candidates:
            if not path.exists():
                continue
            found_any = True
            days = self._read(path)
            for raw in days:
                if raw.date == target:
                    day = validate_fortunes(
                        raw.entries, target, f"{path.name} ({target.isoformat()})", **raw.ganji,
                        daily_tip=raw.daily_tip, narration_script=raw.narration_script, lang=self.lang,
                    )
                    return _with_ganji(day)
        if found_any:
            tried = "\n".join(f"  - {p}" for p in candidates if p.exists())
            raise FortuneDataError(
                f"데이터 파일은 있지만 안에 적힌 날짜가 요청한 {target.isoformat()}와 다릅니다.\n확인한 경로:\n{tried}"
            )
        tried = "\n".join(f"  - {p}" for p in candidates)
        raise FortuneDataError(
            f"{target.isoformat()} ({target.month}월 {target.day}일) 운세 데이터 파일을 찾지 못했습니다.\n"
            f"확인한 경로:\n{tried}\n"
            f"해결: 위 중 하나의 이름으로 JSON 또는 CSV 파일을 만들거나 "
            f"--data 경로(예: --data data/fortunes_sample.csv)를 지정하세요."
        )


def create_source(
    project_root: Path,
    target: date,
    data_file: str | Path | None = None,
    data_dir: str | Path | None = None,
    lang: str = "ko",
) -> LocalFileFortuneSource:
    """CLI 인자/환경변수에서 LocalFileFortuneSource를 구성한다."""
    if data_file:
        p = Path(data_file).expanduser()
        if not p.is_absolute():
            p = (Path.cwd() / p).resolve() if (Path.cwd() / p).exists() else (project_root / p).resolve()
        return LocalFileFortuneSource(data_file=p, lang=lang)
    d = Path(data_dir).expanduser() if data_dir else project_root / "data"
    if not d.is_absolute():
        d = (project_root / d).resolve()
    return LocalFileFortuneSource(data_dir=d, lang=lang)
