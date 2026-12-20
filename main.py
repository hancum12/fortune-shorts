#!/usr/bin/env python3
"""오늘의 띠별 운세 유튜브 쇼츠 자동 생성기 CLI.

사용 예:
  python3 main.py preview  --date 2026-12-18
  python3 main.py generate --date 2026-12-18
  python3 main.py generate --date 2026-12-18 --no-bgm       # 기본 배경음악 끄기
  python3 main.py generate --date 2026-12-18 --no-narration # 나레이션만 끄기 (BGM은 유지)
  python3 main.py generate --date 2026-12-19 --auto          # 데이터 자동 생성 → 영상까지 한 번에
  python3 main.py generate --date 2026-12-18 --play
  python3 main.py play     --date 2026-12-18
  python3 main.py upload   --date 2026-12-18 --privacy unlisted
"""
from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.errors import FortuneShortsError, UploadError  # noqa: E402
from src.generator import generate_day  # noqa: E402
from src.langs import LANG_KEYS  # noqa: E402
from src.loader import create_source  # noqa: E402
from src.metadata import VideoMetadata, build_metadata  # noqa: E402
from src.models import FortuneDay, parse_date_arg  # noqa: E402
from src.player import play_video  # noqa: E402
from src.renderer import SceneRenderer, build_font_manager  # noqa: E402
from src.theme import (  # noqa: E402
    ELEMENT_META,
    ELEMENT_ORDER,
    THEME_MODES,
    Theme,
    apply_lang_theme,
    load_theme,
    resolve_theme_for_date,
    theme_mode_of,
)
from src.uploader import load_metadata_sidecar, upload_to_youtube  # noqa: E402
from src.video_builder import build_video, check_ffmpeg, probe_video  # noqa: E402

log = logging.getLogger("fortune-shorts")


# --------------------------------------------------------------------------- #
# 공통
# --------------------------------------------------------------------------- #
def setup_logging(verbose: bool) -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
    except Exception:  # noqa: BLE001
        pass
    logging.basicConfig(
        level=logging.DEBUG if verbose else logging.INFO,
        format="%(levelname)s %(message)s",
        stream=sys.stderr,
    )


def add_common_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--date", default=None, help="날짜: 2026-12-18 또는 '12월 18일 금요일' (기본: 오늘)")
    p.add_argument(
        "--lang", default="ko", choices=list(LANG_KEYS),
        help="버전 언어/콘텐츠: ko=한국 12띠(기본) | zh=중국 十二生肖(간체중문) | en=미국 12별자리(영어)",
    )
    p.add_argument("--data", default=None, help="운세 데이터 파일(.json/.csv) 경로")
    p.add_argument("--data-dir", default=None, help="운세 데이터 폴더 (기본: 프로젝트의 data/)")
    p.add_argument("--auto", action="store_true", help="데이터가 없어도 12띠 운세를 자동 생성해 진행 (키 있으면 LLM, 없으면 내장 생성기)")
    p.add_argument("--provider", default="auto", choices=["auto", "gemini", "openai", "local"], help="자동 생성 방식 (기본 auto)")
    p.add_argument("--api-key", default=None, help="LLM API 키 (기본: 환경변수 GEMINI_API_KEY / OPENAI_API_KEY)")
    p.add_argument("--model", default=None, help="LLM 모델명 (기본: gemini-3.8-flash / gpt-4o-mini)")
    p.add_argument("--no-save", action="store_true", help="--auto 생성 결과를 data/fortunes_YYYY-MM-DD.json에 저장하지 않음")
    p.add_argument("--theme", default=None, help="테마 JSON 경로 (기본: config/theme.json)")
    p.add_argument("--font", default=None, help="한글 폰트 경로 (기본: theme.json 또는 FORTUNE_FONT_PATH)")
    p.add_argument("--font-bold", default=None, help="굵은 한글 폰트 경로 (기본: theme.json 또는 FORTUNE_FONT_BOLD_PATH)")
    p.add_argument("--template-image", default=None, help="배경 템플릿 이미지 경로 (글자·카드가 없는 빈 배경 권장 — 그 위에 내용을 다시 그립니다)")
    p.add_argument("--no-status-icon", action="store_true", help="카드의 ○/△/! 상태 아이콘 숨기기")
    p.add_argument("--show-status-icon", action="store_true", help="카드의 ○/△/! 상태 아이콘 표시 (기본)")
    p.add_argument("--out-dir", default=None, help="출력 폴더 (기본: outputs/YYYY-MM-DD)")
    p.add_argument(
        "--theme-mode", default=None, choices=list(THEME_MODES),
        help="배경 테마: auto_element(기본: 그날 일진 천간 오행 자동) | wood | fire | earth | metal | water | custom",
    )
    p.add_argument("--no-daily-narration", action="store_true", help="오늘의 일진 해설 자동 나레이션(edge-tts)을 넣지 않음")
    p.add_argument("--daily-narration", default=None, help="오늘의 일진 해설 음성 파일 직접 지정 (기본: edge-tts 자동 합성)")
    p.add_argument("--tts-provider", default="edge", choices=["edge", "gemini"], help="일진 해설 음성 합성 엔진 (기본 edge)")
    p.add_argument("--voice", default=None, help="edge-tts 목소리 (기본 ko-KR-SunHiNeural, 남성 ko-KR-InJoonNeural)")
    p.add_argument("--tts-rate", default=None, help="edge-tts 말하기 속도 (기본 +12%%)")
    p.add_argument("--force-tts", action="store_true", help="같은 대본의 캐시된 나레이션 음성이 있어도 다시 합성")
    p.add_argument("--no-publish-daily", action="store_true", help="docs/assets/daily 웹 스튜디오용 배포를 건너뜀")
    p.add_argument("-v", "--verbose", action="store_true", help="자세한 로그 출력")


def resolve_out_dir(args: argparse.Namespace, day: FortuneDay) -> Path:
    if args.out_dir:
        p = Path(args.out_dir).expanduser()
        return p if p.is_absolute() else (Path.cwd() / p)
    lang = getattr(args, "lang", "ko") or "ko"
    folder = day.iso_date if lang == "ko" else f"{day.iso_date}-{lang}"
    return PROJECT_ROOT / "outputs" / folder


def status_icon_option(args: argparse.Namespace) -> bool | None:
    if getattr(args, "no_status_icon", False):
        return False
    if getattr(args, "show_status_icon", False):
        return True
    return None


def themed(theme: Theme, target, args: argparse.Namespace) -> Theme:
    """날짜(또는 --theme-mode)의 오행 테마 + --lang 언어 문구/음성 설정을 적용한 Theme를 반환한다."""
    mode = getattr(args, "theme_mode", None) or theme_mode_of(theme)
    resolved = resolve_theme_for_date(theme, target, mode)
    element = resolved.get("resolved_element")
    if element:
        meta = ELEMENT_META[str(element)]
        pol = str(resolved.get("resolved_polarity_label", "") or "")
        log.info(
            "배경 테마: %s(%s) · %s — %s %s (theme_mode=%s)",
            meta["ko"], meta["hanja"], pol or "-", meta["tone"],
            resolved.get("resolved_polarity_tone", ""), mode,
        )
    else:
        log.info("배경 테마: theme.json colors 그대로 (theme_mode=%s)", mode)
    lang = getattr(args, "lang", "ko") or "ko"
    if lang != "ko":
        resolved = apply_lang_theme(resolved, lang)
        log.info("언어 버전: %s (콘텐츠·나레이션 문구 전환)", lang)
    return resolved


def load_day(args: argparse.Namespace, target, theme: Theme) -> tuple[FortuneDay, str]:
    """CLI 옵션에 따라 데이터 파일 또는 자동 생성으로 FortuneDay를 얻는다."""
    lang = getattr(args, "lang", "ko") or "ko"
    if getattr(args, "data", None):
        source = create_source(PROJECT_ROOT, target, data_file=args.data, lang=lang)
        day = source.get_day(target)
        log.info("데이터 로드: %s", source.describe())
        return day, "file"
    if getattr(args, "auto", False):
        data_dir = Path(args.data_dir).expanduser() if args.data_dir else PROJECT_ROOT / "data"
        if not data_dir.is_absolute():
            data_dir = (PROJECT_ROOT / data_dir).resolve()
        day, used = generate_day(
            target, data_dir, provider=args.provider, api_key=args.api_key, model=args.model,
            save=not args.no_save, logger_=log, lang=lang,
        )
        log.info("자동 생성 provider: %s (lang=%s)", used, lang)
        return day, used
    source = create_source(PROJECT_ROOT, target, data_dir=args.data_dir, lang=lang)
    day = source.get_day(target)
    log.info("데이터 로드: %s", source.describe())
    return day, "file"


# --------------------------------------------------------------------------- #
# 서브커맨드
# --------------------------------------------------------------------------- #
def cmd_preview(args: argparse.Namespace) -> int:
    target = parse_date_arg(args.date)
    theme = themed(load_theme(args.theme, PROJECT_ROOT), target, args)
    day, _ = load_day(args, target, theme)
    fonts = build_font_manager(theme, args.font, args.font_bold, logger_=log)
    renderer = SceneRenderer(
        day, theme, fonts=fonts, template_image=args.template_image,
        show_status_icon=status_icon_option(args), logger_=log,
    )
    out_dir = resolve_out_dir(args, day)
    out_path = Path(args.out).expanduser() if args.out else out_dir / "preview.png"
    if not out_path.is_absolute() and args.out:
        out_path = (Path.cwd() / out_path).resolve()
    renderer.save_preview(out_path)
    print(f"미리보기 저장: {out_path}")
    print(f"날짜: {day.date_label} ({day.iso_date}) / 데이터: {day.source} / 언어: {getattr(day, 'lang', 'ko')}")
    print(f"일진: {renderer.ganji_label} / 오행: {renderer.element_label}")
    print(f"오늘의 팁: {day.daily_tip}")
    return 0


def cmd_generate(args: argparse.Namespace) -> int:
    target = parse_date_arg(args.date)
    theme = themed(load_theme(args.theme, PROJECT_ROOT), target, args)
    day, provider = load_day(args, target, theme)
    out_dir = resolve_out_dir(args, day)
    fonts = build_font_manager(theme, args.font, args.font_bold, logger_=log)
    renderer = SceneRenderer(
        day, theme, fonts=fonts, template_image=args.template_image,
        show_status_icon=status_icon_option(args), logger_=log,
    )
    meta = build_metadata(day, theme)
    bgm_arg: object = False if getattr(args, "no_bgm", False) else args.bgm
    narration_arg: object = False if getattr(args, "no_narration", False) else args.narration
    daily_arg: object = False if getattr(args, "no_daily_narration", False) else args.daily_narration
    result = build_video(
        day, theme, out_dir, renderer=renderer, bgm=bgm_arg, sfx=args.sfx, metadata=meta,
        narration=narration_arg, narration_delay=args.narration_delay, logger_=log,
        daily_narration=daily_arg, prepare_daily=not getattr(args, "no_daily_narration", False),
        publish_daily=not getattr(args, "no_publish_daily", False),
        tts_provider=getattr(args, "tts_provider", "edge"),
        voice=getattr(args, "voice", None), tts_rate=getattr(args, "tts_rate", None),
        force_tts=getattr(args, "force_tts", False),
    )
    print("=== 생성 완료 ===")
    print(f"날짜      : {day.date_label} ({day.iso_date})")
    if day.day_ganji:
        print(f"일진      : {day.day_ganji} · 오행 {renderer.element_label}")
    print(f"배경 테마 : {theme.get('resolved_element_label', '-')} {theme.get('resolved_polarity_label', '')} {theme.get('resolved_element_tone', '')}".rstrip())
    print(f"오늘의 팁 : {day.daily_tip}")
    print(f"나레이션 대본: {day.narration_script}")
    for f in day.fortunes:
        if f.basis:
            print(f"  - {f.icon} {f.name}: {f.basis} ({f.relation})")
    print(f"데이터    : {day.source} (provider={provider})")
    print(f"영상      : {result.video_path}")
    print(f"미리보기  : {result.preview_path}")
    print(f"메타데이터: {result.metadata_path}")
    if result.daily_narration_path:
        print(
            f"일진 해설 : {result.daily_narration_path} ({result.daily_narration_seconds:.2f}초"
            f"{', 캐시 재사용' if result.daily_narration_cached else ''})"
        )
    if result.daily_narration_public:
        print(f"웹 배포   : {result.daily_narration_public}")
    print(
        f"스펙      : {result.width}x{result.height}, {result.probe['video_codec']}/{result.probe['audio_codec']}, "
        f"{result.duration:.2f}초, 오디오={result.audio_mode}, {result.probe['size_bytes'] / 1024 / 1024:.2f}MB"
    )

    exit_code = 0
    if args.upload:
        try:
            upload_result = do_upload(day, theme, result.video_path, meta, args)
            print(f"YouTube   : {upload_result.url} (privacy={upload_result.privacy_status})")
        except UploadError as exc:
            log.error("%s", exc)
            exit_code = 1

    if args.play:
        ok = play_video(result.video_path, args.player_cmd, logger_=log)
        if not ok:
            log.warning("자동 재생을 완료하지 못했습니다(헤드리스 환경일 수 있음). 영상 파일은 정상 저장되었습니다.")
    return exit_code


def cmd_play(args: argparse.Namespace) -> int:
    target = parse_date_arg(args.date)
    theme = load_theme(args.theme, PROJECT_ROOT)
    if args.file:
        video = Path(args.file).expanduser()
        if not video.is_absolute():
            video = (Path.cwd() / video).resolve()
    else:
        lang = getattr(args, "lang", "ko") or "ko"
        default_dir = target.isoformat() if lang == "ko" else f"{target.isoformat()}-{lang}"
        base = Path(args.out_dir).expanduser() if args.out_dir else (PROJECT_ROOT / "outputs" / default_dir)
        if args.out_dir and not base.is_absolute():
            base = (Path.cwd() / base).resolve()
        video = base / "shorts.mp4"
    if not video.exists():
        log.error(
            "재생할 영상이 없습니다: %s\n"
            "먼저 `python3 main.py generate --date %s` 로 영상을 만드세요.", video, target.isoformat(),
        )
        return 1
    played = play_video(video, args.player_cmd, logger_=log)
    if not played:
        log.warning("플레이어 실행에 실패했지만 영상 파일은 그대로 있습니다: %s", video)
    return 0


def do_upload(day: FortuneDay, theme: Theme, video_path: Path, meta: VideoMetadata, args: argparse.Namespace) -> object:
    title = getattr(args, "title", None)
    description = getattr(args, "description", None)
    if title:
        meta = VideoMetadata(title=title, description=meta.description, hashtags=meta.hashtags, tags=meta.tags)
    if description:
        meta = VideoMetadata(title=meta.title, description=description, hashtags=meta.hashtags, tags=meta.tags)
    log.info("YouTube 업로드 시작: %s", video_path)
    return upload_to_youtube(
        video_path=video_path,
        metadata=meta,
        client_secrets_path=args.client_secrets,
        token_path=args.token,
        privacy_status=args.privacy,
        category_id=args.category_id,
        project_root=PROJECT_ROOT,
        logger_=log,
    )


def cmd_upload(args: argparse.Namespace) -> int:
    target = parse_date_arg(args.date)
    theme = load_theme(args.theme, PROJECT_ROOT)
    if args.file:
        video = Path(args.file).expanduser()
        if not video.is_absolute():
            video = (Path.cwd() / video).resolve()
        if not video.exists():
            raise FileNotFoundError(f"업로드할 영상 파일이 없습니다: {video}")
        if args.meta_file:
            meta = load_metadata_sidecar(Path(args.meta_file))
        elif (video.parent / "metadata.txt").exists() and not args.auto and not args.data:
            meta = load_metadata_sidecar(video)
        else:
            day, _ = load_day(args, target, theme)
            meta = build_metadata(day, theme)
        day_for_upload = None
    else:
        day, _ = load_day(args, target, theme)
        lang = getattr(args, "lang", "ko") or "ko"
        default_dir = day.iso_date if lang == "ko" else f"{day.iso_date}-{lang}"
        base = Path(args.out_dir).expanduser() if args.out_dir else (PROJECT_ROOT / "outputs" / default_dir)
        if args.out_dir and not base.is_absolute():
            base = (Path.cwd() / base).resolve()
        video = base / "shorts.mp4"
        meta = build_metadata(day, theme)
        day_for_upload = day
    if not video.exists():
        log.error("업로드할 영상이 없습니다: %s\n먼저 `python3 main.py generate ...`로 영상을 만드세요.", video)
        return 1
    result = do_upload(day_for_upload, theme, video, meta, args)
    print("=== YouTube 업로드 완료 ===")
    print(f"영상 URL : {result.url}")
    print(f"영상 ID  : {result.video_id}")
    print(f"공개 범위: {result.privacy_status}")
    print(f"제목     : {result.title}")
    return 0


def cmd_narrate(args: argparse.Namespace) -> int:
    """여러 날짜의 일진 해설 음성을 미리 만들어 docs/assets/daily/에 배포한다(웹 스튜디오용)."""
    from datetime import date as _date, timedelta

    from src.audio import prepare_daily_narration

    base = load_theme(args.theme, PROJECT_ROOT)
    start = parse_date_arg(args.date)
    days = int(args.days or 1)
    ok_count = 0
    for i in range(max(1, days)):
        target = start + timedelta(days=i)
        theme = themed(base, target, args)
        day, _ = load_day(args, target, theme)
        res = prepare_daily_narration(
            day, theme, PROJECT_ROOT / "outputs" / (day.iso_date if (getattr(args, "lang", "ko") or "ko") == "ko" else f"{day.iso_date}-{getattr(args, 'lang', 'ko')}"), project_root=PROJECT_ROOT,
            provider=args.tts_provider, voice=args.voice, rate=args.tts_rate,
            publish=not getattr(args, "no_publish_daily", False), force=args.force_tts, logger_=log,
            lang=getattr(args, "lang", "ko") or "ko",
        )
        if res is None:
            print(f"{target.isoformat()} ({day.day_ganji}) — 실패")
            continue
        ok_count += 1
        print(
            f"{target.isoformat()} ({day.day_ganji}) — {res.duration_sec:.2f}초"
            f"{' (캐시)' if res.cached else ''} → {res.path}"
            + (f" / 웹 {res.public_path}" if res.public_path else "")
        )
        print(f"  대본: {res.script}")
    print(f"완료: {ok_count}/{days}일")
    return 0 if ok_count else 1


def cmd_verify(args: argparse.Namespace) -> int:
    """생성된 영상을 ffprobe로 검증해 출력한다."""
    check_ffmpeg()
    target = parse_date_arg(args.date)
    lang = getattr(args, "lang", "ko") or "ko"
    default_dir = target.isoformat() if lang == "ko" else f"{target.isoformat()}-{lang}"
    base = Path(args.out_dir).expanduser() if args.out_dir else (PROJECT_ROOT / "outputs" / default_dir)
    video = Path(args.file).expanduser() if args.file else base / "shorts.mp4"
    if not video.exists():
        log.error("검증할 영상이 없습니다: %s", video)
        return 1
    p = probe_video(video)
    print(f"파일     : {p['path']}")
    print(f"해상도   : {p['width']}x{p['height']}")
    print(f"비디오   : {p['video_codec']} ({p['pix_fmt']})")
    print(f"오디오   : {p['audio_codec']} ({p['audio_sample_rate']}Hz)")
    print(f"길이     : {p['duration']:.2f}초")
    print(f"용량     : {p['size_bytes'] / 1024 / 1024:.2f}MB")
    print(f"언어     : {lang}")
    ok = (
        p["width"] == 1080 and p["height"] == 1920
        and p["video_codec"] == "h264" and p["audio_codec"] == "aac"
        and 45.0 <= p["duration"] <= 65.0
    )
    print(f"판정     : {'PASS (1080x1920, h264/aac, 45~65초)' if ok else 'CHECK NEEDED'}")
    return 0 if ok else 2


# --------------------------------------------------------------------------- #
# 파서
# --------------------------------------------------------------------------- #
def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="fortune-shorts",
        description="오늘의 띠별 운세 유튜브 쇼츠(1080x1920 MP4) 자동 생성기",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "예시:\n"
            "  python3 main.py preview  --date 2026-12-18\n"
            "  python3 main.py generate --date 2026-12-18\n"
            "  python3 main.py generate --date 2026-12-19 --auto\n"
            "  python3 main.py generate --date 2026-12-18 --play\n"
            "  python3 main.py upload   --date 2026-12-18 --privacy unlisted\n"
        ),
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_preview = sub.add_parser("preview", help="정지 표(preview.png) 1장만 렌더링")
    add_common_args(p_preview)
    p_preview.add_argument("--out", default=None, help="미리보기 PNG 저장 경로 (기본: outputs/YYYY-MM-DD/preview.png)")
    p_preview.set_defaults(func=cmd_preview)

    p_gen = sub.add_parser("generate", help="운세 데이터 로드/자동생성 → 미리보기/영상/메타데이터 생성")
    add_common_args(p_gen)
    p_gen.add_argument("--bgm", default=None, help="배경음악 파일 (기본: theme.json audio.bgm — assets/bgm_calm.mp3)")
    p_gen.add_argument("--no-bgm", action="store_true", help="기본 배경음악(theme.json audio.bgm)을 끄기")
    p_gen.add_argument("--sfx", default=None, help="띠 전환 효과음 파일 (기본: theme.json audio.sfx)")
    p_gen.add_argument("--narration", default=None, help="나레이션 오디오 파일 (기본: theme.json audio.narration_path — assets/narration_cta.mp3)")
    p_gen.add_argument("--no-narration", action="store_true", help="기본 나레이션(theme.json audio.narration_path)을 끄기")
    p_gen.add_argument("--narration-delay", default=None, help="나레이션 시작 시각(초) 또는 'auto' (기본: theme.json의 narration_delay_sec 0.3초에 초반 1회 + narration_repeat_outro면 아웃트로에 1회 더; 이 옵션을 주면 지정한 1회만 배치, 'auto'면 아웃트로 1회만)")
    p_gen.add_argument("--play", action="store_true", help="생성 직후 기본 플레이어로 자동 재생")
    p_gen.add_argument("--player-cmd", default=None, help="재생에 사용할 플레이어 명령 (예: 'mpv --fs {file}') 또는 환경변수 FORTUNE_PLAYER_CMD")
    p_gen.add_argument("--upload", action="store_true", help="생성 후 YouTube에 업로드 (기본 비활성)")
    p_gen.add_argument("--privacy", default="unlisted", choices=["private", "unlisted", "public"], help="YouTube 공개 범위 (기본 unlisted)")
    p_gen.add_argument("--client-secrets", default=None, help="YouTube OAuth client_secrets.json 경로 (또는 YOUTUBE_CLIENT_SECRETS)")
    p_gen.add_argument("--token", default=None, help="YouTube OAuth token.json 경로 (또는 YOUTUBE_TOKEN_PATH)")
    p_gen.add_argument("--category-id", default="22", help="YouTube 카테고리 ID (기본 22: People & Blogs)")
    p_gen.set_defaults(func=cmd_generate)

    p_play = sub.add_parser("play", help="생성된 shorts.mp4를 자동 재생")
    add_common_args(p_play)
    p_play.add_argument("--file", default=None, help="재생할 영상 경로 (기본: outputs/YYYY-MM-DD/shorts.mp4)")
    p_play.add_argument("--player-cmd", default=None, help="플레이어 명령 (예: 'mpv --fs {file}') 또는 환경변수 FORTUNE_PLAYER_CMD")
    p_play.set_defaults(func=cmd_play)

    p_up = sub.add_parser("upload", help="생성된 영상을 YouTube Data API v3로 업로드")
    add_common_args(p_up)
    p_up.add_argument("--file", default=None, help="업로드할 영상 경로 (기본: outputs/YYYY-MM-DD/shorts.mp4)")
    p_up.add_argument("--privacy", default="unlisted", choices=["private", "unlisted", "public"], help="공개 범위 (기본 unlisted)")
    p_up.add_argument("--client-secrets", default=None, help="YouTube OAuth client_secrets.json 경로 (또는 YOUTUBE_CLIENT_SECRETS)")
    p_up.add_argument("--token", default=None, help="YouTube OAuth token.json 경로 (또는 YOUTUBE_TOKEN_PATH)")
    p_up.add_argument("--category-id", default="22", help="YouTube 카테고리 ID (기본 22)")
    p_up.add_argument("--title", default=None, help="제목 덮어쓰기")
    p_up.add_argument("--description", default=None, help="설명 덮어쓰기")
    p_up.add_argument("--meta-file", default=None, help="metadata.txt 경로 직접 지정")
    p_up.set_defaults(func=cmd_upload)

    p_ver = sub.add_parser("verify", help="생성된 영상을 ffprobe로 검증 (해상도/코덱/길이)")
    add_common_args(p_ver)
    p_ver.add_argument("--file", default=None, help="검증할 영상 경로")
    p_ver.set_defaults(func=cmd_verify)

    p_nar = sub.add_parser("narrate", help="여러 날짜의 오늘의 일진 해설 음성을 미리 만들어 docs/assets/daily/에 배포")
    add_common_args(p_nar)
    p_nar.add_argument("--days", default=5, type=int, help="--date부터 며칠치를 만들지 (기본 5)")
    p_nar.set_defaults(func=cmd_narrate)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    setup_logging(getattr(args, "verbose", False))
    try:
        return int(args.func(args) or 0)
    except FortuneShortsError as exc:
        log.error("%s", exc)
        return 1
    except KeyboardInterrupt:
        log.warning("사용자에 의해 중단되었습니다.")
        return 130
    except Exception as exc:  # noqa: BLE001
        log.error("예상치 못한 오류: %s: %s", type(exc).__name__, exc)
        if getattr(args, "verbose", False):
            raise
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
