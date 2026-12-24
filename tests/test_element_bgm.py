"""오행 5종 전용 BGM 자동 매칭 단위 테스트.

- 일진 천간 오행(wood/fire/earth/metal/water) 5종이 각각 bgm_{element}.mp3로 매핑되는지
- 해당 오행 파일이 없을 때만 bgm_calm.mp3로 폴백하는지 확인한다.
실행: python3 -m unittest tests.test_element_bgm -v  (fortune-shorts 폴더에서)
"""
from __future__ import annotations

import copy
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.ganji import day_ganji  # noqa: E402
from src.models import FortuneDay  # noqa: E402
from src.theme import DEFAULT_THEME, Theme, deep_merge  # noqa: E402
from src.video_builder import ELEMENT_BGM_FILES, resolve_default_bgm  # noqa: E402

# 오행 5종 각 1일 (2026년 12월 일진): 목=12/26 갑술, 화=12/28 병자, 토=12/20 무진, 금=12/22 경오, 수=12/24 임신
ELEMENT_DATES = {
    "wood": date(2026, 12, 26),
    "fire": date(2026, 12, 28),
    "earth": date(2026, 12, 20),
    "metal": date(2026, 12, 22),
    "water": date(2026, 12, 24),
}


def _day(d: date) -> FortuneDay:
    return FortuneDay(date=d, fortunes=tuple())


def _theme(project_root: Path) -> Theme:
    data = copy.deepcopy(deep_merge(DEFAULT_THEME, {}))
    return Theme(data, project_root=project_root)


class ElementBgmMatchTest(unittest.TestCase):
    def test_five_elements_map_to_five_distinct_tracks(self):
        theme = _theme(ROOT)
        chosen = {}
        for element, d in ELEMENT_DATES.items():
            self.assertEqual(day_ganji(d).element, element, f"{d} 일진 오행이 {element}가 아님")
            path = resolve_default_bgm(_day(d), theme)
            self.assertIsNotNone(path)
            self.assertEqual(path.name, f"bgm_{element}.mp3")
            self.assertTrue(path.exists(), f"BGM 파일 없음: {path}")
            self.assertEqual(path.resolve(), (ROOT / "assets" / f"bgm_{element}.mp3").resolve())
            chosen[element] = path
        self.assertEqual(len({p.resolve() for p in chosen.values()}), 5)
        self.assertEqual(set(ELEMENT_BGM_FILES), set(ELEMENT_DATES))

    def test_fallback_to_calm_when_element_file_missing(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            (root / "assets").mkdir()
            (root / "assets" / "bgm_calm.mp3").write_bytes(b"dummy")
            # wood 파일만 만들고 나머지 오행은 없는 상태
            (root / "assets" / "bgm_wood.mp3").write_bytes(b"dummy")
            theme = _theme(root)
            self.assertEqual(resolve_default_bgm(_day(ELEMENT_DATES["wood"]), theme).name, "bgm_wood.mp3")
            for element in ("fire", "earth", "metal", "water"):
                path = resolve_default_bgm(_day(ELEMENT_DATES[element]), theme)
                self.assertEqual(path.name, "bgm_calm.mp3")
                self.assertEqual(path.resolve(), (root / "assets" / "bgm_calm.mp3").resolve())

    def test_unknown_element_falls_back_to_calm(self):
        theme = _theme(ROOT)
        no_element_day = FortuneDay(date=ELEMENT_DATES["wood"], fortunes=tuple())
        # element를 알 수 없는 경우를 흉내: day.element를 빈 문자열로 덮어쓴 래퍼
        class _BlankDay:
            element = ""

        path = resolve_default_bgm(_BlankDay(), theme)  # type: ignore[arg-type]
        self.assertEqual(path.name, "bgm_calm.mp3")
        self.assertTrue(path.exists())
        # 원래 날짜 데이터는 여전히 정상 매핑
        self.assertEqual(resolve_default_bgm(no_element_day, theme).name, "bgm_wood.mp3")


if __name__ == "__main__":
    unittest.main()
