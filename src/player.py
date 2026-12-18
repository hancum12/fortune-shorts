"""생성된 영상 자동 재생 (OS 기본 플레이어 / --player-cmd / FORTUNE_PLAYER_CMD)."""
from __future__ import annotations

import logging
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

logger = logging.getLogger(__name__)


def resolve_player_command(player_cmd: str | None = None) -> str | None:
    raw = (player_cmd or os.environ.get("FORTUNE_PLAYER_CMD", "") or "").strip()
    return raw or None


def play_video(path: str | Path, player_cmd: str | None = None, logger_: logging.Logger | None = None, check_seconds: float = 0.8) -> bool:
    """영상을 기본 플레이어로 재생한다. 헤드리스/서버 환경에서도 예외로 죽지 않고 로그만 남긴다.

    - player_cmd (또는 환경변수 FORTUNE_PLAYER_CMD): 예) 'mpv --fs {file}' 또는 'vlc'
      '{file}' 자리표시자가 없으면 명령 끝에 파일 경로를 붙인다.
    - 지정하지 않으면 OS 기본 연결 프로그램 사용 (Windows os.startfile, macOS open, Linux xdg-open).
    """
    log = logger_ or logger
    video = Path(path)
    if not video.exists():
        log.error("재생할 영상 파일이 없습니다: %s", video)
        return False

    custom = resolve_player_command(player_cmd)
    try:
        if custom:
            parts = shlex.split(custom, posix=(os.name != "nt"))
            if any("{file}" in p for p in parts):
                cmd = [p.replace("{file}", str(video)) for p in parts]
            else:
                cmd = parts + [str(video)]
            proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            label = " ".join(cmd)
        elif sys.platform.startswith("win"):
            os.startfile(str(video))  # type: ignore[attr-defined]
            log.info("기본 플레이어로 재생을 요청했습니다: %s", video)
            return True
        elif sys.platform == "darwin":
            proc = subprocess.Popen(["open", str(video)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            label = f"open {video}"
        else:
            opener = shutil.which("xdg-open") or shutil.which("gio")
            if not opener:
                log.warning(
                    "기본 플레이어(xdg-open)를 찾을 수 없습니다. 헤드리스/서버 환경일 수 있습니다. "
                    "--player-cmd 'mpv {file}' 또는 환경변수 FORTUNE_PLAYER_CMD로 플레이어를 지정하세요. "
                    "(영상 파일은 정상 저장되었습니다: %s)",
                    video,
                )
                return False
            args = [opener, "open", str(video)] if opener.endswith("gio") else [opener, str(video)]
            proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            label = " ".join(args)

        # 잠깐 기다려 즉시 실패(플레이어 없음, 디스플레이 없음 등)했는지 확인
        try:
            rc = proc.wait(timeout=check_seconds)
        except subprocess.TimeoutExpired:
            log.info("플레이어 실행 중: %s", label)
            return True
        if rc == 0:
            log.info("플레이어 호출 완료: %s", label)
            return True
        log.warning(
            "플레이어가 바로 종료되었습니다(종료코드 %s): %s — GUI/디스플레이가 없는 환경이라면 정상입니다. "
            "다른 플레이어는 --player-cmd로 지정하세요.", rc, label,
        )
        return False
    except FileNotFoundError as exc:
        log.warning("플레이어를 찾을 수 없습니다: %s (%s). --player-cmd로 플레이어를 지정하세요.", custom or "기본 플레이어", exc)
        return False
    except Exception as exc:  # noqa: BLE001 - 재생 실패가 전체 작업을 깨지 않게 한다
        log.warning("영상 재생 중 오류가 발생했지만 무시합니다: %s", exc)
        return False
