#!/usr/bin/env bash
# Assemble the v2f (v12 model) AI lookbook reel:
#   3 x 4s clips -> 1080x1920 30fps 12.00s, caption + LOOK1-3 labels + white flash
#   at 4.0s/8.0s, BGM slice 2.912-14.912s (-15 LUFS, no clipping)
# Usage: bash work_lookbook/build_reel_v2f.sh [crf]
set -euo pipefail
cd "$(dirname "$0")/.."

CRF="${1:-18}"
OUT="downloads/ai_lookbook_reel_v2_final.mp4"

ffmpeg -y -hide_banner -v error \
  -i downloads/lookbook_v2f_clip_1.mp4 \
  -i downloads/lookbook_v2f_clip_2.mp4 \
  -i downloads/lookbook_v2f_clip_3.mp4 \
  -i work_lookbook/overlay_caption_v2f.png \
  -i work_lookbook/overlay_look1.png \
  -i work_lookbook/overlay_look2.png \
  -i work_lookbook/overlay_look3.png \
  -i work_lookbook/flash.mov \
  -i downloads/lookbook_bgm.mp3 \
  -filter_complex "
    [0:v]scale=1080:1920:flags=lanczos,fps=30,trim=end_frame=120,setpts=PTS-STARTPTS[v0];
    [1:v]scale=1080:1920:flags=lanczos,fps=30,trim=end_frame=120,setpts=PTS-STARTPTS[v1];
    [2:v]scale=1080:1920:flags=lanczos,fps=30,trim=end_frame=120,setpts=PTS-STARTPTS[v2];
    [v0][v1][v2]concat=n=3:v=1:a=0,setsar=1[vcat];
    [7:v]scale=1080:1920:flags=neighbor,format=rgba,setpts=PTS-STARTPTS[fl];
    [vcat][fl]overlay=0:0:format=auto[vf];
    [vf][3:v]overlay=0:0:format=auto[vc];
    [vc][4:v]overlay=0:0:format=auto:enable='lt(t,4)'[vl1];
    [vl1][5:v]overlay=0:0:format=auto:enable='gte(t,4)*lt(t,8)'[vl2];
    [vl2][6:v]overlay=0:0:format=auto:enable='gte(t,8)'[vl3];
    [vl3]format=yuv420p,setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv[vout];
    [8:a]atrim=start=2.912:end=14.912,asetpts=PTS-STARTPTS,afade=t=in:st=0:d=0.3,afade=t=out:st=11.4:d=0.6,volume=-0.3dB,alimiter=limit=0.75:level=false,aresample=48000[aout]
  " \
  -map "[vout]" -map "[aout]" \
  -c:v libx264 -profile:v high -pix_fmt yuv420p -crf "$CRF" -preset slow \
  -r 30 -g 60 -x264-params keyint=60:min-keyint=30 \
  -color_primaries bt709 -color_trc bt709 -colorspace bt709 -color_range tv \
  -c:a aac -b:a 128k -ar 48000 -ac 2 \
  -t 12 -movflags +faststart \
  "$OUT"

echo "built $OUT (crf $CRF)"
ls -la "$OUT"
