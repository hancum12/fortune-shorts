import subprocess, sys, time, json
CLIPS = [
 ("c1", "img/c1_street.png", 7, "Subtle cinematic hand-drawn animation: snow falls steadily over a snowy Seoul hillside alley at night; the young man in the olive coat, gray scarf and cap slowly takes a few steps up the snowy stairs away from the camera, hunched against the cold, his white breath vapor drifting; the warm convenience store window and amber streetlamp glow flicker softly; slow gentle camera push-in. No text, no captions, no speech, no music."),
 ("c2", "img/c2_clinic_wide.png", 9, "Subtle cinematic hand-drawn animation: inside a warm clinic, the older doctor taps his ballpoint pen on the paper chart and gestures slightly as he speaks, while the young man in the coat, scarf and cap sits still, eyes tired and downcast, giving a faint nod; the desk lamp glow flickers gently, snow falls outside the window; slow gentle camera push-in. No text, no captions, no speech, no music."),
 ("c3", "img/c3_clinic_close.png", 5, "Subtle cinematic hand-drawn animation: the young man in cap, scarf and coat sits in the clinic, blinks slowly and parts his lips as if speaking quietly, eyes downcast, slight tilt of his head; warm lamp light on his cheek; slow gentle camera push-in. No text, no captions, no speech, no music."),
 ("c4", "img/c4_payment.png", 6, "Subtle cinematic hand-drawn animation: at the hospital payment counter, the young man in coat, scarf and cap holds out his bank card toward the card reader; his hand moves slightly, the clerk's fingers move at the computer; his long coat sways a little; cool fluorescent light steady; slow gentle camera push-in. No text, no captions, no speech, no music."),
 ("c5", "img/c5_lobby_phone.png", 6, "Subtle cinematic hand-drawn animation: in the quiet hospital lobby the young man in coat, scarf and cap stands with his head lowered, looking at the softly glowing phone in his hand, thumb moving slightly; slow smooth camera zoom in toward him and the phone; cool fluorescent light, faint reflection on the floor. No text, no captions, no speech, no music."),
 ("c6", "img/c6_stairs.png", 7, "Subtle cinematic hand-drawn animation: the young man in coat, scarf and cap slowly climbs a few snowy stone steps of the steep alley staircase, shoulders rising with heavy breathing, white breath vapor; snow keeps falling; the amber streetlamp glows warmly; slow camera tilt up following him. No text, no captions, no speech, no music."),
 ("c7", "img/c7_basement.png", 6, "Subtle cinematic hand-drawn animation: in the dim semi-basement room the young man sits on the bed, breathing quietly, fingers slowly interlocking; the electric blanket's warm light flickers faintly; snow falls outside the small high window; the small lamp glow trembles softly; slow gentle camera push-in. No text, no captions, no speech, no music."),
 ("c8", "img/c8_note.png", 8, "Subtle cinematic hand-drawn animation: the small blank paper note on the wooden shoe cabinet rustles slightly in a faint draft, the lantern flame flickers and warm light trembles on the damp wall, the hanging scarf sways slightly; slow smooth camera push-in toward the note. No text, no captions, no speech, no music."),
 ("c9", "img/c9_handle.png", 3, "Subtle cinematic hand-drawn animation: close-up of a hand gripping the old rusty round door knob and slowly turning it, fingers trembling slightly; a few snowflakes drift past; slow subtle motion. No text, no captions, no speech, no music."),
 ("c10", "img/c10_door_open.png", 4, "Subtle cinematic hand-drawn animation: the open iron door moves slightly in the wind, snowflakes swirl through the doorway, white breath vapor drifts and fades, the young man holding the trash bag takes a small step forward; slow camera follow. No text, no captions, no speech, no music."),
 ("c11", "img/c11_blanket.png", 5, "Subtle cinematic hand-drawn animation: snow keeps falling on the wet cream blanket with the red star on the stair landing, the loose red thread stirs in the wind, the puddle ripples faintly, the lamp glow flickers; slow gentle camera push-in down the stairs toward the blanket. No text, no captions, no speech, no music."),
]
want = sys.argv[1:]
for key, img, dur, prompt in CLIPS:
    if key not in want: continue
    out = f"work_xmas_ghibli/clips/{key}.mp4"
    import os
    if os.path.exists(out) and os.path.getsize(out) > 100000:
        print(key, "exists, skip"); continue
    for attempt in range(8):
        p = subprocess.run(["videos", prompt, "--image", "work_xmas_ghibli/"+img, "--duration", str(dur), "--aspect-ratio", "9:16", "--out", out], capture_output=True, text=True, cwd="/workspace")
        outtxt = (p.stdout + p.stderr).strip()
        print(key, "attempt", attempt, outtxt[-300:], flush=True)
        if '"ok": true' in outtxt:
            break
        if "rate_limited" in outtxt:
            time.sleep(33); continue
        if "invalid_input" in outtxt:
            break
        time.sleep(10)
