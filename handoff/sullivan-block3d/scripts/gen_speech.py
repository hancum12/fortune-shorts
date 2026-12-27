import subprocess, json, os, sys, time
sys.path.insert(0, "/workspace/work_sullivan_block")
from lines import LINES, VOICE

BASE = "/workspace/work_sullivan_block"
res = {}
outp = f"{BASE}/audio/speech_meta.json"
if os.path.exists(outp):
    res = json.load(open(outp))

want = sys.argv[1:]
for key, spk, text in LINES:
    if want and key not in want:
        continue
    out = f"{BASE}/audio/{key}.mp3"
    if not want and os.path.exists(out) and os.path.getsize(out) > 2000 and key in res:
        print(key, "exists", res[key].get("seconds")); continue
    if os.path.exists(out):
        os.remove(out)
    for attempt in range(4):
        p = subprocess.run(["speech", text, "--voice", VOICE[spk], "--out", out], capture_output=True, text=True, cwd="/workspace")
        raw = (p.stdout + p.stderr).strip()
        try:
            j = json.loads(raw[raw.index("{"):raw.rindex("}")+1])
        except Exception:
            j = {}
        if j.get("ok"):
            sec = j.get("data", {}).get("seconds")
            res[key] = {"seconds": sec, "speaker": spk, "text": text}
            print(key, spk, "OK", sec, flush=True)
            break
        print(key, "attempt", attempt, raw[-200:], flush=True)
        if "rate_limited" in raw:
            time.sleep(30); continue
        time.sleep(5)
    json.dump(res, open(outp, "w"), ensure_ascii=False, indent=1)
print("done", len(res))
