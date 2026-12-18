"""공통 예외 정의."""
from __future__ import annotations


class FortuneShortsError(Exception):
    """프로젝트 모든 예외의 베이스."""


class DateParseError(FortuneShortsError, ValueError):
    """날짜 문자열을 해석하지 못했을 때."""


class FortuneDataError(FortuneShortsError):
    """운세 데이터 파일을 찾지 못했거나 읽지 못했을 때."""


class FortuneValidationError(FortuneDataError):
    """운세 데이터가 스키마(12띠/아이콘/문구 등)를 어겼을 때."""

    def __init__(self, source: str, issues: list[str]) -> None:
        self.source = source
        self.issues = list(issues)
        lines = "\n".join(f"  - {issue}" for issue in self.issues)
        super().__init__(f"운세 데이터 검증에 실패했습니다 ({source}):\n{lines}")


class FontNotFoundError(FortuneShortsError):
    """한글 폰트를 찾지 못했을 때."""


class ThemeError(FortuneShortsError):
    """테마 설정 파일을 읽지 못했을 때."""


class FFmpegNotFoundError(FortuneShortsError):
    """ffmpeg/ffprobe가 설치되어 있지 않거나 인코더가 없을 때."""


class VideoBuildError(FortuneShortsError):
    """영상 합성 중 오류."""


class UploadError(FortuneShortsError):
    """YouTube 업로드 사전 조건/실행 오류."""
