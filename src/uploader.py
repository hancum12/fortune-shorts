"""YouTube Data API v3 업로드 (선택 기능, --upload 시에만 동작).

OAuth 인증 파일 경로:
  - client_secrets.json : Google Cloud Console > YouTube Data API v3 사용 설정 > OAuth 동의 화면(외부/테스트)
                          > 사용자 인증 정보 > OAuth 클라이언트 ID(데스크톱 앱) > JSON 다운로드
  - token.json          : 최초 1회 브라우저 로그인 후 자동 생성됨 (계정 토큰, 절대 공유 금지)
경로는 CLI 인자(--client-secrets/--token) 또는 환경변수(YOUTUBE_CLIENT_SECRETS/YOUTUBE_TOKEN_PATH)로 지정한다.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .errors import UploadError
from .metadata import VideoMetadata

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
DEFAULT_PRIVACY = "unlisted"
CATEGORY_ID_PEOPLE_BLOGS = "22"  # YouTube 카테고리: People & Blogs


@dataclass
class UploadResult:
    video_id: str
    url: str
    privacy_status: str
    title: str


def resolve_upload_paths(
    project_root: Path,
    client_secrets: str | None = None,
    token_path: str | None = None,
) -> tuple[Path, Path]:
    cs_raw = client_secrets or os.environ.get("YOUTUBE_CLIENT_SECRETS") or str(project_root / "config" / "client_secrets.json")
    tk_raw = token_path or os.environ.get("YOUTUBE_TOKEN_PATH") or str(project_root / "config" / "token.json")
    cs = Path(cs_raw).expanduser()
    tk = Path(tk_raw).expanduser()
    if not cs.is_absolute():
        cs = (project_root / cs).resolve() if not (Path.cwd() / cs).exists() else (Path.cwd() / cs).resolve()
    if not tk.is_absolute():
        tk = (project_root / tk).resolve() if not (Path.cwd() / tk).exists() else (Path.cwd() / tk).resolve()
    return cs, tk


def _import_google():
    try:
        from google.auth.transport.requests import Request  # noqa: F401
        from google.oauth2.credentials import Credentials  # noqa: F401
        from google_auth_oauthlib.flow import InstalledAppFlow  # noqa: F401
        from googleapiclient.discovery import build  # noqa: F401
        from googleapiclient.http import MediaFileUpload  # noqa: F401
    except ImportError as exc:
        raise UploadError(
            "YouTube 업로드에는 추가 패키지가 필요합니다 (현재 미설치).\n"
            "해결: `pip install -r requirements.txt` 또는\n"
            "      `pip install google-api-python-client google-auth-oauthlib`\n"
            f"(상세: {exc})"
        ) from exc


def _read_metadata_from_txt(path: Path) -> VideoMetadata:
    """metadata.txt에서 제목/설명/태그를 읽는다(데이터 파일 없이 --file만 줄 때 사용)."""
    text = path.read_text(encoding="utf-8")
    sections: dict[str, str] = {}
    current = None
    buf: list[str] = []
    for line in text.splitlines():
        if line in ("[제목]", "[설명]", "[고정 댓글]", "[해시태그]", "[태그]"):
            if current:
                sections[current] = "\n".join(buf).strip()
            current = line
            buf = []
        else:
            buf.append(line)
    if current:
        sections[current] = "\n".join(buf).strip()
    tags = [t.strip() for t in sections.get("[태그]", "").split(",") if t.strip()]
    hashtags = sections.get("[해시태그]", "").split()
    return VideoMetadata(
        title=sections.get("[제목]", ""),
        description=sections.get("[설명]", ""),
        hashtags=hashtags,
        tags=tags,
        pinned_comment=sections.get("[고정 댓글]", ""),
    )


def load_metadata_sidecar(video_path: Path) -> VideoMetadata:
    meta_txt = video_path.parent / "metadata.txt"
    if not meta_txt.exists():
        raise UploadError(
            f"업로드할 제목/설명을 찾지 못했습니다: {meta_txt} 가 없습니다.\n"
            "해결: 먼저 `python3 main.py generate --date ...`를 실행해 metadata.txt를 만들거나 "
            "--title/--description을 직접 지정하세요."
        )
    return _read_metadata_from_txt(meta_txt)


def check_upload_prerequisites(client_secrets_path: Path, video_path: Path | None = None) -> list[str]:
    """업로드 전 사전 확인. 치명적 문제는 UploadError, 경고는 리스트로 반환."""
    warnings: list[str] = []
    _import_google()
    if video_path is not None and not Path(video_path).exists():
        raise UploadError(f"업로드할 영상 파일이 없습니다: {video_path}")
    if not client_secrets_path.exists():
        raise UploadError(
            "YouTube OAuth 인증 파일(client_secrets.json)을 찾을 수 없습니다.\n"
            f"확인한 경로: {client_secrets_path}\n"
            "준비 방법:\n"
            "  1) Google Cloud Console(https://console.cloud.google.com)에서 새 프로젝트 생성\n"
            "  2) 'API 및 서비스 > 라이브러리'에서 'YouTube Data API v3' 사용 설정\n"
            "  3) 'OAuth 동의 화면'에서 외부(External) + 테스트 사용자로 본인 Gmail 등록\n"
            "  4) '사용자 인증 정보 > OAuth 클라이언트 ID 만들기 > 데스크톱 앱' 후 JSON 다운로드\n"
            "  5) 파일을 위 경로에 두거나 --client-secrets / 환경변수 YOUTUBE_CLIENT_SECRETS로 지정"
        )
    return warnings


def upload_to_youtube(
    video_path: str | Path,
    metadata: VideoMetadata,
    client_secrets_path: str | Path | None = None,
    token_path: str | Path | None = None,
    privacy_status: str = DEFAULT_PRIVACY,
    category_id: str = CATEGORY_ID_PEOPLE_BLOGS,
    project_root: Path | None = None,
    logger_: logging.Logger | None = None,
) -> UploadResult:
    """YouTube Data API v3로 영상을 업로드하고 UploadResult를 반환한다."""
    log = logger_ or logging.getLogger(__name__)
    project_root = project_root or Path(__file__).resolve().parent.parent
    if client_secrets_path is None or token_path is None:
        cs_def, tk_def = resolve_upload_paths(
            project_root,
            str(client_secrets_path) if client_secrets_path else None,
            str(token_path) if token_path else None,
        )
        client_secrets_path = client_secrets_path or cs_def
        token_path = token_path or tk_def
    cs_path, tk_path = Path(client_secrets_path).expanduser(), Path(token_path).expanduser()

    video = Path(video_path).expanduser()
    if not video.exists():
        raise UploadError(f"업로드할 영상 파일이 없습니다: {video}")
    if privacy_status not in ("private", "unlisted", "public"):
        raise UploadError("privacy_status는 private | unlisted | public 중 하나여야 합니다.")
    check_upload_prerequisites(cs_path, video)
    if not metadata.title.strip():
        raise UploadError("업로드할 영상 제목(title)이 비어 있습니다.")

    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    creds = None
    if tk_path.exists():
        try:
            creds = Credentials.from_authorized_user_file(str(tk_path), SCOPES)
        except Exception as exc:  # noqa: BLE001
            log.warning("저장된 토큰(%s)을 읽지 못했습니다: %s — 다시 인증합니다.", tk_path, exc)
            creds = None
    if creds is not None and not creds.valid:
        if creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception as exc:  # noqa: BLE001
                log.warning("토큰 갱신 실패: %s — 다시 인증합니다.", exc)
                creds = None
        else:
            creds = None
    if creds is None:
        log.info("YouTube OAuth 인증이 필요합니다. 브라우저가 열리면 업로드할 채널의 Google 계정으로 로그인하세요...")
        try:
            flow = InstalledAppFlow.from_client_secrets_file(str(cs_path), SCOPES)
            creds = flow.run_local_server(port=0, open_browser=True)
        except Exception as exc:  # noqa: BLE001
            raise UploadError(
                "YouTube OAuth 로그인에 실패했습니다: "
                f"{exc}\n"
                "해결: 브라우저가 있는 데스크톱 환경에서 한 번 실행해 token.json을 만든 뒤, "
                "그 파일을 --token 또는 환경변수 YOUTUBE_TOKEN_PATH로 지정하세요. "
                "(서버/헤드리스 환경에서는 최초 인증이 불가능합니다)"
            ) from exc
        tk_path.parent.mkdir(parents=True, exist_ok=True)
        tk_path.write_text(creds.to_json(), encoding="utf-8")
        try:
            os.chmod(tk_path, 0o600)
        except OSError:
            pass
        log.info("OAuth 토큰을 저장했습니다: %s (이 파일은 절대 공유하지 마세요)", tk_path)

    try:
        service = build("youtube", "v3", credentials=creds)
        body: dict[str, Any] = {
            "snippet": {
                "title": metadata.title[:100],
                "description": metadata.description[:5000],
                "tags": metadata.tags[:30],
                "categoryId": str(category_id),
            },
            "status": {
                "privacyStatus": privacy_status,
                "selfDeclaredMadeForKids": False,
            },
        }
        media = MediaFileUpload(str(video), mimetype="video/mp4", chunksize=1024 * 1024 * 4, resumable=True)
        request = service.videos().insert(part="snippet,status", body=body, media_body=media)
        response = None
        while response is None:
            status, response = request.next_chunk()
            if status:
                log.info("  업로드 진행률: %d%%", int(status.progress() * 100))
    except HttpError as exc:
        detail = ""
        try:
            detail = exc.content.decode("utf-8", errors="replace")[:500]
        except Exception:  # noqa: BLE001
            detail = str(exc)
        raise UploadError(
            f"YouTube 업로드 API 오류 (HTTP {exc.resp.status}): {detail}\n"
            "확인: YouTube Data API v3 사용 설정 여부, OAuth 동의 화면 테스트 사용자 등록, "
            "채널이 있는 계정인지, 업로드 할당량(하루 6회 정도)을 초과하지 않았는지."
        ) from exc
    except Exception as exc:  # noqa: BLE001
        raise UploadError(f"YouTube 업로드 실패: {exc}") from exc

    video_id = str(response.get("id", ""))
    if not video_id:
        raise UploadError(f"YouTube 응답에 영상 ID가 없습니다: {str(response)[:300]}")
    url = f"https://www.youtube.com/shorts/{video_id}"
    log.info("YouTube 업로드 완료: %s (privacy=%s)", url, privacy_status)
    return UploadResult(video_id=video_id, url=url, privacy_status=privacy_status, title=metadata.title)
