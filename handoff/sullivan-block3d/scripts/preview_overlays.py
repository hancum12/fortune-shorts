import json, subprocess, sys
from PIL import Image

ROOT = "/workspace/work_sullivan_block"
cuts = json.load(open(f"{ROOT}/cuts.json"))
FPS = cuts["fps"]
man = json.load(open(f"{ROOT}/overlays/manifest.json"))


def frame_at(t):
    f = int(round(t * FPS))
    for c in cuts["cuts"]:
        if c["f0"] <= f < c["f1"]:
            clip = f"{ROOT}/clips/{c['key']}.mp4"
            src_dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", clip],
                                           capture_output=True, text=True).stdout)
            src_n = float(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "csv=p=0", clip],
                                         capture_output=True, text=True).stdout)
            # map output frame -> source time (stretch if clip shorter than cut)
            cut_dur = (c["f1"] - c["f0"]) / FPS
            src_t = ((f - c["f0"]) / FPS) / cut_dur * (src_n / 24.0)
            src_t = min(max(src_t, 0.05), src_n / 24.0 - 0.08)
            out = f"{ROOT}/qa/_pf_{c['key']}_{f}.jpg"
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", f"{src_t:.3f}", "-i", clip, "-frames:v", "1",
                            "-vf", "scale=1080:1920:flags=lanczos", out], check=True)
            return Image.open(out).convert("RGBA")
    raise ValueError(t)


def comp(t, w=360, h=640):
    im = frame_at(t)
    for m in man:
        if m["t0"] <= t <= m["t1"]:
            ov = Image.open(f"{ROOT}/overlays/{m['file']}").convert("RGBA")
            im.alpha_composite(ov)
    return im.convert("RGB").resize((w, h), Image.LANCZOS)


if __name__ == "__main__":
    times = [float(x) for x in sys.argv[1:]] or [2.0, 9.5, 12.5, 18.0, 22.5, 34.8, 37.2, 55.2, 70.5, 83.0, 88.0]
    cols = 4
    rows = (len(times) + cols - 1) // cols
    sheet = Image.new("RGB", (360 * cols, 640 * rows), (30, 30, 30))
    for i, t in enumerate(times):
        im = comp(t)
        sheet.paste(im, ((i % cols) * 360, (i // cols) * 640))
    sheet.save(f"{ROOT}/qa/overlay_preview.jpg", quality=88)
    print("saved", sheet.size, times)
