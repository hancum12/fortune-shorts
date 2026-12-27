# 설리번 선생님 90초 블록형 3D 실화 쇼츠 — QA 기록

## 최종 산출물
- `downloads/sullivan_block3d_90s.mp4` — 1080×1920, 15fps, H.264 High 4.2 yuv420p, AAC 48k stereo 96k, 90.000s, 1350 frames, 14,177,074 bytes (14.18MB), faststart(moov before mdat)
- `downloads/sullivan_check_1.jpg` (2.0s) ~ `sullivan_check_5.jpg` (84.5s)

## ffprobe
- video: h264 High L4.2, 1080x1920, yuv420p, 15/1 fps, 1350 frames, 90.000s, 1,157,459 bps
- audio: aac LC, 48000 Hz, stereo, 98,605 bps, 90.000s
- container: 1,260,240 bps total

## 검수
- blackdetect (d=0.1, pix_th=0.10): 0건
- freezedetect (n=-50dB d=1.0): 0건 / (n=-60dB d=0.5): 0건
- ebur128: Integrated -17.3 LUFS, LRA 2.9 LU, True peak -2.8 dBFS
- astats: Peak -2.79 dBFS, RMS -20.33 dB, Flat factor 0.000000, NaN/Inf 0 (클리핑 0건)
- 목소리 20줄 전부 최종 오디오에 존재, 타임라인 대비 onset 일치(리드 0.50s)
- BGM: 발화 중 보이스 대비 -21dB 덕킹, 무발화 구간 +6dB, 도입 0.8s 페이드인, 엔딩 1.5s 페이드아웃

## 구성 (컷 14개, 전부 I2V 영상)
| 컷 | 구간(초) | 내용 |
|---|---|---|
| c1_hook | 0.00–6.47 | 훅: 블록 마을을 걷는 10살 애니 (타이틀 '반전 실화! 이 소녀는 누구?') |
| c2_arrive | 6.47–14.67 | 1876년: 동생 지미와 벽돌집 도착 (배지 1876년) |
| c3_star | 14.67–20.13 | 촛불 방, 별을 바라보는 혼자 남은 애니 |
| c4_hug | 20.13–24.40 | 매기 이모가 꼬옥 안아 줌 |
| c5_library | 24.40–29.73 | 작은 도서관에서 친구들이 책을 읽어 줌 |
| c6_whisper | 29.73–36.40 | 앞이 안 보이는 남자아이 친구(민트 셔츠·멜빵)의 속삭임 — 친구 목소리(ko-kr-assistant-5, 남성)에 맞춰 남자아이로 그림 |
| c7_idea | 36.40–40.73 | 머리 위 노란 별·전구 반짝 |
| c8_follow | 40.73–49.67 | 1880년: 양복 아저씨들 뒤를 총총 따라가는 14살 애니 (배지 1880년) |
| c9_shout | 49.67–56.47 | 손을 번쩍 들고 외침 “저, 학교에 가고 싶습니다!” |
| c10_smile | 56.47–60.40 | 놀란 아저씨들이 따뜻하게 미소 |
| c11_grad | 60.40–69.33 | 20살, 퍼킨스 맹학교 수석 졸업 |
| c12_letter | 69.33–75.07 | 1887년: 편지 받은 애니 (배지 1887년) |
| c13_hand | 75.07–80.07 | 마당 우물가, 7살 헬렌의 손을 잡음 |
| c14_water | 80.07–90.00 | 시원한 물, 활짝 웃는 헬렌 + 반전 자막 |

## 자산
- 기준 시트: `work_sullivan_block/img/ref_chars.png` (+ 개별 크롭 ref_child_annie / ref_adult_annie / ref_maggie / ref_helen .png)
- 키프레임 14장: `work_sullivan_block/img/c*.png`
- I2V 클립 14개(720x1280, 24fps): `work_sullivan_block/clips/c*.mp4`
- 내레이션 20줄: `work_sullivan_block/audio/*.mp3`, `timeline.json`
- BGM: `work_sullivan_block/audio/bgm.mp3` (96.5s, 보컬 없음)
- 믹스: `work_sullivan_block/audio/mix_final.wav` (-17.3 LUFS, TP -2.9 dBFS)
- 오버레이 30장 + manifest: `work_sullivan_block/overlays/`
