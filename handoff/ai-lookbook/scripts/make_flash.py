#!/usr/bin/env python3
"""Create a tiny 2x2 RGBA 'white flash' overlay video (30fps, 360 frames = 12.0s).
Alpha ramps 0 -> 0.92 -> 0 over 0.15s before/after the two cut points (t=4.0s, t=8.0s)."""
import subprocess

FPS = 30
N = 360
CUTS = (4.0, 8.0)
HALF = 0.15          # ramp duration each side
PEAK = 0.92

frames = bytearray()
for i in range(N):
    t = (i + 0.5) / FPS
    a = 0.0
    for c in CUTS:
        if c - HALF <= t <= c + HALF:
            k = 1.0 - abs(t - c) / HALF
            a = max(a, PEAK * k)
    frames += bytes((255, 255, 255, int(round(a * 255)))) * 4  # 2x2 pixels

cmd = [
    "ffmpeg", "-y", "-v", "error",
    "-f", "rawvideo", "-pix_fmt", "rgba", "-s", "2x2", "-r", str(FPS), "-i", "-",
    "-c:v", "qtrle", "-pix_fmt", "argb", "work_lookbook/flash.mov",
]
subprocess.run(cmd, input=bytes(frames), check=True)
print("flash.mov written")
