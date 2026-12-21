# 🎬 띠별 운세 쇼츠 스튜디오 (`fortune-shorts`)

매일 **오늘의 띠별 운세 유튜브 쇼츠(9:16, 1080×1920 MP4)** 를 자동 생성·재생·업로드하는 Python 프로그램과, 브라우저에서 바로 편집·미리보기·내보내기 하는 **웹 스튜디오**입니다.

- 🌐 **웹 스튜디오 (GitHub Pages)**: <https://hancum12.github.io/fortune-shorts/>
- 💻 **저장소**: <https://github.com/hancum12/fortune-shorts>

전통 붉은빛 그라데이션 배경 + 금색 격자 테두리 + 매듭/술·구름·반짝임 장식 + 크림색 12띠 카드 + 복주머니 배너 디자인을 **외부 이미지 없이 Pillow(그리고 웹은 Canvas)만으로** 그립니다. 배경 템플릿 이미지를 직접 넣을 수도 있습니다.

---

## ✨ 주요 기능

| 구분 | 내용 |
|---|---|
| 60갑자 일진 엔진 | 양력 날짜 → **오늘의 60갑자 일진** 계산 (`2000-01-01 = 무오(戊午, index 54)` 기준) |
| 12띠 전통 상성 | 일진의 지지 × 띠 지지로 **본명일·육합·삼합·상충·형·해·파·평** 판정 → 등급 `○`(길) / `△`(보통) / `!`(주의) + 근거 라벨 + 쉬운 한 줄 설명 |
| 운세 자동 생성 | API 키 없이 동작하는 **일진·상성 기반 내장 생성기**, 키가 있으면 **Gemini / OpenAI**가 일진·상성을 근거로 문구 작성 |
| 영상 렌더링 | 1080×1920, 30fps, **58초**(인트로 4.5초 — ‘오늘의 일진 & 한 줄 팁’ 카드 + 12띠 × 4.0초 하이라이트 + 아웃트로 5.5초), H.264(`libx264`, `yuv420p`) + AAC MP4 |
| 오디오 | BGM `assets/bgm_calm.mp3`(30초 루프, `volume=0.14`, 페이드 인/아웃) + **오늘의 일진 해설 자동 나레이션** `outputs/YYYY-MM-DD/narration_daily.mp3`(`edge-tts` `ko-KR-SunHiNeural`가 그날의 `narration_script`를 낭독, 16~19초, 초반 0.30초부터) + 아웃트로 CTA `assets/narration_cta.mp3`(운명당 무료 사주 안내 포함, 5.16초, 영상 끝 0.5초 전 종료). `--no-bgm` / `--no-narration` / `--no-daily-narration` / `--daily-narration 파일` / `--tts-provider edge|gemini` / `--voice` / `--tts-rate` / `--force-tts`로 제어, 띠 전환 SFX 믹싱, 모두 없으면 무음 AAC 트랙 자동 생성 |
| 일진·상성 화면 표시 | 상단 날짜 배지에 오늘의 일진(`• 12월 18일 금요일 · 병인일(호랑이 날) •`) 표시(고정) + 카드 오른쪽에 입체 알약 등급 배지(표정 아이콘 + `대길`/`무난`/`조심`) + 하단 고정 범례(`대길(합·내 띠 날)  무난(평·파)  조심(충·형·해)`, 표정 얼굴 벡터 아이콘과 초록·주황·빨강). 순서는 **12띠 카드 → 등급 범례(크게) → 붉은 배너 → 입춘 안내문**이며, 붉은 배너(`내 띠 찾으면 두 번 톡톡! 복 받아 가세요 ♥`)는 인트로·12띠 보드·아웃트로 **영상 내내 고정 표시**되고, ① 1.3초 주기 맥박(밝기·금테 두께·금빛 광채) ② 2.6초 주기 대각선 빛 스윕 ③ 왼쪽 ‘톡! 톡!’ 2박자 손가락+하트 좋아요 버튼+파동 링 ④ 오른쪽 복주머니 좌우 까닥 흔들림 애니메이션이 30fps 매 프레임 살아 움직인다(Python Pillow와 웹 Canvas가 같은 수식·계수 `CTA_ANIM` 사용) |
| 유튜브 쇼츠 안전 영역 | **기본값 OFF — 9:16 전체 화면(1080×1920)에 꽉 차게** 렌더링. `theme.json`의 `safe_area.enabled`를 `true`로 켜면 우측 18%(x≥885) · 하단 28%(y≥1382)를 비우고 비율도 조절 가능 |
| 자동 재생 | `--play` — Windows `os.startfile` / macOS `open` / Linux `xdg-open` 또는 `--player-cmd` / `FORTUNE_PLAYER_CMD` |
| 유튜브 업로드 | YouTube Data API v3 (`--upload` 시에만 동작), OAuth 파일 경로 분리(`--client-secrets`, `--token`, `YOUTUBE_CLIENT_SECRETS`, `YOUTUBE_TOKEN_PATH`) |
| 🎬 스토리텔링 롱폼 스튜디오 | **`docs/longform.html`** — 쇼츠 스튜디오의 날짜·일진·오행·12띠 운세·한 줄 팁을 `localStorage(fortune_longform_handoff_v1)` + `?date=`로 그대로 넘겨받아(100% 호환) **《심리를 부탁해》 스타일 8장(약 10분, 나레이션 4,200~4,800자) 스토리텔링 대본 + 사람이 등장하는 2D 따뜻한 한국 애니메이션 장면 프롬프트**를 만들고 **16:9 HD(1280×720, 30fps) 롱폼 MP4**로 내보냅니다. 모바일 우선 **3단계 단순 UI**(① 날짜 & 대본 → ② 장면별 꾸미기(16:9 미리보기 + `1장`~`8장` 탭 + 선택한 1장만 편집) → ③ 하단 고정 `🎬 16:9 영상 만들기`·복사 버튼), 오행 5종 **움직이는 아트 배경**(등불 살랑임·불티/빛망울 반짝임·물결·별빛·나뭇잎 흐름) 또는 **이미지·짧은 MP4/WebM 영상 클립 업로드**(장면 길이에 맞춰 `video.currentTime = 로컬시간 % duration` 루프 재생), 장면별 🎤 녹음·길이, ✨ Gemini로 8장 대본 다시 쓰기(쇼츠와 키 공유), 📋 대본·프롬프트 복사, 📌 유튜브 제목·설명·댓글 복사, WebCodecs + OfflineAudioContext + mp4-muxer 고속 MP4(자동 다운로드·다시 저장·공유) |
| 웹 스튜디오 | 실시간 9:16 Canvas 미리보기(꽉 찬 화면 기본), 12띠 편집, 상성 근거 뱃지 + 쉬운 설명, 하이라이트 55초 미리 재생, 자동 채우기(로컬/AI), **🎬 55초 영상 바로 만들기 — 기본 자동(고속 MP4): 비실시간 WebCodecs(VideoEncoder H.264 + AudioEncoder AAC/Opus + OfflineAudioContext + 로컬 번들 mp4-muxer)로 진짜 30fps H.264/AAC .mp4 생성 / 호환 녹화(WebM): MediaRecorder 폴백, 장면 캔버스 캐싱, 📤 파일 공유, BGM+나레이션 2회 믹싱**, 📌 제목 / 📝 설명·해시태그 / 💬 고정 댓글 3단 복붙 버튼(각각 클립보드 복사 + 날짜 연동 실시간 미리보기), PNG·JSON·theme.json 내보내기, 모바일(390px)~PC 반응형 |
| 🎨 일진 오행 5색 테마 | 천간 오행(`갑·을=목` `병·정=화` `무·기=토` `경·신=금` `임·계=수`)을 60갑자 계산기에 추가하고, 5종 전통 팔레트(**목** 청록·비취 `#0F4C3A→#1E7A5E` / **화** 단청 홍색 `#A8241E→#D9462F` / **토** 황금·황토 `#7E4E12→#C48324` / **금** 먹색·은빛+금테 `#252E3D→#45536B` / **수** 깊은 남색·청자 `#13264B→#244880`)로 배경·금테·제목·배지·배너·구름·복주머니를 함께 바꿉니다. `theme_mode: auto_element`(기본 — 그날 일진 오행 자동) / `wood`·`fire`·`earth`·`metal`·`water`(수동 고정) / `custom`(theme.json colors 그대로). 어떤 테마에서도 12띠 크림 카드·대길/무난/조심 표정 배지·날짜 배지·하단 배너·입춘 안내문 대비 유지 |
| 🖼️ 오행 5종 배경 무늬 + 천간 음양 변주 | 색뿐 아니라 **배경 그림(무늬)도 오행마다 달라집니다**(Python `src/renderer.py` · 웹 `docs/index.html` 동일): **목(木)** 좌우 대나무 줄기·위아래 잎사귀 / **화(火)** 은은한 전통 창살 격자·창살 프리즈·등불 / **토(土)** 위아래 기와지붕 처마 띠·겹겹의 산수 능선 / **금(金)** 제목 뒤 보름달·구름·별 / **수(水)** 아래쪽 물결·위쪽 별빛. 같은 오행이 이틀 연속 걸려도(예: 12-20 무진=양토 → 12-21 기사=음토) 한눈에 구분되도록 **천간 음양(홀짝)** 을 반영합니다 — 양간(갑·병·무·경·임)=밝은 톤·여유 있는 무늬 간격·위쪽 햇살 광휘, 음간(을·정·기·신·계)=깊고 묵직한 톤·촘촘한 무늬·가장자리 비네트 |
| 💡 오늘의 한 줄 팁 (`daily_tip`) | 그날의 일진(천간 오행·지지 띠)·계절(월)에 맞춰 45~70자 다정한 생활 조언을 매일 새로 만듭니다(일진 index·올해 일수·연도로 조합 → 60일 주기 반복 없음). Gemini 프롬프트·규칙 폴백 모두 지원, 인트로 카드에 크게 표시(아웃트로에도 한 번 더) |
| 🎙️ 오늘의 나레이션 대본 (`narration_script`) | `12월 19일 토요일, 오늘은 정묘일이에요. 따뜻한 불기운이 도는 토끼의 날이라 토끼띠와 양띠, 개띠, 돼지띠가 특히 좋습니다. …두 번 톡톡 누르고, 무료 사주는 고정 댓글 운명당에서 받아 보세요!` 형식으로 날짜·일진·오행·가장 좋은(○ 대길) 띠·한 줄 팁·CTA를 묶은 16~19초 낭독용 대본. `metadata.txt`의 `[오늘의 나레이션 대본]` 섹션에 저장되고 `edge-tts` 나레이션이 이 대본을 그대로 읽습니다 |
| 📚 날짜별 해설 음성 배포 | `python3 main.py narrate --date 2026-12-18 --days 5` → `docs/assets/daily/YYYY-MM-DD.mp3`(+`.json`, `index.json`)를 미리 만들어 GitHub Pages에서 **API 키 없이** 그날의 일진 해설을 바로 재생·믹싱 |

---

## 🌍 글로벌 3개국 버전 (🇰🇷 12띠 · 🇨🇳 十二生肖 · 🇺🇸 12별자리) — 2026-12-20 추가

같은 스튜디오에서 **한국(12띠) / 중국(十二生肖 · 简体中文) / 미국(12별자리 · English)** 세 가지 버전을 골라 유튜브 쇼츠를 만들 수 있습니다. 스튜디오 UI·안내·버튼은 한국어 그대로이고, **캔버스에 그려지는 영상(제목·날짜 배지·카드 12개·등급 배지·범례·하단 배너·안내문)·나레이션 대본·유튜브 쇼츠 복붙 양식**이 선택한 국가의 언어와 콘텐츠로 즉시 바뀝니다.

### 웹 스튜디오 (`docs/index.html`)

- 상단 **`🇰🇷 한국 (12띠)` / `🇨🇳 중국 (十二生肖)` / `🇺🇸 미국 (Zodiac)`** 버튼(선택기)으로 전환합니다. 같은 날짜 기준으로 그 언어의 12개 항목을 다시 채우고, 캔버스·편집기·나레이션 대본·복붙 양식·나레이션 음성(`docs/assets/daily/zh|en/날짜.mp3` 또는 `assets/narration_cta_zh|en.mp3`)이 함께 바뀝니다.
- 글로벌 문구 뱅크·규칙은 `src/langs.py` · `src/langs_banks.py` 를 단일 원천으로 `python3 -m src.export_web_i18n` 이 `docs/i18n-data.js` 로 내보내 Python과 웹이 같은 문구를 씁니다.
- AI로 생성하기(Gemini/OpenAI)의 프롬프트도 선택한 언어(중국어/영어)에 맞춰 바뀌고, 등급·근거는 항상 규칙 엔진 결과로 확정합니다.
- 롱폼 스튜디오(`longform.html`)는 한국어(12띠) 버전 전용입니다.

### 🇨🇳 중국 버전 (`zh`, 十二生肖 · 简体中文)

| 항목 | 내용 |
|---|---|
| 타이틀 | `今日生肖运势` |
| 날짜 배지 | `12月20日 星期日 · 戊辰日(龙日)` |
| 등급 · 범례 | `大吉` · `平稳` · `注意` / `大吉(合·本命)  平稳(平·破)  注意(冲·刑·害)` |
| 하단 CTA 배너 | `找到你的生肖双击接福 ♥` |
| 안내문 | `每日生肖运势 · 出生年份以立春为界 · 仅供娱乐参考` |
| 운세 근거 | 같은 60갑자 일진 × 十二生肖 전통 상성(本命日·六合·三合·相冲·相刑·相害·相破·平) |
| 나레이션 | `edge-tts` `zh-CN-XiaoxiaoNeural` (+8%) · 고정 CTA `assets/narration_cta_zh.mp3` |
| 유튜브 쇼츠 복붙 양식 | 제목 `12月20日 星期日 今日生肖运势 | 十二生肖 #今日运势 #十二生肖` · 해시태그 `#今日运势 #十二生肖 #每日运势 #接好运 #Shorts` · 중국어 설명·고정 댓글 |

### 🇺🇸 미국 버전 (`en`, 12별자리 · English — Western Zodiac)

| 항목 | 내용 |
|---|---|
| 타이틀 | `TODAY'S ZODIAC` |
| 날짜 배지 | `Dec 20 · Sun · Fire & Earth Vibe` (요일 지배 행성 원소 + 일진 천간 오행에서 뽑은 데일리 테마) |
| 등급 · 범례 | `Great` · `Steady` · `Careful` / `Great (Lucky)  Steady (Balanced)  Careful (Mindful)` |
| 하단 CTA 배너 | `Double-tap your sign for good luck ♥` |
| 안내문 | `Daily Astrology & Zodiac Guide · For Entertainment` |
| 12별자리 | `Aries`(Mar 21 – Apr 19) ~ `Pisces`(Feb 19 – Mar 20) — 카드에 출생연도 대신 별자리 기간 표시 |
| 아이콘 | 양·황소·쌍둥이·게·사자·처녀·천칭·전갈·사수·염소·물병·물고기 벡터 아이콘(`src/icons.py` Pillow · `docs/index.html` Canvas 같은 좌표/색) |
| 운세 근거 | 그날의 일진 천간 오행을 4원소로 변환한 **day 원소** + 요일 지배 행성 원소(일=Fire/태양 … 토=Earth/토성) 기준 `trine`(같은 원소 ○) · `boost`(지배 원소 ○) · `flow`(상생 원소 △) · `clash`(상극 원소 !) · `neutral`(△) |
| 나레이션 | `edge-tts` `en-US-JennyNeural` (+5%) · 고정 CTA `assets/narration_cta_en.mp3` |
| 유튜브 쇼츠 복붙 양식 | 제목 `Dec 20 · Sun · Today's Zodiac Horoscope | Aries~Pisces #zodiac #horoscope #shorts` · 해시태그 `#zodiac #horoscope #astrology #dailyhoroscope #Shorts` · 영어 설명·고정 댓글 |

> 글로벌 버전의 복붙 양식은 **유튜브 쇼츠 전용**으로만 구성하며, 다른 플랫폼용 문구·해시태그는 넣지 않습니다.

### Python CLI 사용법

```bash
# 중국어(十二生肖) 2026-12-20 샘플 → outputs/2026-12-20-zh/{shorts.mp4, preview.png, metadata.txt}
python3 main.py generate --date 2026-12-20 --lang zh --auto
python3 main.py verify   --date 2026-12-20 --lang zh

# 미국(12별자리) 2026-12-20 샘플 → outputs/2026-12-20-en/{shorts.mp4, preview.png, metadata.txt}
python3 main.py generate --date 2026-12-20 --lang en --auto
python3 main.py verify   --date 2026-12-20 --lang en

# 미리보기만 / 규칙 기반(로컬) 생성 / 언어별 해설 음성 미리 배포
python3 main.py preview --date 2026-12-20 --lang zh --auto
python3 main.py generate --date 2026-12-20 --lang en --auto --provider local
python3 main.py narrate  --date 2026-12-20 --lang zh --days 1
```

- `--lang ko`(기본)는 기존과 100% 동일하게 `outputs/YYYY-MM-DD/`, `data/fortunes_YYYY-MM-DD.json`, `docs/assets/daily/YYYY-MM-DD.mp3` 를 씁니다.
- `--lang zh|en` 은 `outputs/YYYY-MM-DD-zh|en/`, `data/fortunes_YYYY-MM-DD_zh|en.json`, `docs/assets/daily/zh|en/YYYY-MM-DD.mp3`(+`.json`, `index.json`)을 씁니다.
- Gemini 프롬프트(`--provider gemini|auto`)도 중국어(简体中文)/영어(English) 지시문으로 바뀌며, 실패·키 없음 시 규칙 기반 내장 생성기로 폴백합니다.
- `--auto` 로 만든 zh/en 해설 음성은 `docs/assets/daily/zh|en/2026-12-20.mp3` 로도 자동 배포되어 웹 스튜디오에서 키 없이 재생됩니다.

---

## 🎨 일진 오행 5색 테마 · 오늘의 한 줄 팁 · 나레이션 대본

### 1) 오행 5색 테마 (`theme_mode`)

```bash
python3 main.py generate --date 2026-12-19                    # 화(火) 정묘일 → 단청 홍색 자동
python3 main.py generate --date 2026-12-20                    # 토(土) 무진일 → 황금·황토 자동
python3 main.py generate --date 2026-12-22 --theme-mode water  # 테마 수동 고정 (수(水) 청자)
python3 main.py preview  --date 2026-12-21 --theme-mode metal  # 미리보기만
```

| 오행 | 천간 | 팔레트(위→아래) | 포인트 |
|---|---|---|---|
| 목(木) | 갑·을 | `#0F4C3A` → `#155C47` → `#1E7A5E` → `#C4E3D5` | 청록·비취 한옥 톤 |
| 화(火) | 병·정 | `#A8241E` → `#C03024` → `#D9462F` → `#F8C7A5` | 단청 홍색(기존 레퍼런스) |
| 토(土) | 무·기 | `#7E4E12` → `#96601A` → `#C48324` → `#F7E1B4` | 황금·황토 |
| 금(金) | 경·신 | `#252E3D` → `#2F3B4F` → `#45536B` → `#D5DEEA` | 먹색·은빛 + 금테 |
| 수(水) | 임·계 | `#13264B` → `#19325F` → `#244880` → `#C5D8EF` | 깊은 남색·청자 |

- 배경 그라데이션만 바뀌면 하단 안내문·범례 대비가 무너지므로, 팔레트마다 **금색·금테·제목 남색/금테·날짜 배지·카드 그림자/금테·배너·구름·복주머니·안내문 글자색**을 함께 정의합니다(`src/theme.py` `ELEMENT_THEMES`). 12띠 카드는 모든 테마에서 크림색(`#FFF6E4`) 그대로, 표정 배지(초록 대길·주황 무난·빨강 조심)도 공통입니다.
- 해석 순서: `--theme-mode` > `theme.json theme_mode` > `auto_element`. `custom`이면 `theme.json colors`를 그대로 씁니다.
- **오행 5종 배경 무늬 + 천간 음양**: 위 팔레트에 더해 배경 무늬가 오행별로 바뀝니다(목 대나무·잎사귀 / 화 창살·등불 / 토 기와지붕·산수 능선 / 금 보름달·구름 / 수 물결·별빛). 같은 오행이 이틀 연속일 때(무진=양토 → 기사=음토)도 구분되도록 천간 음양으로 양간=밝은 톤·여유 있는 간격·햇살 광휘, 음간=깊은 톤·촘촘한 간격·가장자리 비네트를 적용합니다(`theme.py apply_polarity_tone`, `resolved_polarity`).
- 로그/출력에 `배경 테마 : 토(土) · 음(陰) — 황금·황토 톤 깊고 묵직한 톤`처럼 적용 내역이 표시됩니다.

### 2) 오늘의 한 줄 팁 · 나레이션 대본

- `src/fortune_generator.py`가 **규칙 기반**으로 그날의 팁·대본을 만들고(오행 × 계절 문구 뱅크, 실천 조언 뱅크), `--auto --provider gemini`면 Gemini가 `daily_tip`·`narration_script`를 함께 작성합니다(LLM 대본이 130자를 넘으면 규칙 기반 문장으로 정리해 초반이 늘어지지 않게 함).
- `data/fortunes_YYYY-MM-DD.json`에 `daily_tip`·`narration_script`가 저장됩니다(예전 JSON·CSV처럼 없으면 일진·상성으로 자동 생성해 붙임).
- `outputs/YYYY-MM-DD/metadata.txt`에 `[오늘의 나레이션 대본]` 섹션이 추가됩니다.

### 3) 나레이션 — 자동 일진 해설 + 내 목소리 + 기본 멘트

```bash
pip install edge-tts          # 키 없이 쓰는 한국어 신경망 TTS
python3 main.py generate --date 2026-12-19                     # 자동 일진 해설 포함
python3 main.py generate --date 2026-12-19 --no-daily-narration # 해설 없이 CTA만
python3 main.py generate --date 2026-12-19 --voice ko-KR-InJoonNeural --tts-rate "+8%"
python3 main.py narrate --date 2026-12-18 --days 5             # 웹용 음성 5일치 미리 생성·배포
```

- `outputs/YYYY-MM-DD/narration_daily.mp3` + `narration_daily.json`(대본·목소리·길이·지문) 생성, 대본·목소리·속도가 같으면 캐시 재사용(`--force-tts`로 강제 재생성).
- 배치: 오늘의 해설 **0.30초~(약 17초)** → 12띠 카드 3~4장 구간까지 이어지고, 아웃트로 CTA는 `영상 끝 - 0.5초`에 끝나게 배치(서로 겹치면 CTA를 뒤로 밀어 겹침 제거).
- Gemini TTS(`gemini-2.5-flash-preview-tts`)도 지원: `--tts-provider gemini`(edge 실패 시 자동 폴백).

## 📁 폴더 구조

```
fortune-shorts/
├── main.py                    # CLI 진입점 (preview / generate / play / upload / verify)
├── requirements.txt
├── config/
│   └── theme.json             # 색상·타이밍·안전 영역·폰트·문구·오디오 설정
├── data/
│   ├── fortunes_2026-12-18.json   # 레퍼런스 이미지 그대로의 샘플 (금요일)
│   ├── fortunes_sample.csv        # 같은 내용의 CSV 샘플 (로더 검증용)
│   └── fortunes_2026-12-19.json   # --auto 로 생성된 예시 (정묘일 · 토끼의 날)
├── docs/
│   ├── index.html             # 웹 스튜디오 (GitHub Pages /docs) — 쇼츠 스튜디오
│   ├── longform.html          # 롱폼 스튜디오 (3단계 단순 UI · 16:9 HD · 8장(약 10분) 대본 · 움직이는 오행 배경 · 영상 클립 → MP4)
│   ├── longform-core.js       # 롱폼 공유 코어 (일진·상성·개운 포인트·8장 대본·2D 애니메이션 프롬프트·유튜브 메타 빌더)
│   ├── vendor/mp4-muxer.min.js # mp4-muxer 5.1.3 로컬 번들 (고속 MP4 생성용 — 외부 CDN 장애 없음)
│   └── assets/                # GitHub Pages에서 서빙하는 BGM·나레이션 (assets/와 동일 파일)
│       ├── bgm_calm.mp3
│       └── narration_cta.mp3
├── assets/
│   ├── bgm_calm.mp3           # 기본 잔잔한 배경음악 (30초, 96kbps MP3, 약 360KB)
│   └── narration_cta.mp3      # 아웃트로 고정 CTA 나레이션 ("두 번 톡톡 누르고, 무료 사주는 고정 댓글 운명당에서 받아 보세요!", 5.16초)
├── outputs/
│   ├── 2026-12-18/{preview.png, shorts.mp4, metadata.txt}   # 실제 실행 산출물 (mp4는 .gitignore)
│   └── 2026-12-19/...
├── src/
│   ├── ganji.py               # 60갑자 일진 + 12띠 전통 상성 판정 + 쉬운 설명
│   ├── models.py              # 데이터 모델, 날짜 파싱(‘12월 18일 금요일’ 등)
│   ├── loader.py              # JSON/CSV 로드·스키마 검증, FortuneSource 추상화
│   ├── generator.py           # TemplateFortuneSource(오프라인) · LLMFortuneSource(Gemini/OpenAI)
│   ├── theme.py               # theme.json 로드/기본값 병합
│   ├── icons.py               # 12띠 동물 얼굴 아이콘 (Pillow 도형)
│   ├── renderer.py            # 배경·장식·카드·인트로/아웃트로·프레임 시퀀스
│   ├── metadata.py            # ‘운세복주머니’ 3단 양식(제목/설명/고정 댓글/해시태그) 생성 → metadata.txt
│   ├── video_builder.py       # ffmpeg 호출, 오디오 필터(BGM/SFX/무음), ffprobe 검증
│   ├── player.py              # OS 기본 플레이어 / --player-cmd 자동 재생
│   ├── uploader.py            # YouTube Data API v3 업로드
│   └── errors.py              # 명확한 오류 메시지용 예외들
└── outputs/_debug/            # (개발용, .gitignore)
```

---

## 🚀 빠른 시작 (Python CLI)

### 1) 요구 사항 설치

```bash
# Python 3.10+ , FFmpeg(libx264 + aac 포함), 한글 폰트 필요
pip install -r requirements.txt
# FFmpeg: Windows `winget install Gyan.FFmpeg` / macOS `brew install ffmpeg` / Linux `sudo apt-get install ffmpeg`
# 한글 폰트(Linux): sudo apt-get install fonts-noto-cjk
ffmpeg -version   # 설치 확인 (ffprobe 포함)
```

한글 폰트 경로는 자동 탐색합니다(Windows 맑은 고딕, macOS Apple SD Gothic Neo, Linux Noto Sans CJK KR 등).
직접 지정하려면 `config/theme.json`의 `fonts.regular`/`fonts.bold`, 환경변수 `FORTUNE_FONT_PATH`/`FORTUNE_FONT_BOLD_PATH`, 또는 `--font`/`--font-bold` 옵션을 사용하세요.
폰트를 못 찾으면 확인한 경로 목록과 해결 방법을 담은 `FontNotFoundError`가 출력됩니다.

### 2) 명령어

```bash
# 정지 표 미리보기 1장 (outputs/2026-12-18/preview.png)
python3 main.py preview  --date 2026-12-18

# 영상 + 메타데이터 생성 (outputs/2026-12-18/{preview.png, shorts.mp4, metadata.txt})
# 기본으로 assets/bgm_calm.mp3 잔잔한 BGM이 낮은 볼륨(0.14)으로 깔립니다
python3 main.py generate --date 2026-12-18

# 기본 BGM·나레이션 끄기 / 다른 BGM·나레이션·효과음 지정
python3 main.py generate --date 2026-12-18 --no-bgm
python3 main.py generate --date 2026-12-18 --no-narration
python3 main.py generate --date 2026-12-18 --bgm assets/my_bgm.mp3 --narration assets/my_voice.mp3 --sfx assets/pop.wav
python3 main.py generate --date 2026-12-18 --narration-delay 2.0     # 나레이션을 지정한 1회만 배치(초) — 기본은 0.3초 + 아웃트로 2회
python3 main.py generate --date 2026-12-18 --narration-delay auto    # 나레이션 1회를 영상 끝 0.5초 전에 끝나게 뒤쪽(아웃트로)에만 배치

# 데이터가 없어도 오늘 일진·상성으로 자동 생성 → 렌더링 → MP4 한 번에
python3 main.py generate --date 2026-12-19 --auto

# 생성 직후 자동 재생 / 플레이어 지정
python3 main.py generate --date 2026-12-18 --play --player-cmd "mpv --fs {file}"

# 기존 영상 재생 / ffprobe 검증
python3 main.py play   --date 2026-12-18
python3 main.py verify --date 2026-12-18

# YouTube 업로드 (기본 비활성, --upload/flags 필요)
python3 main.py upload --date 2026-12-18 --privacy unlisted \
  --client-secrets config/client_secrets.json --token config/token.json
```

`--date`는 `2026-12-18`, `2026년 12월 18일`, `12월 18일 금요일`(연도 생략 시 올해) 형식을 지원하고, 생략하면 오늘 날짜입니다.

### 3) 자동 생성 (`--auto` / `--provider`)

```bash
python3 main.py generate --date 2026-12-19 --auto                # 키 있으면 LLM, 없으면 내장 생성기
python3 main.py generate --date 2026-12-19 --auto --provider local
GEMINI_API_KEY=... python3 main.py generate --date 2026-12-19 --auto --provider gemini
OPENAI_API_KEY=... python3 main.py generate --date 2026-12-19 --auto --provider openai --model gpt-4o-mini
```

- 생성 결과는 `data/fortunes_YYYY-MM-DD.json`에 저장되며(`--no-save`로 끄기), `day_ganji`와 각 띠의 `basis`·`relation`·`basis_summary`가 기록됩니다.
- LLM은 프롬프트에 **오늘의 일진 + 12띠별 상성 판정·쉬운 설명**을 함께 받아 문구만 작성하고, 등급(`icon`)·근거(`basis`)·출생연도는 전통 상성 엔진 결과로 확정합니다. API 호출 실패 시 내장 생성기로 자동 폴백합니다.
- 추가 패키지 없이 `urllib.request`만으로 Gemini/OpenAI REST API를 호출합니다.
- 기본 Gemini 모델은 `gemini-3.8-flash`입니다(`gemini-2.0-flash`는 API에서 종료되어 404). `--model` 또는 `GEMINI_MODEL` 환경변수로 바꿀 수 있고, HTTP 429·5xx(`UNAVAILABLE`/high demand)·연결 실패 같은 일시 오류는 1.5초·3초 간격으로 최대 3회까지 자동 재시도한 뒤 폴백합니다.

---

## ☯ 60갑자 일진 & 12띠 전통 상성 (근거 엔진)

`src/ganji.py`(Python) 와 `docs/index.html`(JS) 에 동일 로직이 들어 있습니다.

### 일진 계산

```
기준일: 2000-01-01 = 무오(戊午) = index 54 (0 = 갑자)
delta_days = (target_date - 2000-01-01).days
idx = (54 + delta_days) % 60
천간 = [갑 을 병 정 무 기 경 신 임 계][idx % 10]
지지 = [자 축 인 묘 진 사 오 미 신 유 술 해][idx % 12]
```

예) **2026-12-18 → index 2 = 병인(丙寅)일 · 호랑이의 날**, **2026-12-19 → index 3 = 정묘(丁卯)일 · 토끼의 날**

### 상성 판정 (우선순위: 본명일 > 육합 > 삼합 > 상충 > 형 > 해 > 파 > 평)

| 관계 | 지지 조합 | 등급 | 쉬운 설명 |
|---|---|---|---|
| 본명일 (내 띠 날) | 오늘 지지 == 내 띠 지지 | ○ 대길 | 오늘의 일진이 내 띠와 같아 기운과 존재감이 살아나는 날 |
| 육합 | 자축·인해·묘술·진유·사신·오미 | ○ 대길 | 오늘의 기운과 단짝처럼 잘 맞아 귀인·협력이 따르는 날 |
| 삼합 | 신자진·해묘미·인오술·사유축 | ○ 대길 | 세 기운이 한 방향으로 모여 추진력과 성취가 잘 붙는 날 |
| 상충 | 자오·축미·인신·묘유·진술·사해 | ! 조심 | 정반대 기운이 부딪히는 날이라 말실수·이동·성급한 결정을 피할 날 |
| 형(刑) | 자묘, 인사·인신·사신(삼형), 축술·축미·술미(삼형) | ! 조심 | 기운이 다소 엇갈려 사소한 오해나 컨디션·약속을 한 번 더 살필 날 |
| 해(害) | 자미·축오·인사·묘진·신해·유술 | ! 조심 | 위와 같은 쉬운 설명 |
| 파(破) | 자유·축진·인해·묘오·사술·미신 | △ 무난 | 기운이 살짝 어긋나 일정·지출을 여유 있게 조정하면 좋은 날 |
| 평(平) | 그 외 | △ 무난 | 크게 부딪히지 않아 하던 일을 차분히 정리하기 좋은 무난한 날 |

> 참고: 레퍼런스 이미지의 **2026-12-18 샘플 문구는 이미지 그대로 유지**합니다. (그날 일진이 병인일=호랑이의 날이라 참고 이미지의 "호랑이띠: 내 띠 날, 힘이 나요"와도 맞아떨어집니다.) `--auto` 와 웹의 ‘🎲 오늘 운세 자동 채우기’만 일진·상성 계산 결과로 생성합니다.

---

## 📄 데이터 형식

### JSON (`data/fortunes_YYYY-MM-DD.json`)

```json
{
  "date": "2026-12-18",
  "date_label": "12월 18일 금요일",
  "day_ganji": { "index": 2, "name": "병인", "hanja": "丙寅", "day_label": "병인(丙寅)일",
                 "animal": "호랑이", "animal_label": "호랑이의 날",
                 "full_label": "병인(丙寅)일 · 호랑이의 날" },
  "fortunes": [
    { "zodiac": "쥐띠", "years": [1948, 1960, 1972, 1984, 1996],
      "text": "한 주 마무리가 편해요\n밀린 연락 해 봐요", "icon": "○",
      "basis": "인자 평", "relation": "평" }
  ]
}
```

- `zodiac`: 쥐띠·소띠·호랑이띠·토끼띠·용띠·뱀띠·말띠·양띠·원숭이띠·닭띠·개띠·돼지띠 (정확히 12개, 중복/누락 불가)
- `years`: 출생연도 목록. `출생연도 % 12` 가 해당 띠와 맞는지도 검증합니다 (입춘 이후 출생 기준).
- `text`: 1~2줄. 줄 구분은 `\n`, ` / `, `|` 모두 허용. 한 줄 24자 이하.
- `icon`: `○`(길) / `△`(보통) / `!`(주의) 만 허용.
- `basis`, `relation`, `basis_summary`, `day_ganji`, `source`는 선택 메타(없으면 날짜로 일진만 자동 계산; `source`는 생성 원천 기록 예: `gemini LLM 생성 (2026-12-20)`).

### CSV (`data/fortunes_sample.csv`)

```csv
date,zodiac,years,text,icon
2026-12-18,쥐띠,1948|1960|1972|1984|1996,한 주 마무리가 편해요 / 밀린 연락 해 봐요,○
2026-12-18,호랑이띠,1950|1962|1974|1986|1998,"내 띠 날, 힘이 나요 / 하고 싶던 일 해 봐요",○
```

- 헤더 별칭 허용: `date/날짜`, `zodiac/띠`, `years/출생연도`, `text/운세`, `icon/아이콘`
- `years` 구분자 `|`, `;`, `,`, 공백. 2자리(`48`)는 1900년대로 해석.
- 문구에 쉼표가 있으면 큰따옴표로 감싸세요. 한 CSV에 여러 날짜를 넣고 `--data`로 지정하면 `--date`에 맞는 날짜만 사용합니다.

### 새 데이터 원천 추가 (`FortuneSource`)

```python
from src.loader import FortuneSource
from src.models import FortuneDay

class APIFortuneSource(FortuneSource):
    def get_day(self, target: date) -> FortuneDay: ...
    def describe(self) -> str: ...
```

---

## ⚙️ 테마 (`config/theme.json`) 주요 설정

| 키 | 설명 |
|---|---|
| `resolution`, `fps` | `1080×1920`, `30` |
| `theme_mode` | `auto_element`(기본 — 그날 일진 천간 오행으로 5색 테마 자동) / `wood`·`fire`·`earth`·`metal`·`water`(수동 고정) / `custom`(아래 `colors` 그대로) |
| `timing` | `intro_duration` 4.5 / `per_zodiac_duration` 4.0 / `outro_duration` 4.0 / `highlight_up_sec` 0.22 / `highlight_down_sec` 0.28 / `crossfade_sec` 0.30 → 총 **56.5초** (구버전 `intro_sec`·`row_sec`·`outro_sec` 키도 호환 유지) |
| `safe_area` | `enabled`(기본 true), `right_pct`: 18, `bottom_pct`: 28 — 끄면 카드·글자가 전체 화면에 맞게 커짐 |
| `fonts` | `regular`, `bold`, `synthetic_bold`, `candidates_regular`, `candidates_bold` |
| `colors` | 배경 그라데이션 `bg_stops`, 금색, 제목 남색/금테, 배지, 카드, 배너, 아이콘 색 등 |
| `content` | 제목, 배지 형식, `years_format`(short=`48·60…`/full), 참여 유도 문구·강조 부분, 안내 문구, 인트로(`intro_title`·`intro_tip_title`)/아웃트로 문구 |
| `show_status_icon` | 카드 오른쪽 입체 알약 등급 배지(`대길` 초록·웃는 표정 / `무난` 주황·금·미소 / `조심` 빨강·땀방울) 표시 여부와 하단 범례 표시 (기본 true, `--no-status-icon` 또는 웹 토글) |
| `show_ganji_in_canvas` | 상단 날짜 배지에 오늘 일진 표시 여부 (기본 true). true면 날짜 배지에 `· 병인일(호랑이 날)`이 붙고, false면 배지가 날짜만(`• 12월 18일 금요일 •`)으로 돌아갑니다. 하단 붉은 참여 유도 배너는 설정과 관계없이 항상 고정입니다. |
| `content.date_badge_format` / `date_badge_format_plain` | 배지 문구 형식. 기본 `{date_label} · {ganji_label}` / `{date_label}` (`ganji_label` 예: `병인일(호랑이 날)`, 양끝 다이아 장식은 배지가 직접 그립니다) |
| `colors.hl_*` | (예전 하이라이트 상성 배너용 색상 키 — 지금은 하단 배너를 고정하므로 사용하지 않음) |
| `background_image` | 배경 템플릿 이미지 경로 (`--template-image` 우선). **글자·카드가 없는 빈 배경**을 권장 — 9:16에 꽉 차게 잘라 배경으로만 쓰고 그 위에 날짜 배지·제목·카드·하단 배너를 다시 그립니다. 글자가 들어 있는 완성 레퍼런스 이미지를 넣으면 내용이 겹쳐 보입니다. |
| `hashtags` | 테마 정보용 해시태그 (YouTube 메타데이터는 ‘운세복주머니’ 고정 3단 양식을 사용) |
| `audio` | `bgm` 기본 `assets/bgm_calm.mp3`, `bgm_volume` 0.14, `bgm_fade_in_sec` 0.4, `bgm_fade_out_sec` 1.2, `sfx`, `sfx_volume` 0.55, `narration_path` 기본 `assets/narration_cta.mp3`, `narration_volume` 1.0, `narration_delay_sec` `0.3`(1회차 시작 초, `"auto"`면 영상 끝 `narration_end_margin_sec` 0.5초 전에 끝나게 뒤쪽 배치), `narration_repeat_outro` true(1회차 뒤 아웃트로 구간에 2회차 나레이션 추가), `narration_delays`(숫자/`"auto"` 배열로 시각 직접 지정, 예: `[0.3, 50.95]`), `narration_end_margin_sec` 0.5 |

### 오디오 믹싱

```bash
python3 main.py generate --date 2026-12-18                      # 기본: 잔잔한 BGM + 나레이션
python3 main.py generate --date 2026-12-18 --no-bgm             # BGM 끄기
python3 main.py generate --date 2026-12-18 --no-narration       # 나레이션 끄기
python3 main.py generate --date 2026-12-18 --no-bgm --no-narration   # 무음
```

- BGM: 영상 길이(55초)에 맞게 무한 루프(`-stream_loop -1`) → `volume=0.14` → 페이드인 0.4초 / 페이드아웃 1.2초 → `atrim`
- 나레이션: `ffprobe`로 실제 길이(3.55초)를 읽어 기본으로 **2회** 배치한다. 1회차 `narration_delay_sec`(기본 `0.3`초 → 0.30~3.85초, 인트로 직후), 2회차 `narration_repeat_outro: true`면 `total_duration - narration_duration - 0.5`(55초 영상 → 50.95초 시작~54.50초 종료, 아웃트로 구간, 영상 끝 0.5초 전에 안전하게 끝남). 여러 시각은 `asplit` + `adelay`로 각각 지연 배치 후 `amix normalize=0`으로 합치며, `volume=1.0`이라 BGM(약 -33dB)에 묻히지 않고(약 -22dB, 최대 -6dB) 또렷하다. 페이드아웃은 BGM에만 적용해 나레이션 끝말이 잘리지 않는다. `narration_delays: [숫자, ...]`로 시각 목록을 직접 지정하거나, `--narration-delay`로 한 시각에만(또는 `auto`로 아웃트로 1회만) 배치할 수 있다.
- SFX: 각 띠 하이라이트 시작 시점(3.0s, 7.0s, … 47.0s)에 `adelay` + `amix`
- 모두 없으면 `anullsrc` 무음 AAC 트랙을 넣어 유튜브 쇼츠 호환성 유지 (`-c:a aac -b:a 128k`)

---

## 📤 YouTube 업로드 준비

1. [Google Cloud Console](https://console.cloud.google.com) → 새 프로젝트 → **YouTube Data API v3** 사용 설정
2. **OAuth 동의 화면**: 외부(External) + 테스트 사용자에 업로드할 채널의 Gmail 등록
3. **사용자 인증 정보 → OAuth 클라이언트 ID 만들기 → 데스크톱 앱** → JSON 다운로드 → `config/client_secrets.json` (또는 `--client-secrets` / `YOUTUBE_CLIENT_SECRETS`)
4. 첫 업로드 시 브라우저 로그인 → `config/token.json` 자동 저장 (`--token` / `YOUTUBE_TOKEN_PATH`)
5. `google-api-python-client`·`google-auth-oauthlib` 미설치이거나 인증 파일이 없으면 설치/준비 방법을 담은 `UploadError`가 출력됩니다.
6. 기본 공개 범위는 `unlisted`이며 `--privacy public|unlisted|private`로 바꿀 수 있습니다. 업로드 할당량은 하루 약 6회입니다.

> `config/client_secrets.json`, `config/token.json` 은 `.gitignore`에 포함되어 있습니다. 절대 커밋/공유하지 마세요.

---

## 🌐 웹 스튜디오 (`docs/index.html`)

<https://hancum12.github.io/fortune-shorts/>

- **실시간 9:16 Canvas 미리보기** — Python과 같은 좌표·색·글꼴로 그립니다(1080×1920 내부 해상도, 화면 크기에 맞춰 반응형).
- **상단 날짜 배지에 오늘의 일진** — 캔버스 배지가 `• 12월 18일 금요일 · 병인일(호랑이 날) •`처럼 일진을 함께 보여 줍니다(길이에 맞춰 글자 크기 자동 조절). 편집 화면 상단에도 `오늘의 일진: 병인(丙寅)일 · 호랑이의 날`이 있고, 접이식 **상성 기준 안내**에 8가지 상성의 쉬운 설명이 있습니다.
- **하단 배너 고정 + 애니메이션 + 표정 등급 배지·범례** — 56.5초 재생 중 특정 띠가 하이라이트되어도 하단 붉은 배너(`내 띠 찾으면 두 번 톡톡! 복 받아 가세요 ♥`)는 인트로·보드·아웃트로 영상 내내 고정으로 표시되며, 매 프레임(Python과 같은 `CTA_ANIM` 수식) 맥박(밝기·금테·광채) · 대각선 금빛 빛 스윕 · 왼쪽 ‘톡! 톡!’ 손가락/하트 버튼/파동 링 · 오른쪽 복주머니 까닥 흔들림이 살아 움직입니다(미리보기 캔버스에서도 약 30fps로 배너가 계속 움직임). 하단 순서는 **12띠 카드 → 등급 범례 → 붉은 배너 → 입춘 안내문**이고, 범례는 `[웃는표정] 대길(합·내 띠 날) / [미소표정] 무난(평·파) / [땀표정] 조심(충·형·해)`(알약 높이 44px, 21pt 굵은 글씨, 표정 얼굴 지름 30px)로 표시합니다. 각 카드 오른쪽에는 **입체 알약 등급 배지**를 그립니다 — 초록 `대길`(눈웃음 활짝) · 주황/금 `무난`(잔잔한 미소) · 빨강 `조심`(걱정 눈썹 + 땀방울). 표정 얼굴은 이모지 폰트 없이 노란 원·눈·입·볼·땀방울을 **벡터 도형으로 직접 그려** Linux Pillow와 웹 Canvas에서 동일하게 나오며, k=1.45에서 배지 폭 약 142px·높이 약 55px, 표정 지름 약 35px, 단어 27pt 굵은 흰색 글씨입니다. `🛡️ 안전 영역 · 테마` 설정의 **캔버스에 일진·상성 설명 표시** 체크박스(= `show_ganji_in_canvas`, 기본 켜짐)는 상단 배지의 일진 표시를, 옆의 **등급 배지 표시** 토글(= `show_status_icon`)은 카드 배지와 범례를 켜고 끕니다.
- **12띠 에디터** — 띠 이름 옆에 상성 뱃지(`삼합 · ○ 대길`), 근거 라벨(`근거: 인오술 삼합`), 그리고 **쉬운 한 줄 설명**(`💡 세 기운이 한 방향으로 모여 추진력과 성취가 잘 붙는 날`)이 표시됩니다. 출생연도·두 줄 문구·등급(`○/△/!`)을 바꾸면 즉시 미리보기에 반영됩니다.
- **🎲 오늘 운세 자동 채우기** — 선택한 날짜의 일진·상성을 계산해 등급·근거·두 줄 문구·출생연도를 새로 채웁니다. (기본은 내장 문구 뱅크, 아래 AI 설정에 Gemini/OpenAI 키를 넣으면 AI가 일진·상성을 근거로 문구를 작성하고 실패 시 내장 생성기로 폴백합니다.)
- **▶ 하이라이트 미리 재생 (55초)** — 인트로 3.0초 → 12띠 4.0초씩 하이라이트 → 아웃트로 4.0초를 실제 영상과 같은 타임라인으로 시뮬레이션(일시정지/정지/진행 바, 현재 띠·상성 표시).
- **내보내기** — `preview_YYYY-MM-DD.png`(1080×1920, 안내 오버레이 제외), `fortunes_YYYY-MM-DD.json`(Python 스키마와 동일, `day_ganji`·`basis`·`basis_summary` 포함), `theme.json`.
- **🎬 영상 만들기 (55초)** — 브라우저에서 바로 55초 쇼츠 영상을 만들어 `fortune_shorts_YYYY-MM-DD.{mp4|webm}`로 자동 다운로드합니다. 내보내기 바의 `형식` 선택은 **자동(고속 MP4)**(기본) / **호환 녹화(WebM)** 두 가지입니다.
  - **자동(고속 MP4) — 비실시간 WebCodecs 생성기(기본)** — 실시간 녹화 없이 한 번에 **진짜 H.264/AAC(또는 Opus) 30fps `.mp4`**를 만듭니다. `docs/vendor/mp4-muxer.min.js`(mp4-muxer 5.1.3, 로컬 번들)를 페이지에서 직접 로드합니다.
    - **오프라인 오디오 믹싱(`OfflineAudioContext`)** — `docs/assets/bgm_calm.mp3`(루프, gain 0.14, 0~1초 페이드인, 52.5~55.0초 페이드아웃)와 `narration_cta.mp3`(gain 1.0, 0.3초 1회 + `max(0, 55.0−길이−0.5)`초 2회)를 `OfflineAudioContext(2, ceil(55×48000), 48000)`에 배치해 `startRendering()`으로 55초 스테레오 48kHz `AudioBuffer`를 **약 0.2~0.3초 만에** 비실시간 렌더링합니다.
    - **비디오 인코딩(`VideoEncoder`)** — 1080×1920 @ 30fps H.264를 `avc1.4d002a` → `avc1.64002a` → `avc1.420028` → `avc1.42E01E` 순으로 `isConfigSupported` 탐색. 30fps 총 **1,650프레임**(`i = 0..1649`)을 돌며 `renderFrameTo(offscreenCanvas, i/30)` → `new VideoFrame(canvas, { timestamp: Math.round(i*1e6/30), duration: Math.round(1e6/30) })` → `videoEncoder.encode(frame, { keyFrame: i % 60 === 0 })`(2초마다 키프레임) → `frame.close()`. `encodeQueueSize > 6`이면 8ms 대기(백프레셔), 진행률 0→100%·남은 프레임·`⏹️ 생성 취소` 지원.
    - **오디오 인코딩(`AudioEncoder`)** — 렌더된 버퍼를 1024샘플(Opus는 960) 청크의 `AudioData`(`f32-planar`)로 감싸 AAC(`mp4a.40.2`, 48kHz 2ch 128kbps) → Opus(`opus`) 순으로 시도합니다. `isConfigSupported`가 true여도 실제로는 실패/무응답하는 플랫폼 인코더가 있어(예: Windows 원격 Chrome의 AAC가 `Encoding error` 또는 flush 무응답), 후보마다 **1.5초 안에 3프레임을 실제로 인코딩해 보는 스모크 테스트**를 통과한 코덱만 채택합니다. 55.0초를 넘는 마지막 패딩 프레임은 버려 컨테이너 길이를 정확히 55.00초로 맞춥니다.
    - **마무리** — `videoEncoder.flush()` → `audioEncoder.flush()` → `muxer.finalize()` → `new Blob([muxer.target.buffer], { type: 'video/mp4' })` → `fortune_shorts_YYYY-MM-DD.mp4` 자동 저장 + `⬇ 다시 저장` + `📤 파일 공유 (YouTube 등)` 버튼. 완료 문구에 `고속 MP4 · H.264/AAC|Opus · 1080×1920 · 30fps 1650프레임`을 표시합니다.
    - **장면 캔버스 캐싱 + 자가 복구** — 인트로/보드/아웃트로 장면을 1080×1920 오프스크린 캔버스에 1번만 그려 캐싱하고(프레임당 ~0.2ms), 매 프레임 캐시 `drawImage` + 하이라이트 카드 1개만 덮어 그립니다. Chrome이 장시간 인코딩(메모리 압박·유휴) 중 2D 캔버스 백킹 저장소를 회수해 장면 캔버스가 투명해지는 현상이 있어, `getSceneCanvas()`가 캐시를 돌려주기 전에 **1×1 픽셀 알파(약 0.08ms)로 빈 캔버스를 감지하면 구름 스프라이트 캐시까지 비우고 그 장면을 다시 그립니다**(`[영상] 장면 캔버스(board)가 비어 있어 다시 그립니다` 경고 로그).
  - **폴백 — 호환 녹화(WebM)** — `typeof VideoEncoder === 'undefined'`이거나 `isConfigSupported`가 전부 false인 환경, 또는 형식을 `호환 녹화(WebM)`로 고른 경우에만 기존 실시간 `MediaRecorder` 경로를 탑니다: 안전영역 가이드가 없는 전용 오프스크린 1080×1920 캔버스를 30fps(`setInterval(…, 33)` + rAF 보조, 30fps 타임라인 양자화)로 55.0초 렌더링하고, Web Audio로 BGM·나레이션을 MediaRecorder 스트림에 실시간 믹싱합니다(`AudioContext`가 `suspended`면 `resume()` 호출). `recorder.start(1000)` 1초 timeslice, 조기 종료 감지·호환 렌더(직접 그리기) 폴백이 들어 있습니다(상태 문구 `WebM 폴백 (고속 MP4 미지원)` / `WebM 호환 녹화`).
  - 녹화/생성 중에는 **⏹️ 생성 취소**·**⏹️ 녹화 취소** 버튼·진행률을 표시하고 가능한 기기에서는 `navigator.wakeLock.request('screen')`으로 화면 꺼짐을 막습니다. 완료 후 자동 저장 + `⬇ 다시 저장` 링크 + **`📤 파일 공유 (YouTube 등)`** 버튼(`navigator.canShare({files})` 지원 시 공유 시트로 안드로이드 YouTube 앱에 바로 전달, 미지원 시 안내 토스트)·토스트를 보여 줍니다.
- **🧧 유튜브 3단 복붙 양식** — ‘운세복주머니’ 채널 고정 양식. 날짜(`{M}월 {D}일 {요일}`)에 맞춰 자동 생성하며, 버튼 하나로 해당 항목만 복사됩니다(날짜를 바꾸면 아래 미리보기와 복사 내용이 바로 갱신).
  - **📌 제목 복사** — `{M}월 {D}일 {요일} 오늘의 띠별 운세 | 쥐띠~돼지띠 #오늘의운세 #띠별운세` (예: `12월 19일 토요일 오늘의 띠별 운세 | 쥐띠~돼지띠 #오늘의운세 #띠별운세`)
  - **📝 설명·해시태그 복사** — 3줄 블록: `{M}월 {D}일 {요일}, 운세복주머니에서 오늘의 띠별 운세를 전해 드립니다.` / `출생연도는 입춘 이후 기준이며, 기분 좋은 하루를 위한 가벼운 참고로 봐 주세요.` / `#오늘의운세 #띠별운세 #{M}월운세 #운세복주머니 #쇼츠 #매일운세`
  - **💬 고정 댓글 복사** — `오늘 내 띠 운세는 어떠셨나요? 댓글에 띠와 함께 "복 받아 갑니다!" 남겨주시면 기분 좋은 하루가 찾아올 거예요 🧧`
  - `buildMetadataText()`는 같은 내용을 Python `metadata.txt`와 같은 포맷(`[제목]` `[설명]` `[고정 댓글]` `[해시태그]` `[태그]`)으로 만듭니다.
- **안전 영역** — **기본값 꺼짐(9:16 전체 화면에 꽉 차게)**. 체크박스를 켜면 유튜브 쇼츠 UI에 가리지 않도록 우측/하단 비율을 비우고, 미리보기에 가림 영역 점선 가이드를 표시합니다(내보내기 PNG·영상에는 미포함).
- **테마 색상 · 배경 템플릿** — 주요 색상 컬러피커, 배경 이미지 업로드(브라우저 밖으로 나가지 않음).
- **AI 키 저장 안내** — API 키는 브라우저 `localStorage`에만 저장되며 별도 서버로 보내지 않습니다. 자동 채우기 시 입력한 공급자 API로만 직접 요청합니다.
- 모바일 390px 폭부터 PC(2단 레이아웃, 미리보기 고정)까지 반응형입니다.

## 🎬 스토리텔링 롱폼 스튜디오 (`docs/longform.html`)

<https://hancum12.github.io/fortune-shorts/longform.html>

얼굴 출연 없이 **장면 이미지·영상 클립 + 2줄 자막 + 목소리/나레이션 + BGM**으로 만드는 16:9 가로형(longform) 영상을 쇼츠 스튜디오와 원클릭으로 연동해 만듭니다. 모바일에서 한눈에 들어오는 **3단계 단순 UI**가 기본입니다.

- **상단 헤더 (최소)** — `← 쇼츠` 링크 · `🧧 롱폼 스튜디오` · 현재 날짜/일진 한 줄 배지(`📅 12월 19일 토요일 · 정묘(丁卯)일 · 화(火) 불`) · `🔑 Gemini 키` 작은 버튼.
- **1단계 · 날짜 & 대본** — 날짜 선택 + `적용` + 큰 **`✨ Gemini로 10분 대본 만들기`** 버튼. 오늘의 대길/조심 띠·개운 포인트(색·음식·숫자)는 **한 줄 요약칩**으로 두고, `개운 포인트 자세히 ▾`(`<details>`)를 펼치면 오늘의 일진·한 줄 팁(직접 수정)·조심/대길 띠 목록·개운 포인트 카드가 나옵니다(기본은 접힘).
- **2단계 · 장면별 꾸미기 (1장씩 집중 편집)** — **16:9 실시간 미리보기 캔버스** + 바로 아래 **챕터 번호 탭 `1장`~`8장`** + `▶ 전체 미리보기`. 선택한 **현재 1개 장면만** 편집 카드에 표시: 제목 · 2줄 자막 · 나레이션 대본(글자 수/예상 낭독 시간 7.8자/초) · **`🖼️ 이미지/영상 올리기`**(`accept="image/*,video/mp4,video/webm"`) · `기본 아트로` · **`🎤 녹음`**(녹음/끝/들어보기/삭제, 녹음 길이+0.6초로 영상 길이 자동 맞춤) · 영상 길이(초, 최대 240초) `⏱️ 대본에 맞추기`. 영문 **장면 프롬프트**와 `📋 프롬프트 복사`·`📋 자막 복사`는 `<details>` 안에 접어 두고, 유튜브 메타 미리보기도 `<details>`로 접힙니다.
- **3단계 · 영상 만들기 & 유튜브 복붙 (하단 고정 도크)** — 제일 큰 **`🎬 16:9 영상 만들기`** 버튼(진행률·남은 프레임·`⏹️ 생성 취소`·`⬇ 다시 저장`·`📤 공유`)과 그 아래 **`📋 대본·프롬프트 복사`** · **`📌 유튜브 제목·설명·댓글 복사`** 버튼. 데스크톱(≥720px)에서는 한 줄 컴팩트 도크로 배치됩니다.
- **쇼츠 스튜디오 원클릭 연동(기존과 100% 호환)** —
  - **`📜 롱폼 대본·프롬프트 복사`** — 현재 날짜·일진·오행·12띠 운세(조심/대길 띠)·한 줄 팁으로 8장 스토리텔링 대본과 2D 애니메이션 장면 프롬프트를 클립보드에 바로 복사합니다.
  - **`🎬 롱폼 스튜디오 열기 →`** — 현재 상태를 `localStorage`의 `fortune_longform_handoff_v1`(버전·날짜·savedAt·ganji·daily_tip·rows[12])에 그대로 저장하고 `./longform.html?date=YYYY-MM-DD`로 이동합니다. 롱폼 스튜디오 상단에 **`← 쇼츠`** 링크가 있고, 날짜가 같으면 핸드오프를 그대로 쓰며(`✓ 쇼츠 스튜디오에서 … 데이터를 가져왔어요`), 날짜를 바꾸면 60갑자 일진(`dayGanji`)과 기본 12띠 운세·오행을 자동 계산합니다.
- **8장(약 10분) 스토리텔링 대본** — `docs/longform-core.js`의 기본 템플릿이 장면당 450~750자, **8장 합계 4,200~4,800자**(예상 낭독 약 10.3~10.5분, 장면 길이 합 약 10분 18~30초)로 생성됩니다:
  1. **1장 · 오프닝 & 오늘의 일진·오행 총평** — 따뜻한 인사 + 오행 이야기 + 한 줄 팁 + 오늘의 안내.
  2. **2장 · 조심할 띠 ① (일상 실수·감정 다스리기)** — 조심 띠 앞 절반, 아침에 서두르다 겪는 작은 실수·오해·컨디션 에피소드, 답장은 한 박자 늦게·말끝에 미소.
  3. **3장 · 조심할 띠 ② (피싱·충동 소비·음식으로 달래기)** — 나머지 조심 띠, 낯선 문자·전화 링크 주의와 충동 결제 습관, 오늘의 개운 음식으로 마음 달래기.
  4. **4장 · 오늘의 개운 음식·색깔·행운 포인트** — 행운의 색·추천 음식·행운의 숫자·개운 아이템·피해야 할 말/행동·한 줄 정리.
  5. **5장 · 대길 띠 ① (용기·만남)** — 대길 띠 앞 절반, 먼저 연락·인사하는 작은 용기와 반가운 만남(귀인) 에피소드.
  6. **6장 · 대길 띠 ② (협업·성과)** — 나머지 대길 띠, 동료와 협력하고 작은 성과를 내는 장면, 고마운 한마디.
  7. **7장 · 무난한 띠들의 마음가짐** — 무난(△) 띠 전체 이름 + 남과 비교하지 않고 루틴을 지키는 차분한 하루.
  8. **8장 · 12띠 핵심 요약 & 따뜻한 마무리** — 열두 띠 한 줄씩 정리 + 대길/조심/무난 한눈에 정리 + 좋아요·구독·공유 인사.
  - 각 장면 프롬프트는 **사람이 등장**하고 오늘의 음식·조심할 상황·행운 요소(행운의 색·소품)를 담은 **2D 따뜻한 한국 애니메이션 스타일**이며 끝에 정확히 `2D warm Korean animated film style, expressive character storytelling, no text, no watermark, 16:9`가 붙습니다(예: 아침에 서두르는 직장인·의심스러운 문자를 보는 여성·오늘의 음식을 만드는 어머니·반가운 친구의 재회·회의실 협업·정리된 책상의 남성·온 가족과 12띠 인형).
  - 조심/대길/무난 띠가 없는 날(0개)에도 각 장의 대체 원고가 있어 항상 8장이 만들어집니다.
- **오행 5종 움직이는 배경** — 기본 16:9 아트 배경(목 대나무 숲·화 등불·토 황금 들판과 한옥·금 달빛 구름·수 달빛 호수)이 `t`(초)에 따라 살아 움직입니다: 화 등불 살랑임·촛불 일렁임·불티 빛망울 상승 / 목 대나무 잎·흩날리는 잎·빛망울 / 토 들판 물결·한옥 창문 불빛·황금 먼지 / 금 구름 흐름·바람결·별빛 / 수 물결·달빛 반사·별빛·갈대. 정지 미리보기에서도 약 15fps 유휴 애니메이션으로 은은하게 이어지고, MP4·전체 미리보기에서는 프레임 시각 `t`로 렌더됩니다.
- **이미지·영상 클립 업로드** — `🖼️ 이미지/영상 올리기`로 **이미지**는 16:9 커버 크롭 + Ken Burns, **짧은 `.mp4`/`.webm` 영상 클립**은 `<video>`로 읽어 장면 길이에 맞춰 루프 재생하며 미리보기·MP4 모두 `video.currentTime = chapterLocalTime % video.duration`으로 프레임을 그려 넣습니다. 브라우저가 영상을 읽지 못하거나 준비 전이면 첫 프레임 포스터 → 기본 아트 순서로 안전하게 폴백합니다(파일은 브라우저 밖으로 나가지 않음).
- **✨ Gemini로 8장 대본 다시 쓰기** — 쇼츠 스튜디오와 공유하는 `localStorage`(`fortuneShorts.ai.v1`)의 Gemini 키로 8장 전체(장당 500~650자, 합계 4,200~4,800자)의 일상 에피소드 대본·자막·2D 애니메이션 프롬프트를 다시 씁니다(장면 길이 자동 조정, 기본 모델 `gemini-3.8-flash`, 헤더 `🔑 Gemini 키` 또는 1단계 접이식 패널에서 저장).
- **16:9 롱폼 MP4 생성 엔진 (WebCodecs + OfflineAudioContext + mp4-muxer)** — **1280×720 (HD 16:9, 30fps)**. `VideoEncoder`(H.264) + `AudioEncoder`(AAC → Opus 스모크 테스트 폴백) + `OfflineAudioContext`(BGM `./assets/bgm_calm.mp3` 루프 + 장면별 녹음 음성 믹싱) + `docs/vendor/mp4-muxer.min.js`. 각 장면: 배경(아트·이미지·영상 클립) + Ken Burns(1.045→1.10배) + 좌상단 장면 배지 + 우상단 일진/띠 칩 + 하단 2줄 자막 + 진행 바, 경계 0.34초 크로스페이드. 영상 클립이 있는 장면은 인코딩 시 장면 로컬 시각의 프레임(`t % duration`)을 `seeked`까지 기다려 정확히 그립니다. 완료 시 **`fortune_longform_YYYY-MM-DD.mp4`** 자동 다운로드 + `⬇ 다시 저장` + `📤 공유`, `⏹️ 생성 취소`·진행률·남은 프레임 표시.
- 모바일(390px)~PC 반응형(980px 이상 2단: 미리보기 고정 + 편집 카드). 업로드한 이미지·영상·녹음은 브라우저 밖으로 나가지 않습니다.

### GitHub Pages 배포

GitHub 저장소 `main` 브랜치의 `/docs` 폴더를 그대로 서빙합니다. 별도 빌드 과정이 없습니다.

```bash
gh api -X POST repos/hancum12/fortune-shorts/pages \
  -f build_type=legacy -F "source[branch]=main" -F "source[path]=/docs"
```

---

## 🧪 실제 테스트 결과 (이 저장소에서 실행 검증)

```
$ python3 main.py preview --date 2026-12-18
미리보기 저장: /workspace/fortune-shorts/outputs/2026-12-18/preview.png
날짜: 12월 18일 금요일 (2026-12-18) / 데이터: fortunes_2026-12-18.json (2026-12-18)

$ python3 main.py generate --date 2026-12-18
영상 완성: outputs/2026-12-18/shorts.mp4 (55.00초, 1080x1920, h264/aac, yuv420p, 7.3MB)
=== 생성 완료 ===
날짜 : 12월 18일 금요일 (2026-12-18) / 일진 : 병인(丙寅)일 · 호랑이의 날

$ python3 main.py verify --date 2026-12-18
해상도 : 1080x1920
비디오 : h264 (yuv420p)
오디오 : aac (44100Hz)
길이   : 55.00초
판정   : PASS (1080x1920, h264/aac, 45~65초)

$ python3 main.py generate --date 2026-12-19 --auto     # 일진·상성 기반 자동 생성
오늘의 일진: 정묘(丁卯)일 · 토끼의 날 | 쥐띠=!(형:자묘 형), 토끼띠=○(본명일), 양띠=○(삼합:해묘미 삼합), 닭띠=!(상충:묘유 상충), 개띠=○(육합:묘술 육합) …
영상 완성: outputs/2026-12-19/shorts.mp4 (55.00초, 1080x1920, h264/aac)
```

- 한글 폰트: `/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf` (굵은 폰트가 없어 합성 볼드 사용 — Windows/macOS는 기본 굵은 폰트 자동 사용)
- `preview.png` 육안 확인: 한글 깨짐 없음, 우측 18% / 하단 28% 안전 영역 비어 있음, 텍스트 겹침·잘림 없음
- BGM+SFX 믹싱 테스트(임시 톤 파일): `오디오=bgm+sfx` 정상 인코딩 (구 22초 구성)
- CSV 로드(`--data data/fortunes_sample.csv`)·‘12월 18일 금요일’ 날짜 파싱·검증 오류 메시지(중복/누락/아이콘/줄 수) 확인
- `--provider gemini` 키 없음 → 안내 오류, 가짜 키 → API 실패 후 내장 생성기 자동 폴백 확인
- **실제 Gemini API 생성 테스트(2026-12-20, `--auto --provider gemini`)**: 기본 모델 `gemini-3.8-flash`로 12/12띠 두 줄 문구 생성 성공 (`provider=gemini`, `LLM 문구 사용: 12/12`, 내장 문구 뱅크와 다른 새 문구), `data/fortunes_2026-12-20.json` 저장, `outputs/2026-12-20/{preview.png, shorts.mp4, metadata.txt}` 생성. `gemini-2.0-flash`는 API에서 종료(404)되어 기본 모델을 `gemini-3.8-flash`로 갱신, `thinkingConfig.thinkingBudget=0`·120초 타임아웃·일시 오류(429/5xx/타임아웃) 3회 재시도 적용
- **55초·나레이션 앞뒤 2회 검증(2026-12-18·2026-12-20·2026-12-19 재생성)**: `timing` 3.0 + 12×4.0 + 4.0 = **55.00초** 영상 모두 `verify` PASS(1080×1920, h264/aac, 45~65초). 로그 `나레이션: … ×2회: 0.30초에 시작 → 3.85초에 끝, 50.95초에 시작 → 54.50초에 끝`. `volumedetect` 결과(12-18·12-20 동일): 0.0~0.3초 평균 -56.1dB(인트로) / **0.30~3.85초 평균 -22.7dB·최대 -6.0dB** / 10~15초·25~30초 평균 -32~-33dB(BGM만) / **50.95~54.50초 평균 -22.1dB·최대 -6.1dB** / 54.50~55.00초 평균 -44.7dB(끝 구간)로 앞·뒤 양쪽 모두 나레이션 피크 확인, 끝말 잘림 없음. `--narration-delay auto`는 아웃트로 1회(50.95초 시작)만 배치 확인
- **하단 배너 고정·범례 위치 이동·확대 육안 검증(2026-12-18·2026-12-20)**: `preview.png`·하이라이트 프레임·영상 추출 프레임을 직접 확인 — 12띠 카드 아래·붉은 배너 위로 범례를 옮기고 알약 높이 44px·표정 얼굴 지름 30px·21pt 굵은 글씨로 키워 `[웃는표정] 대길(합·내 띠 날)  [미소표정] 무난(평·파)  [땀표정] 조심(충·형·해)`가 표시됨. 하이라이트 중에도 붉은 배너는 `내 띠 찾으면 두 번 눌러 복 받아 가세요 ♥` 그대로 고정되고, 마지막 카드의 금색 글로우까지 범례·배너·입춘 안내문과 겹침·잘림 없음
- 오디오 검증(기존 22초 구성, 참고): BGM 구간 평균 약 -35dB / 나레이션 구간 평균 약 -22dB로 묻히지 않음 확인. `--no-bgm` / `--no-narration` / `--no-bgm --no-narration`(무음) 동작 확인
- `--upload` 미설치 패키지/인증 파일 없음 → 설치·준비 안내 `UploadError` 확인

### 일진 5색 테마 · 한 줄 팁 · 나레이션 검증 (2026-12-19, 이 저장소)

- **Python 영상 2편 생성**: `2026-12-19`(정묘일 · **화(火)** 단청 홍색) / `2026-12-20`(무진일 · **토(土)** 황금·황토) → 둘 다 1080×1920 · h264/aac · **56.50초**(인트로 4.5 + 12×4.0 + 아웃트로 4.0) · 10.58MB / 10.43MB. 추출 프레임에서 배경 색감 차이(붉은 톤 vs 황금 톤)와 카드·배지·범례·배너·안내문 대비가 모두 선명함을 확인.
- **인트로 ‘오늘의 일진 & 한 줄 팁’**: 배지(날짜·일진) → `오늘의 일진` 제목 → `정묘일 · 토끼의 날` → `천간 오행 · 화(火) 불 기운` 칩 → 크림색 팁 카드(`오늘의 한 줄 팁` 리본 + 2~3줄 자동 줄바꿈) → `오늘 특히 좋은 띠` 4개(○ 대길) → 좋아요·구독 알약 → 12띠 미니 아이콘 줄 → 입춘 안내문. 아웃트로에도 같은 팁 카드가 한 번 더 표시됨.
- **`edge-tts` 일진 해설 합성**: `ko-KR-SunHiNeural` + `+12%` → 12-19 **17.11초** / 12-20 **16.56초**(대본 125~129자), `outputs/YYYY-MM-DD/narration_daily.mp3` + `narration_daily.json` 저장. PCM 측정(12-19): 0.6~3.6초 **RMS −19.3dB**(해설) / 6~10초 **−22.3dB**(해설 지속, 3번째 카드까지) / 19~22초 **−30.6dB**(BGM만) / 53~55초 **−22.5dB**(아웃트로 CTA) — 해설과 CTA가 겹치지 않고 끝말 잘림 없음.
- **웹 스튜디오 라이브 검증**(https://hancum12.github.io/fortune-shorts/ · Pages `built`): 날짜를 `2026-12-18`(화·붉은) → `12-19`(화) → `12-20`(토·황금) → `12-22`(금·은빛)으로 바꿀 때 배경·금테·제목·배지·배너 색이 즉시 전환되고 `화(火) 불` → `토(土) 흙` → `금(金) 쇠` 칩과 한 줄 팁·나레이션 대본·유튜브 메타 미리보기가 함께 갱신됨. 수동 테마 버튼 `수(水) 청자`로 고정도 확인(색상 입력도 함께 갱신).
- **웹 영상 만들기(자동 일진 해설 모드)**: `🎬 영상 만들기 (56.5초)` → 고속 MP4 1695프레임 완주. ffprobe: `h264 1080×1920 30fps 1695프레임 56.500s` + `opus 48kHz 스테레오 56.500s`, 12.4~12.9MB. 오디오: 해설 0.6~3.6초 **RMS −15.8/−16.8dB**(피크 −3.6) · 5~9초 −17.8/−19.0dB · 20초 이후 −30.6dB(BGM만) · 아웃트로 CTA −18.8/−19.5dB → **날짜별 일진 해설과 CTA가 실제로 섞여 들어감**. 추출 프레임(2초 인트로 / 54초 아웃트로)에서 테마·팁 카드 확인.
- **나레이션 3모드**: `🔊 자동 일진 해설`(기본)은 `docs/assets/daily/YYYY-MM-DD.mp3`를 우선 사용하고, 없으면 Gemini TTS(키가 있을 때), 그래도 없으면 기본 CTA로 폴백(안내 문구 표시). `🎤 내 목소리 녹음`은 `🎤 녹음 시작 / ⏹️ 녹음 끝 / ▶ 내 목소리 미리 듣기 / 🗑️ 삭제` + 녹음 시간 표시, 녹음이 있으면 `OfflineAudioContext` 믹싱·WebCodecs MP4에 인트로 나레이션으로 합성(이 원격 Chrome은 마이크 장치·권한이 없어 녹음 자체는 `마이크 권한이 필요해요` 안내로 끝남 — UI 상태 전환과 예외 처리만 확인, 실제 소리 합성은 마이크가 있는 기기에서 검증 필요). `📢 기본 안내 멘트만`은 CTA만 사용.
- **대본(읽기용)**: 날짜·일진·오행·가장 좋은 띠·한 줄 팁·CTA가 이어진 **16~18초 대본**(134자)과 `⏱️ 짧게 (약 9초)` **62자 버전**을 버튼으로 전환, `📋 대본 복사` 지원. `metadata.txt`의 `[오늘의 나레이션 대본]` 및 웹 `🎙️ 오늘의 나레이션 대본` 미리보기와 동일.
- **웹 로딩 안정화**: 나레이션 mp3 로딩은 요청 토큰 + 15초 fetch 타임아웃 + 20초 워치독으로 중복 요청·무응답을 막고, 첫 사용자 제스처에서 오디오 디코드를 재개하도록 처리(브라우저 자동재생 정책).

### 스토리텔링 롱폼 스튜디오 라이브 검증 (2026-12-19, Chrome 158 / GitHub Pages `built` 후 `585027c`)

- **쇼츠 → 롱폼 핸드오프**: `https://hancum12.github.io/fortune-shorts/`에서 `📜 롱폼 대본·프롬프트 복사` 클릭 → "📜 롱폼 스토리텔링 대본·장면 프롬프트를 복사했어요"(`buildLongformCopyText()` 3,404자, 4장·프롬프트·개운 포인트 포함 확인). `🎬 롱폼 스튜디오 열기 →` 클릭 → `longform.html?date=2026-12-18` 이동, 상단 안내 "✓ 쇼츠 스튜디오에서 12월 18일 금요일 데이터(일진·오행·12띠 운세·한 줄 팁)를 가져왔어요.(09:30 전달분)" 및 12띠 카드(쇼츠 샘플 등급·문구 그대로) 확인.
- **독립 날짜 계산**: `longform.html?date=2026-12-22` 직접 열기 → `경오(庚午)일 · 말의 날 · 금(金) 쇠 기운`, 조심 `쥐띠·소띠`, 대길 `호랑이띠·말띠·양띠·개띠`, 개운 포인트 `흰색·은빛 / 배·도라지 무침 / 4·9`, 금(金) 아트 배경·실버 톤 대본·프롬프트 자동 생성 확인.
- **4장 대본·편집·복사**: 12월 19일(정묘일) 초기 4장 대본(153/216/203/372자, 예상 낭독 19.6/27.7/26.0/47.7초 → 길이 22/30/28/50초 자동 산정, 합계 130.0초). 1장 제목·2줄 자막·나레이션 93자로 수정 → 캔버스 배지·자막·탭·타임스탬프·유튜브 설명 즉시 갱신 확인. `📋 전체 대본·프롬프트 복사`(편집 내용·4장 프롬프트 포함 3,404자)·`📌 롱폼 유튜브 제목·설명·타임스탬프·고정댓글 복사` 토스트 확인, `#12월운세` 해시태그 월 표기 수정 확인.
- **배경 업로드·오디오**: 2장에 16:9 테스트 이미지(`longform-test.jpg`) 업로드 → 배경 썸네일·미리보기·MP4 프레임에 16:9 커버 크롭 + Ken Burns 적용 확인. 챕터 스위칭(1~4장 탭)·▶ 전체 미리보기(챕터 자동 전환, 16초 타임라인 재생·정지) 확인. 길이 입력은 blur 없이 input 즉시 타임라인·타임스탬프에 반영(21초→4초로 127→110초).
- **16:9 HD MP4 실측**: 4챕터 × 4초 = 16초로 조정 → `🎬 16:9 롱폼 MP4 만들기` → `✓ 완료 — fortune_longform_2026-12-19.mp4 (2.8MB · 고속 MP4 · H.264/Opus · 1280×720 16:9 · 30fps 480프레임)` 자동 다운로드 + `⬇ 다시 저장`·`📤 공유` 표시. **ffprobe**: 영상 `h264 Main yuv420p 1280×720, 30/1fps, 480프레임, level 3.1`, 오디오 `opus 48kHz 스테레오, 800패킷`, 컨테이너 `mp4 duration 16.000000s, 2,981,678B`. **빈 프레임 검증**: `blackdetect(d=0.03, pix_th=0.10)` 검출 0건, `signalstats` 480프레임 전수 `YAVG` 최솟값 **55.67**(빈/검은 프레임 0건). **오디오**: mean −36.6dB / max −17.6dB(BGM 0.14 믹스). 0.5·3.5·4.2·7.8·8.5·11.8·12.5·15.7초 프레임 추출 육안 확인(1장 아트·2장 업로드 이미지·3/4장 아트, 챕터 크로스페이드·Ken Burns·2줄 자막 정상). **콘솔 에러 0건**(`window.__lfErrors` 빈 배열).
- **Gemini 실제 호출 검증**: Vault `GEMINI_API_KEY`로 페이지의 `buildLongformAiPrompt()`(2,358자)를 `gemini-3.8-flash`에 실제 요청 → `finishReason STOP`, `chapters` 4장 JSON 정상 파싱(각 subtitle 2줄, narration 179/205/191/207자, prompt 16:9 포함). 브라우저 저장소 키는 `fortuneShorts.ai.v1` 공유.
- **남는 한계**: 실제 안드로이드 기기에서의 WebCodecs 인코딩·마이크 녹음은 원격 Windows Chrome 환경 특성상 실기기 확인이 필요합니다(녹음 UI는 마이크 권한 요청·길이 자동 맞춤·삭제 경로 구현, MP4 는 BGM 믹스로 오디오 트랙 검증).

### 롱폼 스튜디오 3단계 단순화 · 8장 · 영상 클립 검증 (2026-12-19, Chrome 158 / GitHub Pages `built` 후 `ab161b0`)

- **8장 대본 템플릿(qjs 실측)**: 2026-12-18(병인)·12-19(정묘)·12-20(무진)·12-22(경오)·12-25(계유)·2027-01-05(갑신)에서 항상 8장, 나레이션 합계 **4,702~4,793자**(장별 445~745자) = 예상 낭독 **10.1~10.3분**, 장면 길이 합 **10분 18~30초**. 8장 모두 자막 2줄·제목 `N장` 시작·프롬프트에 `2D warm Korean animated film style, expressive character storytelling, no text, no watermark, 16:9` 포함(사람 등장·음식/상황/행운 요소 포함, 프롬프트 338~410자). 조심/대길/무난이 0개인 가짜 배분에서도 대체 원고로 8장 정상 생성.
- **3단계 단순 UI 라이브 확인**: 헤더 `← 쇼츠`·`🧧 롱폼 스튜디오`·`🔑 Gemini 키`·`📅 12월 19일 토요일 · 정묘(丁卯)일 · 화(火) 불` 배지, 1단계 `적용`·`✨ Gemini로 10분 대본 만들기`·한 줄 요약칩(`🍀 대길 토끼·양·개·돼지 🧡 조심 쥐·용·닭 🎨 주황·복숭아빛 🍲 호박죽 🔢 2 · 7`)·접힌 `개운 포인트 자세히 ▾`(펼치면 일진·팁·조심/대길 띠·개운 카드 6개), 2단계 16:9 캔버스 + 바로 아래 `1장`~`8장` 탭 + `▶ 전체 미리보기` + 선택한 1장만 편집 카드(제목·2줄 자막·나레이션+예상 시간·`🖼️ 이미지/영상 올리기`(accept `image/*,video/mp4,video/webm`)·`🎤 녹음`·영상 길이·`⏱️ 대본에 맞추기`·접힌 영문 프롬프트), 3단계 하단 고정 도크(`🎬 16:9 영상 만들기`·`📋 대본·프롬프트 복사`·`📌 유튜브 제목·설명·댓글 복사`). **데스크톱 1920×945** 스크린샷에서 2단(미리보기+편집 카드)·컴팩트 도크 확인, **모바일 390×844**(동일 출처 iframe으로 390×844 뷰포트 렌더) 스크린샷에서 헤더 2줄·요약칩·접힘 상태·하단 도크·1장 편집 카드가 겹침 없이 깔끔함을 육안 확인.
- **탭 전환·편집·카운트**: `1장`→`2장`→`3장` 클릭 시 미리보기·편집 카드·진행바(94.8→182.3/630.0초)·`2/8장` 안내가 즉시 갱신, 총 길이 표시 `8장 · 총 약 10분 30초`. `개운 포인트 자세히 ▾`·프롬프트 `<details>`·유튜브 메타 `<details>` 접힘/펼침 확인.
- **움직이는 오행 배경**: 정지 미리보기 유휴 애니메이션(약 15fps, `_idleRaf` 동작) 중 1.2초 간격 캔버스 해시 변화 확인(`2781668137`→`1893690689`), MP4 추출 프레임 0.3초 vs 1.7초에서 화(火) 등불 기울기·술·불티 위치가 달라짐을 육안 확인.
- **이미지·영상 클립 업로드**: 2장에 1280×720 테스트 JPEG → 미리보기·MP4 2.6초 프레임에 16:9 커버 크롭 + Ken Burns 반영. 3장에 3초 테스트 MP4(640×360) → 상태 `🎬 업로드 영상: lf_test_clip.mp4 (3.0초 · 루프 재생)`, 정지 미리보기 `video.currentTime = 2.3`(= 32.3초 % 3.0), 전체 미리보기에서 3장 구간 `paused:false`이며 `currentTime` 0.5→0.74→1.0→1.24→1.5→1.74→2.0로 장면 로컬 시간을 따라 재생, 다음 장으로 넘어가면 `paused:true`. MP4 인코딩에서 3장 4.3초·5.8초 프레임이 서로 다른 클립 프레임(테스트 패턴)으로 채워짐 확인.
- **16:9 HD MP4 실측(8장 × 2초 = 16초)**: `🎬 16:9 영상 만들기` → `✓ 완료 — fortune_longform_2026-12-19.mp4 (5.5MB · 고속 MP4 · H.264/Opus · 1280×720 16:9 · 30fps 480프레임)` 자동 다운로드(`downloads/fortune_longform_2026-12-19-3.mp4`, 5,779,769B). **ffprobe**: `h264 1280×720 yuv420p 30/1fps 480프레임` + `opus 48kHz 스테레오 800패킷`, `duration 16.000000s`. **빈 프레임 0건**: `blackdetect(d=0.03, pix_th=0.10)` 0건, `signalstats` `YAVG` 최솟값 **55.63**. 0.3·1.7초(1장 화 아트)·2.6초(2장 업로드 이미지)·4.3·5.8초(3장 클립 루프)·10.5초(6장 아트)·14.9초(8장 아트) 프레임 육안 확인.
- **Chrome 유휴 캔버스 회수 대응(중요 수정)**: 첫 MP4 인코딩에서 1·8장 등 기본 아트 장면이 **검게(아트 바탕 투명)** 나오는 것을 프레임 분석으로 발견 — 세션 중 Chrome이 오프스크린 캔버스 저장소를 회수해 `artLayerCache`의 바탕 캔버스가 `[0,0,0,0]`이 된 것이 원인. `paintArtBase()`로 바탕을 다시 그릴 수 있게 하고 `ensureArtLayerCanvas()`가 그릴 때마다 1×1 알파로 빈 캔버스를 감지해 `repaint()`하도록 보강(`ab161b0`). 라이브에서 모든 아트 레이어를 강제로 `clearRect`한 뒤 재인코딩해도 1·6·8장 아트와 3장 클립이 정상 출력(최소 YAVG 33.2→55.6)됨을 확인.
- **콘솔 에러 0건**: 전체 세션 `window.__lfErrors` 빈 배열. `📋 대본·프롬프트 복사` → `📋 전체 대본·프롬프트를 복사했어요`, `📌 유튜브 제목·설명·댓글 복사` → `📌 유튜브 제목·설명·댓글을 복사했어요` 토스트, `getAllScriptText()` 10,183자·8장 블록·2D 스타일 프롬프트 8개, 유튜브 제목 `12월 19일 토요일 오늘의 띠별 운세 | 정묘일 토끼의 날 · 10분 이야기 · 운세복주머니`·타임스탬프 8개 확인. 키 없는 상태에서 `✨ Gemini로 10분 대본 만들기` 클릭 → 키 입력 패널 펼침 + 안내 토스트.
- **쇼츠 → 롱폼 핸드오프(기존 100% 호환)**: `index.html?v=ab161b0`에서 `📜 롱폼 대본·프롬프트 복사` 토스트 → `🎬 롱폼 스튜디오 열기 →` → `longform.html?date=2026-12-18` 이동, `✓ 쇼츠 스튜디오에서 12월 18일 금요일 데이터(일진·오행·12띠 운세·한 줄 팁)를 가져왔어요. (12:46 전달분)` 및 요약칩 `대길 쥐·호랑이·토끼·말·개·돼지 / 조심 뱀·원숭이·닭`, `8장 · 총 약 10분 28초`(628초) 확인.
- **남는 한계**: 실제 안드로이드 기기에서의 WebCodecs 인코딩·마이크 녹음·파일 공유는 원격 Windows Chrome 환경 특성상 실기기 확인이 필요합니다. 8장 전체(약 630초 = 30fps 18,900프레임) 인코딩은 이 환경(소프트웨어 H.264)에서 16초 테스트(480프레임) 약 30초 기준으로 수 분 이상 걸릴 수 있습니다.

### 웹 스튜디오 실제 브라우저 검증 (GitHub Pages 배포 후)

- https://hancum12.github.io/fortune-shorts/ → **HTTP 200**, Pages `built` (`main` / `/docs`)
- 캔버스 배지 `• 12월 18일 금요일 · 병인일(호랑이 날) •` 표시 확인, 하단 붉은 배너는 재생 중에도 고정, 12띠 카드 아래·붉은 배너 위에 큰 `[웃는표정] 대길(합·내 띠 날)  [미소표정] 무난(평·파)  [땀표정] 조심(충·형·해)` 범례 표시 확인. `▶ 하이라이트 미리 재생 (55초)`가 `55.0 / 55.0초`까지 정상 완료 확인. 55초 타임라인(인트로 3초 + 12띠 × 4초 + 아웃트로 4초)·`show_ganji_in_canvas` 체크박스(`#showGanji`, 기본 켜짐) 확인
- 상단 일진 배지 `오늘의 일진: 병인(丙寅)일 · 호랑이의 날`, 12띠 에디터의 상성 뱃지(`평 · ○ 대길`, `본명일 · ○ 대길`, `삼합 · ○ 대길`…)·근거 라벨·쉬운 한 줄 설명 표시 확인
- `상성 기준 안내` 접이식 목록에서 8가지 상성의 쉬운 설명 표시 확인
- `🎲 오늘 운세 자동 채우기` 클릭 → 상성별 문구·등급·출생연도로 즉시 갱신 확인
- `▶ 하이라이트 미리 재생 (55초)` → 인트로 → 카드별 금색 글로우 하이라이트 → 아웃트로, 진행 바·현재 띠·상성 표시 확인
- `⬇ preview.png` → 1080×1920 PNG 저장(가이드 오버레이 없음, Python 렌더와 동일 디자인) · `⬇ fortunes_2026-12-18.json`·`⬇ theme.json` 저장 → 내보낸 JSON을 Python `LocalFileFortuneSource`로 다시 로드해 12띠·일진·근거 라벨까지 정상 파싱(왕복 호환) 확인
- 날짜 입력에 잘못된 값(연도 범위 벗어남 등) 입력 시 기존 날짜로 되돌리는 검증 가드 확인
- **꽉 찬 화면 기본값(2026-12-18)**: `safe_area.enabled=false`·체크박스 꺼짐, `computeLayout()` `rightLimit=1080`·`bottomLimit=1920`·`cardH=121`, 라이브 미리보기 스크린샷에서 프레임이 9:16 네 귀퉁이까지 꽉 차고 12띠 카드·범례·붉은 배너·입춘 안내문이 겹침 없이 표시됨 확인. `python3 main.py preview --date 2026-12-19` `preview.png` 육안 확인도 통과
- **웹 영상 만들기 라이브 검증**: `./assets/bgm_calm.mp3`(360,847B)·`./assets/narration_cta.mp3`(29,036B) **HTTP 200** 및 페이지에서 정상 로드(`AudioContext.decodeAudioData` 성공: BGM 30초·나레이션 3.55초). `🎬 영상 만들기 (55초)` 클릭 → 녹화 중 `⏹️ 녹화 취소`·진행률·남은 초·안내 문구 표시 확인, `⏹️ 녹화 취소` 클릭 → 즉시 정지·`녹화를 취소했어요`·버튼 복귀 확인(파일 저장 없음). 이 Chrome에서는 MP4(`avc1.42E01E,mp4a.40.2`) MediaRecorder가 `EncodingError: Internal Error`를 내어 WebM VP9 자동 폴백으로 재시작됨을 확인, 55초 완주 후 `fortune_shorts_2026-12-18.webm`(2.7MB) 자동 다운로드·다시 저장 링크·완료 토스트 확인. ffprobe: `vp9 1080×1920` + `opus 48kHz 스테레오`, 영상 길이 54.96초, 앞 구간 나레이션(−19.6dB)·중간 BGM(−38.7dB) 볼륨 확인. 추출 프레임(1초 인트로 / 10초 카드 보드)에서 꽉 찬 9:16 레이아웃 확인
- **모바일 55초 녹화 안정화 검증(2026-12-19, Chrome 158 라이브)**: 장면 캔버스 캐싱 적용 후 `renderFrameTo()` 프레임 해시가 기존 직접 그리기와 비전환 구간(인트로·보드 하이라이트·아웃트로·페이드인) **전부 일치**, 프레임당 그리기 **0.17ms vs 직접 2.13ms(약 12.5× 빠름)**. 크로스페이드 0.3초 구간은 캐시 이미지 `globalAlpha` 합성으로 바뀌어 균일한 디졸브(기존의 요소별 이중 블렌딩과 다름, 의도된 방식). 모바일 UA(Object.defineProperty로 Android/iPad UA 주입)에서 `defaultVideoFormat()` → `webm`, 후보 순서 `video/webm;codecs=vp8,opus` → `vp9,opus` → `vp8` → `vp9` → `webm`(MP4 미포함), 데스크톱 UA는 `mp4` 확인. **모바일 안정(WebM) 55초 완주**: `fortune_shorts_2026-12-18.webm`(9,203,778B, vp8 1080×1920 + opus 48kHz 스테레오, 영상 55.00초) — 전 프레임 투명 누락 0건, 489프레임(≈8.9fps, 동일 환경 기존 직접 그리기 119프레임/≈2.2fps 대비 약 4.1×), 시작 구간 나레이션 −19.8dB·중간 BGM −30.8dB, 추출 프레임(10초 카드 보드·53초 아웃트로) 정상. `🎬` 클릭→`⏹️ 녹화 취소` 즉시 정지·파일 저장 없음, 완료 후 `⬇ 다시 저장`+`📤 파일 공유 (YouTube 등)` 버튼 표시, 콘솔 에러 0건. 이 Chrome에서 공유 버튼 클릭 시 `navigator.share`가 `NotAllowedError`를 내면 `공유에 실패했어요 — ⬇ 다시 저장한 뒤 유튜브 앱에서 올려 주세요` 토스트로 안내됨 확인. **MP4 시도 경로**: 이 Chrome의 MP4 `MediaRecorder`가 1.0초에 `EncodingError`로 조기 종료 → `⚠ 브라우저 인코더가 1.0초에서 중간 중단되었습니다 — 안정 코덱(WebM · 호환 렌더)으로 자동 전환해 처음부터 다시 녹화합니다…` 경고 + 형식 선택이 WebM으로 자동 전환 + 호환 렌더(직접 그리기) 재녹화 55초 완주(`fortune_shorts_2026-12-18-7.webm` 5,100,819B, 221프레임, 전 프레임 정상·나레이션 −19.3dB) 확인. (같은 페이지에서 MP4 오류 뒤 캐시 `drawImage` 렌더로 다시 녹화하면 캔버스 캡처에서 base가 누락되는 것을 ffmpeg 프레임 분석으로 확인해 호환 렌더 폴백을 추가함)
- **🧧 유튜브 3단 복붙 양식(라이브 Chrome, 2026-12-19 Pages `built` 후)**: 날짜를 `2026-12-19` → `2026-12-20`으로 바꾸자 제목·설명·해시태그 미리보기와 복사 내용이 `12월 19일 토요일 … #12월운세` → `12월 20일 일요일 … #12월운세`로 바로 갱신됨. `📌 제목 복사` → 토스트 `📌 제목 복사 완료!`, `📝 설명·해시태그 복사` → `📝 설명·해시태그 복사 완료!`, `💬 고정 댓글 복사` → `💬 고정 댓글 복사 완료!` 각각 표시, `window` 에러·`console.error/warn` 0건. `buildMetadataParts().text`(12-20)가 Python `outputs/2026-12-20/metadata.txt`와 **바이트 단위 일치** 확인 (읽기 권한 없는 `navigator.clipboard.readText()`는 브라우저가 거부하므로 쓰기 성공 후에만 뜨는 토스트로 확인)
- **등급 표정 배지(2026-12-19 라이브 Chrome)**: 캔버스 스크린샷에서 12띠 카드 오른쪽 입체 알약 배지 — 초록 `대길`(웃는 표정) · 주황/금 `무난`(잔미소) · 빨강 `조심`(걱정 눈썹 + 땀방울) — 와 하단 범례가 Python `preview.png`와 동일하게 표시됨 확인
- **WebCodecs 고속 MP4 생성기 라이브 검증(2026-12-19, Chrome 158 / GitHub Pages `built` 후 d76e5a1)**: `docs/vendor/mp4-muxer.min.js`(31,784B) **HTTP 200** 및 페이지 로드 시 `Mp4Muxer.Muxer` 정상 인식, `형식` 선택 기본값 `자동(고속 MP4)`·옵션 `자동(고속 MP4)`/`호환 녹화(WebM)` 확인. `VideoEncoder.isConfigSupported` → `avc1.4d002a`(Main) / `AudioEncoder`: 이 원격 Chrome은 `mp4a.40.2`(AAC)가 supported=true로 나오지만 실제 인코딩에서 `OperationError: Encoding error` 또는 flush 무응답 → 스모크 테스트 후 **Opus로 자동 전환**(정상 기기에서는 AAC 우선). `🎬 영상 만들기 (55초)` 클릭 → `OfflineAudioContext` 55초 스테레오 48kHz 렌더 **257ms** → `고속 MP4 인코딩 중… 0→100% (1650/1650프레임)` → `✓ 완료 — fortune_shorts_2026-12-18.mp4 (12.8MB · 고속 MP4 · H.264/Opus · 1080×1920 · 30fps 1650프레임)` + 자동 다운로드 + `⬇ 다시 저장` + `📤 파일 공유 (YouTube 등)`. 전체 인코딩 110.2초(이 환경 소프트웨어 H.264, 실기기는 훨씬 빠름). **ffprobe 결과**: 영상 `h264 Main, yuv420p, 1080×1920, 30/1 fps, duration 55.000000s, nb_frames 1650, 1.82Mbps`, 키프레임 28개(2초마다), 오디오 `opus 48kHz 스테레오 128kbps, duration 55.000000s, 2750패킷`, 컨테이너 `mp4, duration 55.000000s, 13,420,636B`. **오디오 레벨**: 0.30초 나레이션 1회차 시작(rms −24dB→−17.6dB, 피크 0.68) → ~3.5초 종료, 5~6초·25~26초 BGM만(−40.2dB·−31.5dB), **50.95초 나레이션 2회차 시작(rms −14.8dB, 피크 0.66)** → ~54.5초 종료, 0.0~0.1초 페이드인 −78.6dB / 54.9~55.0초 페이드아웃 −64.5dB, 전체 피크 0.72(클리핑 없음). 2fps 추출 110프레임 전수 검사에서 빈/검은 프레임 0건(인트로 0~3초 → 보드 3~51초, 12카드 전원 정상·하이라이트 카드 이동 → 아웃트로 51~55초), 1초·10초·53초 추출 프레임 육안 정상. **콘솔 에러 0건**(경고: AAC→Opus 폴백 안내 1건, `[영상] 장면 캔버스(board)가 비어 있어 다시 그립니다` 자가 복구 1건 — 장시간 인코딩 중 Chrome이 유휴 2D 캔버스를 투명하게 비우는 현상을 재현해 `getSceneCanvas` 1×1 알파 검사로 수정함). `⏹️ 생성 취소` → 즉시 중단·`영상 생성을 취소했어요`·파일 저장 없음, `호환 녹화(WebM)` 선택 시 `● 녹화 중 (WEBM · WebM 호환 녹화 · BGM·나레이션 포함)` 및 취소 정상, `VideoEncoder`를 undefined로 만든 뒤 자동 모드 → `WebM 폴백 (고속 MP4 미지원)`으로 MediaRecorder 폴백 정상 확인. 테스트 산출물 `downloads/fortune_shorts_2026-12-18-4.mp4`(검증 통과본).
- Python `generate` 2026-12-18·2026-12-19 표정 등급 배지 버전으로 재생성 → 둘 다 `verify` **PASS**(1080×1920, h264/aac, 55.00초, 9.31MB / 10.18MB, 오디오=bgm+narration). `preview.png` 육안 검수: 12띠 모두 `대길`·`무난`·`조심` 입체 알약 배지가 선명하고 두 줄 운세 문구와 겹침 없음, 하단 범례도 `대길(합·내 띠 날) / 무난(평·파) / 조심(충·형·해)`로 통일

### 하단 CTA 배너 애니메이션 업그레이드 검증 (2026-12-19, Chrome 158 / GitHub Pages `built` 후 `4d38971`)

- **Python 영상 재생성**: `python3 main.py generate --date 2026-12-19` → `outputs/2026-12-19/shorts.mp4` **56.50초 · 1080×1920 · h264/aac · 12.62MB**, `verify` **PASS**. `preview.png`도 대표 컷(맥박·빛 스윕·손가락 눌림·복주머니 기울기)으로 갱신.
- **프레임 육안 검증(ffmpeg 추출)**: `t=5.0s`(맥박 낮음·스윕 없음·복주머니 왼쪽 기울기) → `t=5.4s`(첫 번째 ‘톡!’ 눌림·하트 커짐·빛살·스윕 왼쪽 진입·복주머니 오른쪽 기울기) → `t=5.8s`(맥박 최고·금테/광채 최대·두 번째 ‘톡!’ 눌림·파동 링 두 겹·스윕 배너 중앙) → `t=6.2s`(스윕 오른쪽 끝·파동 링 퍼지며 사라짐·복주머니 다시 왼쪽) — 배너 밝기·금테 두께·빛 스윕 위치·손가락/하트/파동 링·복주머니 기울기가 프레임마다 뚜렷하게 달라짐을 확인. 인트로(`t=0.4s`)·아웃트로(`t=53.5s`) 프레임에서도 배너가 그대로 표시됨.
- **웹 스튜디오 라이브(https://hancum12.github.io/fortune-shorts/ · Pages `built` · HTTP 200)**: 기본값 `ctaText=내 띠 찾으면 두 번 톡톡! 복 받아 가세요 ♥`, `ctaEmphasis=두 번 톡톡! 복 받아 가세요`. `ctaAnimState(t)` 값이 Python `ctaAnimState`와 동일(5.0/5.4/5.8/6.2초: pulse 0.216/0.216/0.985/0.440, press 0/0.935/0.982/0, sweep null/0.167/0.5/0.833, wobble −9.88/9.88/2.87/−11.91). 미리보기 캔버스 유휴 애니메이션(약 30fps)에서 배너 영역 해시가 0.45초 간격으로 계속 변함(평균 밝기 118.9→143.3→122.8). `renderFrameTo`(캐시 경로)와 `renderFrameDirect`(직접 그리기 폴백)가 같은 t에서 같은 배너 해시를 만들고, t=5.0/5.4/5.8에서 몸통·복주머니·손가락 영역 해시가 모두 다름. 인트로(t=1.0)·아웃트로(t=53.0) 프레임에서도 배너가 보드와 같은 해시로 그려짐(3장면 공통 고정). `▶ 하이라이트 미리 재생 (56.5초)` 재생 중 배너 애니메이션 동작·정지 후 유휴 애니메이션 복귀 확인. `⬇ PNG 저장` → `preview_2026-12-18.png`(1080×1920)에 새 배너(대표 컷 t=5.4)가 그대로 저장됨.
- **콘솔 에러 0건**: 페이지 로드·재생/정지·날짜 입력·배너 문구 수정·원복 후 `console.error/warn`·`window.onerror`·`unhandledrejection` 수집 배열 `[]`. (검증 중 기존 `primeAudioOnGesture`가 디코딩용 `OfflineAudioContext.resume()` 거부로 unhandled rejection을 내던 것을 함께 수정 — `4d38971`)
- 참고: GitHub Pages HTML은 `Cache-Control: max-age=600`이라 푸시 직후 브라우저가 이전 페이지를 보여 줄 수 있음 — 라이브 확인 시 `?v=...` 쿼리를 붙이거나 10분 뒤 새로고침.

---

## 🛠 트러블슈팅

| 증상 | 해결 |
|---|---|
| `FontNotFoundError` | 확인된 경로 목록이 함께 출력됩니다. `config/theme.json`의 `fonts.regular` 또는 `FORTUNE_FONT_PATH`, `--font`로 한글 폰트를 지정하세요. |
| `FFmpegNotFoundError` | FFmpeg(libx264+aac) 설치 후 `ffmpeg -version` / `ffprobe -version` 확인 |
| `--auto`에서 데이터를 못 찾음 | `data/fortunes_YYYY-MM-DD.json`(또는 `.csv`)을 만들거나 `--auto`를 붙이세요 |
| 헤드리스에서 `--play` 경고 | 정상 동작입니다(영상은 저장됨). `--player-cmd "mpv --fs {file}"` 또는 `FORTUNE_PLAYER_CMD` 지정 |
| 업로드 인증 실패 | 브라우저가 있는 데스크톱에서 한 번 인증해 `token.json` 생성 후 `--token`/`YOUTUBE_TOKEN_PATH`로 전달 |

---

## ⚖️ 안내

운세 등급과 문구는 60갑자 일진과 12띠 전통 상성 계산을 바탕으로 한 **재미·참고용 콘텐츠**입니다. 불안을 부추기는 단정적 예언(질병·사고·죽음 등)은 생성하지 않도록 프롬프트와 문구 뱅크에서 제한하고 있습니다.
