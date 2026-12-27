"""Assemble the 1-1 short: cuts + overlays + audio mix -> final mp4."""
import json, os, subprocess, sys, math

W, H, FPS = 1080, 1920, 30
ROOT = "/workspace/work_xmas_ghibli"
FINAL = "--final" in sys.argv

# (clip key, start frame, end frame)  exact 30fps frame counts
CUTS = [
    ("c1", 0, 198), ("c2", 198, 452), ("c3", 452, 580), ("c4", 580, 741),
    ("c5", 741, 894), ("c6", 894, 1100), ("c7", 1100, 1256), ("c8", 1256, 1498),
    ("c9", 1498, 1576), ("c10", 1576, 1668), ("c11", 1668, 1789),
]
PLACEHOLDER_IMG = {
    "c9": f"{ROOT}/img/c9_handle.png", "c10": f"{ROOT}/img/c10_door_open.png", "c11": f"{ROOT}/img/c11_blanket.png",
}

def probe_dur(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return int(out) if out.isdigit() else 0

manifest = json.load(open(f"{ROOT}/overlays/manifest.json"))
inputs = []
filters = []
vlabels = []
missing = []
n_in = 0

def add_input(args):
    global n_in
    inputs.extend(args)
    n_in += 1
    return n_in - 1

# ---- cuts ----
for i, (key, f0, f1) in enumerate(CUTS):
    need = f1 - f0
    clip = f"{ROOT}/clips/{key}.mp4"
    if os.path.exists(clip) and probe_dur(clip) > 0:
        idx = add_input(["-i", clip])
        avail = round(probe_dur(clip) * FPS / 24)  # source is 24fps
        if avail < need:
            factor = need / avail
            pre = f"setpts=PTS*{factor:.5f},"
        else:
            pre = ""
        filters.append(f"[{idx}:v]{pre}fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1,trim=end_frame={need},setpts=PTS-STARTPTS[c{key}]")
    else:
        missing.append(key)
        idx = add_input(["-loop", "1", "-framerate", str(FPS), "-t", f"{need/FPS + 0.2:.3f}", "-i", PLACEHOLDER_IMG[key]])
        dur = need / FPS
        filters.append(
            f"[{idx}:v]scale=1180:2098:flags=lanczos,crop={W}:{H}:x='(in_w-out_w)*min(t/{dur:.3f},1)':y='(in_h-out_h)*min(t/{dur:.3f},1)*0.35',"
            f"fps={FPS},setsar=1,trim=end_frame={need},setpts=PTS-STARTPTS[c{key}]")
    vlabels.append(f"[c{key}]")

filters.append("".join(vlabels) + f"concat=n={len(vlabels)}:v=1:a=0[base]")

# ---- overlays ----
cur = "base"
FADE_TYPES = {"title", "card"}
for j, m in enumerate(manifest):
    t0, t1 = m["t0"], m["t1"]
    dur = t1 - t0 + 0.15
    idx = add_input(["-loop", "1", "-framerate", str(FPS), "-t", f"{dur:.3f}", "-i", f"{ROOT}/overlays/{m['file']}"])
    use_fade = m["type"] in FADE_TYPES or m["type"] == "next_caption"
    if use_fade:
        fd = 0.35
        f = f"format=rgba,fade=t=in:st=0:d={fd}:alpha=1,fade=t=out:st={dur - fd - 0.05:.3f}:d={fd}:alpha=1,"
    else:
        f = "format=rgba,"
    filters.append(f"[{idx}:v]{f}setpts=PTS+{t0}/TB[ov{j}]")
    filters.append(f"[{cur}][ov{j}]overlay=0:0:eof_action=pass:enable='between(t,{t0},{t1})'[v{j}]")
    cur = f"v{j}"

TOTAL = CUTS[-1][2] / FPS  # 59.633
filters.append(f"[{cur}]fade=t=in:st=0:d=0.5,fade=t=out:st={TOTAL-0.7:.3f}:d=0.7,format=yuv420p[vout]")

# ---- audio ----
aud = add_input(["-i", f"{ROOT}/audio/mix_final.wav"])
filters.append(f"[{aud}:a]aresample=48000,aformat=channel_layouts=stereo[aout]")

out = f"{ROOT}/preview_assembly.mp4" if not FINAL else f"/workspace/downloads/xmas_gift_ep1_1_ghibli.mp4"
assert len(missing) == 0 or not FINAL, f"missing clips for final: {missing}"
cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "warning", "-threads", "1", "-filter_complex_threads", "1"] + inputs + [
    "-filter_complex", ";".join(filters),
    "-map", "[vout]", "-map", "[aout]",
    "-c:v", "libx264", "-preset", "medium", "-crf", "22", "-maxrate", "1700k", "-bufsize", "3400k",
    "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.2", "-r", str(FPS), "-g", "60",
    "-c:a", "aac", "-b:a", "96k", "-ar", "48000",
    "-t", f"{TOTAL:.3f}", "-movflags", "+faststart", out]
print("missing clips:", missing)
print("running ffmpeg… output:", out)
p = subprocess.run(cmd, capture_output=True, text=True)
print(p.stderr[-6000:])
print("exit", p.returncode, "size", os.path.getsize(out) if os.path.exists(out) else None)
