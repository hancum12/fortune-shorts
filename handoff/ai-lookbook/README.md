# AI 룩북 인플루언서 작업물 (2026-12-25)

한국 감성 AI 패션 룩북 인스타그램 릴스 제작용 에셋 묶음입니다.
같은 가상 모델 한 명이 착장만 바꿔 입는 `LOOK1 → LOOK2 → LOOK3` 12초 세로 릴스(9:16)를 목표로,
모델 마스터 이미지 → 착장 이미지 → 4초 움직이는 클립 → 최종 릴스 조립까지의 결과물과 제작 스크립트를 정리했습니다.

- 저장 위치: `hancum12/fortune-shorts` → `handoff/ai-lookbook/`
- 보너스(별개 작업): 《모찌 프렌즈》 크리스마스 4컷 만화 → [`../mochi-xmas/`](../mochi-xmas/)
- 비밀정보(API 키·토큰·비밀번호·전화번호·이메일) 없음. 이미지/영상 메타데이터에도 개인정보 없음.

---

## 1. 최종 승인 마스터 모델

**`images/ai_lookbook_v19_smallhead_true.png`** (756×1344, 9:16, PNG) — 최종 승인본

| 항목 | 내용 |
|---|---|
| 얼굴 | `v12` 승인 얼굴 고정 (쿨톤 고양이상, 글로시 흑발 웨이브, 앞머리 없음) |
| 비율 | **소두 9등신** — 머리/얼굴을 합성 단계에서 실제로 20% 축소한 뒤 경계만 보정 |
| 체형 | 무신사 룩북식 극슬림: 좁고 여린 일자 어깨, 또렷한 쇄골, 긴 목, 가늘고 긴 팔·다리, 군살 없는 편평한 상체 |
| 착장 (무신사 LOOK1) | 힙 길이 올리브-브라운 U넥 립 니트 (배 완전히 덮음, 크롭 아님) + 회색 레이스 캐미솔 트림 + 손등 덮는 초롱 소매 + 로우라이즈 갈색 레더 벨트 + 더티 워시 더블니 와이드 플레어 데님 (밑단이 신발 덮음, 뾰족한 스웨이드 토만 보임) |
| 포즈 | 자연스러운 콘트라포스토(한쪽 다리에 무게, 한 손은 주머니에, 다른 손은 편하게 늘어짐) |
| 배경/조명 | 오프화이트 콘크리트 스튜디오 벽 + 부드러운 확산 자연광 |

> 이 파일이 이후 모든 착장(LOOK2·LOOK3)과 릴스 클립의 기준 이미지입니다. 얼굴·머리 크기·체형·포즈를 바꾸지 말고 **옷만** 바꿔야 합니다.

---

## 2. 폴더 구조

```
handoff/ai-lookbook/
├─ README.md                     ← 이 문서
├─ images/                       ← 모델 마스터·착장 이미지 (14장)
│  ├─ ai_lookbook_v19_smallhead_true.png   ★ 최종 마스터
│  ├─ ai_lookbook_v17_v12face_v16fit.png   (20% 소두 전 단계)
│  ├─ ai_lookbook_v16_natural_pose.png     (무신사 핏 + 자연스러운 포즈 기준)
│  ├─ ai_lookbook_v15_true_fit.png         (무신사 1번 핏 1:1 재현, 차렷 자세)
│  ├─ ai_lookbook_v12_look1_pink.png / _look2_gray.png / _look3_coat.png   (승인 3벌, 릴스 v2 원본)
│  ├─ ai_lookbook_v13_wide1_denim.png / _wide2_cargo.png / _wide3_slacks.png (10~20대 와이드 팬츠 3벌)
│  ├─ ai_lookbook_v14_musinsa1_grunge.png / _musinsa2_millo.png / _musinsa3_lace.png (v12 바디에 무신사 3벌)
│  └─ ai_lookbook_v11_final_model.png      (v11 마스터)
├─ video/
│  ├─ ai_lookbook_reel_v2_final.mp4        ★ 최종 릴스 (12.00초, 1080×1920, 13.88MB)
│  ├─ lookbook_bgm.mp3                     (자체 생성 보컬 없는 팝 연주곡, 16.13초)
│  ├─ lookbook_v2f_check_1.jpg / _2.jpg / _3.jpg (LOOK1~3 중간 프레임 검증컷)
└─ scripts/
   ├─ build_reel_v2f.sh          ← 릴스 v2 최종 조립 ffmpeg 스크립트
   ├─ make_overlays_v2f.py       ← v2f용 캡션 오버레이(한글 2줄 + 눈송이) 생성
   ├─ make_overlays.py           ← v1용 기본 오버레이(캡션 + LOOK1~3 라벨) 생성
   ├─ make_flash.py              ← 컷 전환 화이트 플래시(flash.mov) 생성
   ├─ v19_head_shrink_guide.py   ← v19 소두 20% 합성 가이드 생성 스크립트
   ├─ overlay_caption_v2f.png    ← 최종 캡션 박스 (617×153, y=100~253)
   ├─ overlay_look1.png / _2.png / _3.png ← 좌상단 LOOK 라벨
   ├─ flash.mov                  ← 2×2 RGBA 화이트 플래시 오버레이 (5.5KB)
   └─ refs/
      ├─ ref_v12face_v16fit.jpg      ← (v12 얼굴 클로즈업 | v16 핏 전신) 나란히 합성한 참조 이미지
      └─ v19_head_shrink_guide.png   ← 머리 20% 축소 합성 가이드 (v19 편집 입력)
```

---

## 3. 이미지 진화 노트 (v11 → v19)

오늘 하루 동안 같은 모델로 19번 반복하며 정리한 "왜 이렇게 됐는지" 기록입니다.

| 버전 | 파일 | 무엇을 했나 | 결과 |
|---|---|---|---|
| v1~v9 | (저장 안 함) | 정면 구도 → 로우앵글 → 허리·골반 라인 → 극슬림 `--edit` 시도 | 기존 사진 위 `--edit`은 원본 픽셀을 강하게 붙잡아 **3~5% 변화**에 그침 |
| v10 | — | **`--edit` 없이 완전 새로 생성** (무릎 높이 24mm 로우앵글, 초슬림 8.5등신, 오리지널 얼굴) | 비율이 확 달라짐 |
| v11 | `v11_final_model.png` | v10 얼굴·골반·다리 고정, 허리 잘록 + 상체 볼륨만 다듬음 | 마스터 후보 |
| v12 | `v12_look1~3` | v11 3벌 위에 "머리·얼굴 15% 축소" `--edit` | 실제로는 5~8%만 작아졌지만 **승인** → 릴스 v2 원본 |
| v13 | `v13_wide1~3` | v12 `look2` 위에 와이드 팬츠 3벌 `--edit` | 얼굴·비율 유지 OK. 10~20대 성수·연남·한남 감성 |
| v14 | `v14_musinsa1~3` | v12 `look2` 위에 무신사 3벌 디테일 `--edit` | **실패** — 원본 v12의 크롭/하이웨이스트 실루엣이 남아 무신사 특유의 극슬림 핏·긴 상의 기장·손등 덮는 소매·발등 덮는 밑단이 다 죽음 |
| v15 | `v15_true_fit.png` | v12 기반 버리고 **무신사 핏 키워드로 완전 새 생성** | 무신사 극슬림 비율·기장·핏 1:1 재현. 단, 차렷 자세 + 얼굴도 바뀜 |
| v16 | `v16_natural_pose.png` | v15에서 **포즈만** 콘트라포스토(짝다리·주머니 손)로 `--edit` | 포즈·핏 완벽, 여전히 얼굴이 v12가 아님 |
| v17 | `v17_v12face_v16fit.png` | **v12 얼굴 클로즈업 + v16 전신 핏을 좌우로 나란히 붙인 참조 이미지(`refs/ref_v12face_v16fit.jpg`)** 를 만들어 "얼굴은 왼쪽, 몸·핏·포즈는 오른쪽"으로 한 장 생성 | 얼굴 드리프트 해결 — v12 얼굴 + 무신사 핏·포즈가 한 장에 결합 |
| v18 | — | v17에 "머리 15% 축소" `--edit` | 얼굴·머리가 **2~4%만** 작아져 티가 안 남 |
| **v19** | **`v19_smallhead_true.png`** | **픽셀 단위로 머리 영역을 80%로 축소해 붙인 합성 가이드(`refs/v19_head_shrink_guide.png`)를 만든 뒤**, 모델에는 "머리 크기·위치 그대로 두고 **턱선·목·어깨에 닿은 머리카락·뒤 벽의 이음새만** 자연스럽게 블렌딩"만 요청 | **최종 승인** — 소두 9등신 + v12 얼굴 + 무신사 핏 + 콘트라포스토, 경계선·헤일로 없음 |

### 핵심 교훈 3가지
1. **`--edit`의 변화량 한계**: 이미지 모델은 편집 시 원본 픽셀을 강하게 유지합니다. 체형·비율·핏처럼 **실루엣을 크게 바꿔야 할 때는 `--edit`을 반복하지 말고 키워드로 새로 생성**하세요. (v9, v14, v18이 모두 여기서 막힘)
2. **얼굴 드리프트는 "나란히 합성 참조"로 잡습니다**: 새로 생성하면 얼굴이 바뀝니다. 원하는 얼굴 클로즈업과 원하는 몸/핏 전신을 **좌우 한 장에 붙여**(`refs/ref_v12face_v16fit.jpg`) "얼굴=왼쪽, 몸·핏·포즈=오른쪽"이라고 명시하면 둘 다 잡힙니다.
3. **머리 크기는 픽셀 합성 + 블렌딩만으로**: "머리를 15% 줄여줘"라는 말은 2~4% 효과밖에 없습니다. 머리 영역을 크롭해 **실제로 80%로 리사이즈**해 목 위에 살짝 낮게 붙이고(타원 마스크 + 가우시안 블러), 모델에는 **이음새 부위(턱·목·머리카락·벽)만 자연스럽게 칠해 달라**고 요청하면 9등신이 정확히 나옵니다. (`scripts/v19_head_shrink_guide.py`)

---

## 4. 재사용 프롬프트 (Muse · Midjourney · Flux · Gemini 등 어디서나)

핵심은 "키·몸무게"가 아니라 **체형 골격·옷 기장·신발 덮임 비율·자세**를 구체적으로 적는 것입니다.

### 4-1. 무신사 극슬림 9등신 핏 기본 블록 (v15 계열, 복붙용)
```text
Full-length editorial Korean fashion lookbook photograph matching the EXACT ultra-slender tall 9-head model proportions, silhouette, and garment drape of classic Musinsa indie lookbooks (very narrow delicate straight shoulders, prominent collarbone, long slender neck, very thin elongated arms and legs, tiny small head, flat straight narrow torso with zero boxy bulk).
Outfit: a LONG hip-length fitted rib-knit wide scoop/U-neck jersey top that COMPLETELY covers the stomach and drapes down OVER the low-rise waistband (NOT cropped, zero belly showing), peeking delicate lace camisole trim and thin shoulder straps inside the wide neckline; EXTRA-LONG sleeves falling completely past the wrists to cover most of the hands; a dark brown vintage leather belt with silver buckle worn VERY LOW and slouchy around the hips; ultra-baggy LOW-RISE vintage dirty-wash DOUBLE-KNEE distressed wide-flare denim jeans with front thigh panel stitching and torn knee holes, very long pooling hem almost completely covering the shoes so ONLY the tiny pointed tips of tan suede heels peek out.
Minimalist clean Seoul off-white concrete gallery backdrop, soft natural diffused daylight, straight-on full-body framing showing head to shoes, zero text, zero brand logos, no watermark
```
(부정 키워드가 필요한 도구라면: `NOT athletic, NOT curvy-cropped, NOT boxy, no crop top, no high waist`)

### 4-2. 자연스러운 포즈 전환 블록 (v16 계열, `--edit`용)
```text
Keep the EXACT ultra-slender tall 9-head Korean model body proportions, delicate shoulders, collarbone, LONG hip-length jersey top with lace camisole trim and extra-long sleeves covering her hands, low-slung leather belt, slouchy LOW-RISE distressed double-knee wide-flare jeans, and pointed suede boot tips completely unchanged.
Change ONLY her stiff straight-on standing pose into a super natural, effortless candid Instagram fashion pose: gently shift her weight onto one leg (soft natural contrapposto hip curve, one knee slightly bent forward), tuck one hand casually into her low-rise front jeans pocket while the other arm hangs loosely with her fingers lightly resting near her thigh, subtle relaxed three-quarter shoulder angle, slight chin tilt with a calm effortless cool expression and a soft natural breeze gently moving her long wavy black hair.
Keep the minimalist sunlit concrete Seoul backdrop, natural candid daylight photography, zero text, zero logos, no watermark
```

### 4-3. 얼굴 고정 합성 레시피 (v17)
1. 왼쪽: 원하는 얼굴의 가로 타이트 크롭(머리카락 포함), 오른쪽: 원하는 몸·핏 전신 — 흰 캔버스에 나란히 붙여 `ref_v12face_v16fit.jpg` 같은 참조 이미지 1장을 만듭니다.
2. `images --edit ref.jpg`로 아래 프롬프트 실행:
```text
Create a SINGLE seamless vertical 9:16 editorial Korean fashion lookbook photograph (NOT a collage, NOT split-screen, just one clean full-body photo of ONE woman standing on the minimalist off-white concrete Seoul studio backdrop from the RIGHT side of this reference).
Copy the EXACT ultra-slender 9-head body proportions, delicate narrow shoulders, prominent collarbone, outfit, and exact effortless contrapposto pose from the RIGHT woman.
Replace ONLY her head/face and hair texture with the EXACT face, eyes, nose, lips, soft blush, and wavy glossy black hair of the Korean woman shown in the LEFT close-up portrait — scaled small to match the RIGHT woman's tiny small-face 9-head head-to-body ratio.
Seamless natural neck lighting, realistic daylight photography, zero text, zero logos, no split screen
```

### 4-4. 소두 9등신 마무리 (v19)
1. `scripts/v19_head_shrink_guide.py` 로 머리 영역을 80%로 줄여 목 위에 살짝 낮게 붙인 가이드 이미지를 만듭니다.
2. 가이드를 `--edit` 입력으로 넣고 블렌딩만 요청:
```text
Keep the exact smaller head scale (about 20 percent smaller than normal, authentic tiny small-face Korean 9-head editorial proportion) and the exact lower neck/head placement shown in this guide image.
Seamlessly blend and paint ONLY the transition area around her chin, slender neck, lower jawline, wavy black hair resting on her shoulders, and clean off-white wall behind her hair so there are zero editing seams, zero blurred halos, and completely natural studio daylight photography.
Keep her exact facial features (eyes, nose, lips, blush), outfit, accessories, and exact contrapposto pose completely unchanged. Zero text, zero logos, no watermark
```

### 4-5. 착장만 바꿀 때 (v13 · v14 계열, `--edit`)
```text
Keep the EXACT same Korean woman face, small-face proportion, long glossy wavy black hair, low-angle framing, slender waist/hip line, and pose from this image unchanged.
Change her outfit completely to: <원하는 착장 디테일을 구체적으로 — 소재·기장·소매 길이·허리 높이·밑단이 신발을 얼마나 덮는지까지>.
Background: <장소·조명>, vertical 9:16 candid Instagram photo, zero text, zero brand logos, no watermark
```
- 무신사 3벌 예시 키워드
  - **그런지/레이스 레이어드 (LOOK1)**: olive-charcoal V-neck wrap-front jersey top + gray lace camisole trim + extra-long flared sleeves covering the backs of her hands + dark brown leather waist belt worn low + ultra-wide low-rise dirty-wash dark-indigo double-knee distressed jeans + pointed tan suede boots
  - **밀레니얼 인디 (LOOK2)**: slouchy heather-gray wide boat-neck long-sleeve jersey tee with exposed seam stitching + subtle dark floral print near lower left hem + extra-long sleeves + half-tucked into baggy mid-wash blue paneled-stitch wide-leg straight jeans with curved knee seams + minimal black flat leather sandals
  - **발레코어 슬림 (LOOK3)**: fitted beige-cream draped scoop-neck long-sleeve jersey top with front rushing + cream lace trim on extra-long cuffs and curved hem + thin black camisole strap + fitted black ribbed knit micro shorts + sheer black tights + minimal black flat shoes

### 4-6. 움직이는 클립 모션 프롬프트 (videos `--image ... --duration 4 --aspect-ratio 9:16`)
- **LOOK1 (핑크 셋업)**: 가로수길을 걸어오며 말차 라떼를 살짝 들어 빨대에 입을 대고, 반대 손엔 화이트 헤드폰을 흔들며, 머리카락을 만지고 자연스레 미소. handheld iPhone street-reel feel, no text/music
- **LOOK2 (그레이 니트)**: 화이트 브릭 벽 앞에서 폰을 한번 내려다본 뒤 고개를 들어 웃고, 무게중심을 옮기며 머리를 귀 뒤로 넘김, natural sunlit shadows, no text/music
- **LOOK3 (퍼 카라 코트)**: 압구정 인도를 걸으며 폰을 내리고 숄더백 스트랩을 고쳐 잡고, 고개를 살짝 기울여 밝게 미소, hair swaying in crisp winter breeze, no text/music
- **v3(무신사)용 예시**: ① 한 손은 로우라이즈 진 주머니에, 다른 손으로 흑발 웨이브를 쇄골 위로 쓸어 넘기며 미소 ② 콘크리트 벽 앞에서 무게중심 이동 + 와이드 데닝이 살짝 흔들리는 자연스러운 반걸음 ③ 베이지 레이스 소매 끝을 손끝으로 정리하며 고개를 살짝 기울여 미소

---

## 5. 최종 릴스 `video/ai_lookbook_reel_v2_final.mp4`

| 항목 | 값 |
|---|---|
| 해상도·프레임 | 1080×1920 (9:16), 30fps, 360프레임, **12.000초** |
| 코덱 | H.264 High · yuv420p · bt709 (tv range), CRF 21 preset slow, ~9.1 Mbps |
| 오디오 | AAC LC 128k, 48kHz 스테레오, 정확히 12.000초 |
| 크기 | 13,875,490 bytes = **13.88MB (13.23MiB)** — 인스타그램 릴스 15MB 한도 통과, faststart |
| 구성 | LOOK1 0.0–4.0s (핑크 후디·말차 라떼, 가로수길) → LOOK2 4.0–8.0s (그레이 니트·빈티지 진, 화이트 브릭 카페) → LOOK3 8.0–12.0s (아이보리 퍼 카라 코트, 압구정) — 원본 v12 3장 |
| 전환 | 4.0s·8.0s 화이트 플래시(피크 알파 0.92, ±0.15s 램프), BGM 8분음표 박자(0.333s)에 컷 정렬 |
| 자막 | 상단 흰 둥근 박스 와인색(#681C1F) 2줄 `POV : 이렇게 입으려고` / `겨울만 기다린 나 ❄️` — 폰트 58px, 박스 617×153, y=100~253 (머리 꼭대기와 최소 12~20px 여유, 겹침 없음) |
| 라벨 | 좌상단 x=66, y=372 흰색 `LOOK1`/`LOOK2`/`LOOK3` + 검은 그림자 |
| BGM | `lookbook_bgm.mp3`의 2.912–14.912초 구간. 0.3s 페이드인, 11.4s부터 0.6s 페이드아웃, volume -0.3dB + alimiter(limit=0.75) → **-15.0 LUFS**, 트루피크 -1.5 dBTP, 클리핑 0 |
| 검증 | blackdetect 0건, freezedetect 0건, 두부(□) 글리프 0건. 검증컷 `video/lookbook_v2f_check_1~3.jpg` (2.0s / 6.0s / 10.0s) |

---

## 6. 재현 방법

스크립트는 작업 당시 워크스페이스 루트 기준 상대경로(`downloads/...`, `work_lookbook/...`)로 쓰여 있습니다.
그대로 재실행하려면 저장소가 아닌 작업 워크스페이스에서 `work_lookbook/`에 스크립트를 두고 `downloads/`에 클립 3개(`lookbook_v2f_clip_1~3.mp4`)와 `lookbook_bgm.mp3`를 둔 뒤 실행하세요.

```bash
# 1) 오버레이(캡션 2줄 + 눈송이) 생성 — work_lookbook/overlay_caption_v2f.png
python3 work_lookbook/make_overlays_v2f.py

# 2) 화이트 플래시 오버레이 생성 — work_lookbook/flash.mov (이미 저장소에 포함)
python3 work_lookbook/make_flash.py

# 3) 최종 조립 (CRF 인자는 생략 시 18, 최종본은 21)
bash work_lookbook/build_reel_v2f.sh 21
```

### 폰트 (오버레이 PNG에 이미 렌더되어 있어 재실행 시에만 필요)
- 한글 캡션: `/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf` (Noto Sans CJK KR, OFL)
- 컬러 눈송이 ❄️: `/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf` (Noto Color Emoji, OFL — 109px 비트맵 스트라이크로 렌더 후 리사이즈)
- LOOK 라벨: `/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf` (Liberation Sans, OFL)

### 조립 시 주의사항
- ffmpeg의 `fade` 필터를 체인하면 페이드 후 프레임이 흰색으로 고정되는 문제가 있어, 화이트 플래시는 별도 RGBA 오버레이 영상(`flash.mov`)으로 처리했습니다.
- 같은 디자인의 v1용 캡션(`overlay_caption.png`, 폰트 68px, 박스 y=148~342)은 v12 클립에서 머리카락과 겹쳐서, v2f에서는 폰트 58px·박스 y=100~253으로 새로 만들었습니다.

---

## 7. 다음 할 일 (TODO)

- [ ] **v19 마스터에 무신사 LOOK2·LOOK3 입히기** — `v19_smallhead_true.png`를 `--edit` 베이스로, 얼굴·머리 크기·극슬림 체형·콘트라포스토·콘크리트 배경은 고정하고
  - LOOK2: 그레이 보트넥 루즈 저지 티 + 절개 스티치 와이드 데님
  - LOOK3: 베이지 셔링 레이스 긴팔 + 블랙 니트 숏츠 + 시스루 타이츠
  (별도 작업으로 진행 중 — 완료되면 이 폴더에 `ai_lookbook_v19_look2_*.png`, `ai_lookbook_v19_look3_*.png`로 추가)
- [ ] **릴스 v3 제작** — v19 3벌로 4초 클립 3개 → 위 `build_reel_v2f.sh` 방식 그대로 12초 조립 (캡션 겹침 여부는 새 클립 머리 위치 실측 후 조정)
- [ ] v14 무신사 3벌은 v12 기반이라 핏이 무신사 원본과 다름 — 참고용으로만 남기고 최종 채택하지 않음
