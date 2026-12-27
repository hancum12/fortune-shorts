"""Staged assembly for the Sullivan 90s block-toy short: normalize cuts -> concat -> overlay batches -> final mux."""
import json, os, subprocess, sys

ROOT = "/workspace/work_sullivan_block"
W, H, FPS = 1080, 1920, 15
WORK = f"{ROOT}/build"
os.makedirs(WORK, exist_ok=True)

CUTDATA = json.load(open(f"{ROOT}/cuts.json"))
CUTS = [(c["key"], c["f0"], c["f1"]) for c in CUTDATA["cuts"]]
TOTAL_F = CUTDATA["total_frames"]
TOTAL = TOTAL_F / FPS  # 90.0

FINAL = "--final" in sys.argv
args = dict(a.split("=") for a in sys.argv[1:] if "=" in a)
VMAX = args.get("vmax", "1150k")
VBUF = args.get("vbuf", "2300k")
CRF = args.get("crf", "23")
OUTPATH = args.get("out", f"{ROOT}/preview_assembly.mp4")
if FINAL:
    OUTPATH = "/workspace/downloads/sullivan_block3d_90s.mp4"


def run(cmd, label):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        print(f"!! FAIL {label} rc={p.returncode}")
        print("\n".join(p.stderr.splitlines()[-20:]))
        sys.exit(1)


def probe_frames(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return int(out) if out.isdigit() else 0


def probe_fps(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=r_frame_rate",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    a, b = out.split("/")
    return float(a) / float(b)


# ---------- Stage 1: normalize each cut to 1080x1920 @15fps ----------
segs = []
for i, (key, f0, f1) in enumerate(CUTS):
    need = f1 - f0
    seg = f"{WORK}/seg_{i:02d}.mp4"
    segs.append(seg)
    clip = f"{ROOT}/clips/{key}.mp4"
    src_n = probe_frames(clip)
    src_fps = probe_fps(clip)
    avail = round(src_n * FPS / src_fps)
    pre = f"setpts=PTS*{need / avail:.6f}," if avail < need else ""
    vf = (f"{pre}fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1,trim=end_frame={need},"
          f"setpts=PTS-STARTPTS,format=yuv420p")
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2", "-i", clip,
         "-vf", vf, "-an", "-r", str(FPS), "-c:v", "libx264", "-preset", "veryfast", "-crf", "12",
         "-g", "30", "-bf", "2", "-pix_fmt", "yuv420p", "-video_track_timescale", "15000", seg], f"seg {key}")
    print(f"seg {i:02d} {key}: src {src_n}f@{src_fps:.2f} -> avail15 {avail} need {need} {'STRETCH' if avail < need else ''}")

# ---------- Stage 2: concat (stream copy) ----------
lst = f"{WORK}/concat_list.txt"
with open(lst, "w") as f:
    for s in segs:
        f.write(f"file '{s}'\n")
base = f"{WORK}/base.mp4"
run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
     "-c", "copy", base], "concat")
nf = probe_frames(base)
print("stage2 concat frames:", nf, "expected", TOTAL_F)

# ---------- Stage 3: overlay batches of 4 ----------
manifest = json.load(open(f"{ROOT}/overlays/manifest.json"))
FADE_TYPES = {"title", "badge", "reveal", "dialog", "dialog_big"}
BATCH = 4
cur = base
for b in range(0, len(manifest), BATCH):
    batch = manifest[b:b + BATCH]
    inputs = ["-i", cur]
    fl = []
    vprev = "0:v"
    for j, m in enumerate(batch):
        t0, t1 = m["t0"], m["t1"]
        dur = t1 - t0 + 0.25
        inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", f"{ROOT}/overlays/{m['file']}"]
        idx = j + 1
        if m["type"] in FADE_TYPES:
            fd = 0.18
            f = f"format=rgba,fade=t=in:st=0:d={fd}:alpha=1,fade=t=out:st={dur - fd - 0.05:.3f}:d={fd}:alpha=1,"
        else:
            f = "format=rgba,"
        fl.append(f"[{idx}:v]{f}setpts=PTS+{t0}/TB[ov{j}]")
        fl.append(f"[{vprev}][ov{j}]overlay=0:0:eof_action=pass:enable='between(t,{t0},{t1})'[v{j}]")
        vprev = f"v{j}"
    out = f"{WORK}/ov_{b // BATCH:02d}.mp4"
    cmd = (["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2", "-filter_complex_threads", "2"] + inputs +
           ["-filter_complex", ";".join(fl), "-map", f"[{vprev}]", "-an", "-r", str(FPS),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "12", "-g", "30", "-bf", "2", "-pix_fmt", "yuv420p",
            "-video_track_timescale", "15000", "-t", f"{TOTAL:.3f}", out])
    run(cmd, f"overlay batch {b // BATCH}")
    print("batch", b // BATCH, "ok", probe_frames(out))
    cur = out

# ---------- Stage 4: final encode with fade + audio ----------
AUDIO = f"{ROOT}/audio/mix_final.wav"
cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-threads", "2",
       "-i", cur, "-i", AUDIO,
       "-filter_complex",
       f"[0:v]fade=t=in:st=0:d=0.5,fade=t=out:st={TOTAL - 0.6:.3f}:d=0.6,fps={FPS},format=yuv420p[v];"
       f"[1:a]aresample=48000,aformat=channel_layouts=stereo[a]",
       "-map", "[v]", "-map", "[a]",
       "-c:v", "libx264", "-preset", "medium", "-crf", CRF, "-maxrate", VMAX, "-bufsize", VBUF,
       "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.2", "-r", str(FPS), "-g", "30",
       "-c:a", "aac", "-b:a", "96k", "-ar", "48000",
       "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", OUTPATH]
run(cmd, "final encode")
print("DONE", OUTPATH, os.path.getsize(OUTPATH))
