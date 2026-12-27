# 「설리번 선생님의 반전 과거」 90초 블록형 3D 실화 쇼츠 (2026-12-27)

"이 소녀는 누구일까요?" — 1876년 빈민구호소에 들어간 열 살 소녀가 1880년 조사단에게 용기 내어 외친 한마디, 그리고 1887년 일곱 살 헬렌 켈러의 손을 잡게 되는 **100% 실화 반전**을 담은 90초 세로형 쇼츠입니다.
화풍은 로고·상표를 쓰지 않은 **오리지널 블록형 3D 토이/큐브 아바타** 애니메이션(동글고 귀여운 눈·미소, 매트/새틴 플라스틱 질감, 밝고 따뜻한 미니어처 동화 세트장 조명)입니다.

- 저장 위치: `hancum12/fortune-shorts` → `handoff/sullivan-block3d/`
- 민감정보 없음 — 인증 정보·연락처 정보는 포함되지 않았습니다. 영상·이미지 메타데이터에도 개인 식별 정보 없음(`encoder=Lavf63.1.102` 태그만 존재).
- 원 소재: MBC 《신비한 TV 서프라이즈》 207회에서 유명해진 '설리번 선생님의 반전 과거' → 방송 영상·대본은 재사용하지 않고, **퍼킨스 맹학교·AFB·Snopes 등 기록으로 팩트체크한 실제 역사**만으로 새 대본·오리지널 AI 영상을 제작.

---

## 1. 최종 영상 — `video/sullivan_block3d_90s.mp4`

| 항목 | 값 |
|---|---|
| 해상도·프레임 | **1080×1920 (9:16), 15fps**, 1350프레임, **90.000초** (사용자 선호 fps=15) |
| 코덱 | H.264 High@4.2 · yuv420p · 1,157,459 bps (CRF 23, maxrate 1150k, bufsize 2300k) |
| 오디오 | AAC-LC 48kHz 스테레오 98,605 bps |
| 크기 | 14,177,074 bytes = **14.18 MB** (15MB 미만, `faststart` — ftyp→moov→free→mdat) |
| 음량 | **-17.3 LUFS** · LRA 2.9 LU · **트루피크 -2.8 dBFS** (`astats` Peak -2.79 dBFS, RMS -20.33 dB) |
| 클리핑 | 0건 (`astats` Flat factor 0.000, NaN/Inf 0) |
| 블랙·프리즈 | `blackdetect`(d=0.1, pix_th=0.10) 0건 · `freezedetect`(-50dB d=1.0 / -60dB d=0.5) 0건 |
| 페이드 | 영상 페이드 인 0.5초 / 아웃 0.6초, BGM 페이드 인 0.8초 / 아웃 1.5초 |
| 컷 | **14컷 전부 실제 AI I2V(image-to-video) 영상** (94초 생성분을 90초에 맞춰 사용) |

### 검증 프레임 (`video/sullivan_check_1.jpg` ~ `_5.jpg`)

| 파일 | 시각 | 화면 |
|---|---|---|
| `sullivan_check_1.jpg` | 2.0초 | 타이틀 `반전 실화! 이 소녀는 누구?` + 블록 마을 훅 |
| `sullivan_check_2.jpg` | 12.5초 | `1876년` 배지 — 동생 지미와 벽돌집 도착 |
| `sullivan_check_3.jpg` | 35.0초 | 친구 속삭임 대사 — "눈이 안 보여도 공부할 수 있는 학교가 있대!" |
| `sullivan_check_4.jpg` | 55.0초 | 대사 “저, 학교에 가고 싶습니다!” |
| `sullivan_check_5.jpg` | 84.5초 | 반전 엔딩 — "그 아이는 헬렌 켈러! 이 소녀는 앤 설리번 선생님이었습니다!" |

상세 검수 수치·컷 구성은 [`scripts/qa/QA_REPORT.md`](scripts/qa/QA_REPORT.md)에 그대로 보관했습니다.

---

## 2. 폴더 구조

```
handoff/sullivan-block3d/
├─ README.md                        ← 이 문서
├─ video/
│  ├─ sullivan_block3d_90s.mp4      ★ 최종 영상 (90.00초, 15fps, 1080×1920, 14.18MB)
│  └─ sullivan_check_1~5.jpg        검증 프레임 5장
└─ scripts/                         work_sullivan_block 핵심 스크립트·데이터·QA
   ├─ assemble.py                  ★ 정규화→concat→오버레이 배치→최종 인코딩(fade·fps=15·faststart)
   ├─ build_narration.py           내레이션 20줄 이어붙이기 → audio/narration_raw.wav + timeline.json
   ├─ cuts.json                    ★ 14컷 프레임 경계 (15fps, total 1350프레임 = 90.0초)
   ├─ timeline.json                ★ 대사 20줄 타임라인 (lead 0.50s, narration_end 86.084s)
   ├─ gen_clips.py                 I2V 14컷 모션 프롬프트 + `videos --image ... --duration ... --aspect-ratio 9:16`
   ├─ gen_images.py                키프레임 14장 스타일·프롬프트 (블록형 3D 토이)
   ├─ gen_speech.py                `speech --voice ... --out ...` 20줄 생성 + speech_meta.json
   ├─ lines.py                     ★ 대사 20줄 + 역할별 음성 ID (VOICE)
   ├─ make_overlays.py             Pillow 오버레이(타이틀·연도 배지·자막·대사·리빌) + manifest
   ├─ mix_audio.py                 BGM -21dB 덕킹·페이드·LUFS/트루피크 정규화 → audio/mix_final.wav
   ├─ mk_strip.py / preview_overlays.py  QA 스트립·오버레이 미리보기 보조
   └─ qa/
      └─ QA_REPORT.md              ★ 최종 QA 기록 (스펙·ebur128·구성 14컷·자산 목록)
```

> 대용량 중간 산출물(`work_sullivan_block/img/*.png` 키프레임·기준 시트, `clips/*.mp4` I2V 14개, `audio/*.mp3`·`bgm.mp3`·`mix_final.wav`, `overlays/` 30장+manifest, `build/`, `fonts/`, `qa/` 검수 이미지)은 저장소 용량 절약을 위해 제외했습니다.

---

## 3. 100% 실화 팩트체크 기록

### 기준 출처
- **Perkins School for the Blind — Anne Sullivan**: https://www.perkins.org/anne-sullivan/
- **American Foundation for the Blind — Anne's Formative Years (1866–1886)**: https://afb.org/about-afb/history/online-museums/anne-sullivan-miracle-worker/formative-years
- **Wikipedia — Anne Sullivan**: https://en.wikipedia.org/wiki/Anne_Sullivan
- **Snopes — Helen Keller, Anne Sullivan, and the Nobel Prize Parable**: https://www.snopes.com/fact-check/helen-keller-anne-sullivan/

### 실제 기록으로 확인해 대본에 담은 사실
| 시기 | 사실 |
|---|---|
| 1876 | 어머니가 별이 되고 아버지가 가족을 떠나, **열 살**(1866년생) 앤 설리번과 남동생 지미가 **1876년 2월 22일** 튜크스버리 빈민구호소(Tewksbury Almshouse)에 들어감. 도착 **석 달 만에 지미가 사망** |
| 구호소 시절 | 앞이 보이지 않는 한 입소자에게서 "맹인 아이들이 다닐 수 있는 학교가 있다"는 이야기를 들음(대본의 '앞이 안 보이는 친구' 속삭임). 병동을 돌보던 매기 호건(Maggie Hogan)의 도서관과 돌봄 |
| 1880 | 구호소를 조사하러 온 조사단을 끝까지 따라다니다가 **열네 살**에 용기를 내어 "학교에 가고 싶다"고 말함 → **1880년 10월 7일 퍼킨스 맹학교(Perkins Institution) 입학** |
| 퍼킨스 | 열심히 공부해 **스무 살(1886년)에 수석(valedictorian)으로 졸업**. 재학 중 로라 브리드먼(Laura Bridgman)과 친해지며 수화 손글자를 배움 |
| 1887 | 1886년 여름 켈러 대위의 편지를 받은 퍼킨스가 앤을 추천 → **1887년 3월** 앨라배마주 터스컴비아로 떠나 **일곱 살 헬렌 켈러**를 만남 (우물가 물 사건) |

### 방송에서 유명해진 '전설' 중 **의도적으로 뺀 내용**
- **'로라 할머니' 이야기·'브라우니' 일화** — 실제 기록에 없는 나중에 덧붙여진 전설/오류.
- **'헬렌 켈러 노벨상 수상'** — 헬렌 켈러는 노벨상 후보에 오른 적은 있으나 **수상한 적은 없음**(Snopes 팩트체크).
- 무섭거나 무거운 묘사("빈민구호소", "버려짐", "죽음")는 아이들도 안 무섭게 **따뜻하고 희망차게 순화**해 표현.

---

## 4. 14컷 구성 (전부 실제 I2V, `cuts.json`)

| 컷 | 프레임(15fps) | 구간(초) | 내용 |
|---|---|---|---|
| c1_hook | 0–97 | 0.00–6.47 | 훅: 블록 마을을 걷는 10살 애니(눈 찡그리며), 타이틀 `반전 실화! 이 소녀는 누구?` |
| c2_arrive | 97–220 | 6.47–14.67 | `1876년` 배지 — 동생 지미와 낡은 벽돌집 도착, 석양·별 |
| c3_star | 220–302 | 14.67–20.13 | 촛불 방, 둥근 창밖 큰 별을 올려다보는 혼자 남은 애니 |
| c4_hug | 302–366 | 20.13–24.40 | 매기 이모가 애니를 꼬옥 안아 줌(하트 반짝) |
| c5_library | 366–446 | 24.40–29.73 | 작은 도서관에서 친구들이 동화책을 읽어 주고 애니의 눈이 반짝 |
| c6_whisper | 446–546 | 29.73–36.40 | 앞이 안 보이는 남자아이 친구(민트 셔츠·멜빵)가 귀에 속삭임 — 남성 친구 목소리에 맞춰 남자아이로 재생성한 컷 |
| c7_idea | 546–611 | 36.40–40.73 | 애니 머리 위 노란 별+전구 반짝(눈 반짝·두 손 번쩍) |
| c8_follow | 611–745 | 40.73–49.67 | `1880년` 배지 — 양복·모자 쓴 조사단 3인 뒤를 총총 따라가는 14살 애니 |
| c9_shout | 745–847 | 49.67–56.47 | 대문 앞, 손 번쩍 들고 외침 — 자막 “저, 학교에 가고 싶습니다!” (아저씨들 깜짝) |
| c10_smile | 847–906 | 56.47–60.40 | 조사단 아저씨들이 따뜻하게 미소·모자 인사, 애니 방긋 |
| c11_grad | 906–1040 | 60.40–69.33 | 20살, 졸업 모자·졸업장 들고 수석 졸업(시계탑 블록 학교·색종이) |
| c12_letter | 1040–1126 | 69.33–75.07 | `1887년` 배지 — 편지 받고 햇살 마당으로 나서는 선생님 애니 |
| c13_hand | 1126–1201 | 75.07–80.07 | 우물가, 7살 헬렌의 손을 잡아 줌 |
| c14_water | 1201–1350 | 80.07–90.00 | 펌프 물이 손에 닿고 헬렌 활짝 웃음 → 반전 자막(끝까지 보여줌) |

---

## 5. 목소리 — 3인 성우 (`lines.py`, `timeline.json`)

| 역할 | 음성 ID | 줄 수 | 담당 |
|---|---|---|---|
| 내레이터 | **`ko-kr-storyteller-9`** (차분하고 포근한 여성 동화 구연 톤) | 18줄 | 전체 해설 (호흡 태그 `<short pause>`, `<sigh>` 포함) |
| 어린 애니 | **`ko-kr-assistant-3`** (밝은 소녀 느낌) | 1줄 | “저, 학교에 가고 싶습니다!” (s6A) |
| 친구 | **`ko-kr-assistant-5`** (남자아이 톤) | 1줄 | “눈이 안 보여도 공부할 수 있는 학교가 있대!” (s4F) |

- 총 **20줄**, `timeline.json` 기준 첫 발화 0.50초 시작 → **86.084초 종료**(엔딩 여운 약 3.9초), 문장 사이 0.28초·장면 사이 0.55초 여백.
- 줄별 음량 균일화(활성 RMS ≈ -19.5 dBFS), 최종 오디오에서 20줄 전부 존재·타임라인 onset 일치 확인.
- c6은 친구 목소리가 남성 톤(`ko-kr-assistant-5`)이라, 여자아이 친구로 만들었던 첫 키프레임·클립을 남자아이 친구로 **재생성해 다시 조립**했습니다.

### 오디오 믹스 (`mix_audio.py`)
- BGM: 오르골·피아노·실로폰 동화풍 인스트루멘털 96.5초(보컬 없음).
- 발화 중 **보이스 대비 -21dB 덕킹**, 무발화 구간 +6dB, 어택 60ms / 릴리스 500ms(3프레임 룩어헤드).
- 페이드 인 0.8초 / 아웃 1.5초 → **-17.3 LUFS / 트루피크 -2.8 dBFS** (목표 -17.25 LUFS, TP -2.9 dBFS 한도).

### 자산 (저장소 미포함, 작업 당시 `work_sullivan_block/`)
- 기준 시트: `img/ref_chars.png` (+ 개별 크롭 `ref_child_annie.png`, `ref_adult_annie.png`, `ref_maggie.png`, `ref_helen.png`)
- 키프레임 14장: `img/c1_hook.png` ~ `c14_water.png`
- I2V 클립 14개(720×1280·24fps): `clips/c1_hook.mp4` ~ `c14_water.mp4`
- 내레이션 20줄: `audio/s1a.mp3` ~ `audio/s8d.mp3`, `audio/speech_meta.json`, BGM `audio/bgm.mp3`
- 믹스: `audio/mix_final.wav` (-17.3 LUFS, TP -2.9 dBFS)
- 오버레이 30장 + `overlays/manifest.json` (타이틀·연도 배지·자막·대사·리빌), `fonts/`

---

## 6. 재현 방법·참고

스크립트는 작업 당시 워크스페이스 절대경로(`/workspace/work_sullivan_block/...`) 기준입니다. 저장소가 아닌 작업 워크스페이스에서 위 자산(기준 시트·키프레임·I2V 클립·음성·BGM)을 `work_sullivan_block/`에 둔 뒤 실행하세요.

```bash
python3 work_sullivan_block/gen_images.py          # 키프레임 14장 (images --edit 기준 시트)
python3 work_sullivan_block/gen_clips.py           # I2V 클립 14컷 (videos --image ... 9:16)
python3 work_sullivan_block/gen_speech.py          # 내레이션 20줄 (speech --voice ...)
python3 work_sullivan_block/make_overlays.py       # 오버레이 30장 + manifest
python3 work_sullivan_block/build_narration.py     # narration_raw.wav + timeline.json
python3 work_sullivan_block/mix_audio.py           # BGM 덕킹·정규화 → mix_final.wav
python3 work_sullivan_block/assemble.py --final    # 최종 조립 → downloads/sullivan_block3d_90s.mp4
```

### 메모
- 컷 구성안(9~10컷)을 14컷으로 세분해 완성했습니다(생성 94초분 중 90초 사용).
- 총 제작 시간 약 46분. `energy_exhausted` 없이 완료.
- 같은 날 완성작 백업: [`../xmas-gift-ep1-1/`](../xmas-gift-ep1-1/) · [`../ssultoon-badguy/`](../ssultoon-badguy/)
