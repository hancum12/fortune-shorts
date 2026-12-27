"""Staged assembly: normalize cuts -> concat -> overlay batches -> final mux."""
import json, os, subprocess, sys, shutil

ROOT = "/workspace/work_xmas_ghibli"
W, H, FPS = 1080, 1920, 30
FINAL = "--final" in sys.argv
WORK = f"{ROOT}/build"
os.makedirs(WORK, exist_ok=True)

CUTS = [
    ("c1", 0, 198), ("c2", 198, 452), ("c3", 452, 580), ("c4", 580, 741),
    ("c5", 741, 894), ("c6", 894, 1100), ("c7", 1100, 1256), ("c8", 1256, 1498),
    ("c9", 1498, 1576), ("c10", 1576, 1668), ("c11", 1668, 1789),
]
PLACEHOLDER_IMG = {
    "c9": f"{ROOT}/img/c9_handle.png", "c10": f"{ROOT}/img/c10_door_open.png", "c11": f"{ROOT}/img/c11_blanket.png",
}
TOTAL = CUTS[-1][2] / FPS  # 59.633


def run(cmd, label):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print(f"!! FAIL {label} rc={p.returncode}")
        print("\n".join(p.stderr.splitlines()[-15:]))
        sys.exit(1)


def probe_frames(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return int(out) if out.isdigit() else 0

# ---------- Stage 1: normalize each cut ----------
missing = []
segs = []
for i, (key, f0, f1) in enumerate(CUTS):
    need = f1 - f0
    seg = f"{WORK}/seg_{i:02d}.mp4"
    segs.append(seg)
    clip = f"{ROOT}/clips/{key}.mp4"
    has_clip = os.path.exists(clip) and probe_frames(clip) > 0
    if has_clip:
        src_frames24 = probe_frames(clip)
        avail = round(src_frames24 * FPS / 24)
        pre = f"setpts=PTS*{need/avail:.5f}," if avail < need else ""
        vf = f"{pre}fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1,trim=end_frame={need},setpts=PTS-STARTPTS,format=yuv420p"
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "1", "-i", clip,
             "-vf", vf, "-an", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "12",
             "-g", "30", "-bf", "2", "-pix_fmt", "yuv420p", "-video_track_timescale", "30000", seg], f"seg {key}")
    else:
        missing.append(key)
        dur = need / FPS
        vf = (f"scale=1180:2098:flags=lanczos,crop={W}:{H}:x='(in_w-out_w)*min(t/{dur:.3f},1)':y='(in_h-out_h)*min(t/{dur:.3f},1)*0.35',"
              f"fps={FPS},setsar=1,trim=end_frame={need},setpts=PTS-STARTPTS,format=yuv420p")
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "1", "-loop", "1", "-framerate", str(FPS),
             "-t", f"{dur+0.3:.3f}", "-i", PLACEHOLDER_IMG[key], "-vf", vf, "-an", "-r", str(FPS),
             "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-g", "30", "-bf", "2", "-pix_fmt", "yuv420p",
             "-video_track_timescale", "30000", seg], f"placeholder {key}")
print("stage1 done; missing:", missing)

# ---------- Stage 2: concat (stream copy) ----------
lst = f"{WORK}/concat_list.txt"
with open(lst, "w") as f:
    for s in segs:
        f.write(f"file '{s}'\n")
base = f"{WORK}/base.mp4"
run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
     "-c", "copy", base], "concat")
nf = probe_frames(base)
print("stage2 concat frames:", nf, "expected", CUTS[-1][2])

# ---------- Stage 3: overlay batches of 4 ----------
manifest = json.load(open(f"{ROOT}/overlays/manifest.json"))
FADE_TYPES = {"title", "card", "next_caption"}
BATCH = 4
cur = base
for b in range(0, len(manifest), BATCH):
    batch = manifest[b:b + BATCH]
    inputs = ["-i", cur]
    fl = []
    vprev = "0:v"
    for j, m in enumerate(batch):
        t0, t1 = m["t0"], m["t1"]
        dur = t1 - t0 + 0.15
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", f"{ROOT}/overlays/{m['file']}"]
        idx = j + 1
        if m["type"] in FADE_TYPES:
            fd = 0.35
            f = f"format=rgba,fade=t=in:st=0:d={fd}:alpha=1,fade=t=out:st={dur-fd-0.05:.3f}:d={fd}:alpha=1,"
        else:
            f = "format=rgba,"
        fl.append(f"[{idx}:v]{f}setpts=PTS+{t0}/TB[ov{j}]")
        fl.append(f"[{vprev}][ov{j}]overlay=0:0:eof_action=pass:enable='between(t,{t0},{t1})'[v{j}]")
        vprev = f"v{j}"
    out = f"{WORK}/ov_{b//BATCH:02d}.mp4"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "1", "-filter_complex_threads", "1"] + inputs + [
        "-filter_complex", ";".join(fl), "-map", f"[{vprev}]", "-an", "-r", str(FPS),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "13", "-g", "30", "-bf", "2", "-pix_fmt", "yuv420p",
        "-video_track_timescale", "30000", "-t", f"{TOTAL:.3f}", out]
    run(cmd, f"overlay batch {b//BATCH}")
    print("batch", b // BATCH, "ok", probe_frames(out))
    cur = out

# ---------- Stage 4: final encode with fade + audio ----------
out = f"{ROOT}/preview_assembly.mp4" if not FINAL else "/workspace/downloads/xmas_gift_ep1_1_ghibli.mp4"
assert (not missing) or (not FINAL), f"missing clips: {missing}"
AUDIO = f"{ROOT}/audio_v2/mix_final.wav"
FFPS = 15  # 클래식 손그림 2D 느낌: 최종본은 15fps
cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "1",
       "-i", cur, "-i", AUDIO,
       "-filter_complex",
       f"[0:v]fade=t=in:st=0:d=0.5,fade=t=out:st={TOTAL-0.7:.3f}:d=0.7,fps={FFPS},format=yuv420p[v];"
       f"[1:a]aresample=48000,aformat=channel_layouts=stereo[a]",
       "-map", "[v]", "-map", "[a]",
       "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-maxrate", "1650k", "-bufsize", "3300k",
       "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.2", "-r", str(FFPS), "-g", "30",
       "-c:a", "aac", "-b:a", "96k", "-ar", "48000",
       "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", out]
run(cmd, "final encode")
print("DONE", out, os.path.getsize(out))
