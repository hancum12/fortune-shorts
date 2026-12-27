import subprocess, sys, os, time

ROOT = "/workspace/work_sullivan_block"
CLIPS = [
    ("c1_hook", "img/c1_hook.png", 7,
     "Gentle blocky 3D toy animation: the little girl walks a few happy steps toward the viewer along the cobblestone path, her pigtails bouncing slightly, one hand reaching forward, her eyes squinting with a shy sweet smile as she blinks; tiny sparkles drift in the warm morning air, the round lamp glow flickers softly, the cube trees sway a tiny bit; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c2_arrive", "img/c2_arrive.png", 8,
     "Gentle blocky 3D toy animation: the girl and her little brother stand before the old brick house holding hands; the boy looks up at the house and points excitedly, the girl gently pats his shoulder and smiles; tiny white puffs drift from the chimney, the little stars twinkle softly in the dusk sky, warm window lights glow; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c3_star", "img/c3_star.png", 6,
     "Gentle blocky 3D toy animation: the little girl sits by the round window, the candle flame flickers softly and warm light dances on her face; she slowly looks up at the big bright star, which twinkles and glows a little brighter; a tiny sparkle drifts past the window; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c4_hug", "img/c4_hug.png", 5,
     "Gentle blocky 3D toy animation: the kind aunt kneels and gently hugs the little girl, patting her back softly; the girl blinks in surprise, then closes her eyes and smiles, leaning into the hug; tiny heart sparkles float upward and the lamp light glows softly; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c5_library", "img/c5_library.png", 6,
     "Gentle blocky 3D toy animation: around the round table the children listen as the boy in the red cap reads the big open storybook and turns a page; the girl in the blue apron watches with sparkling eyes and a big smile, leaning in; the other children nod and giggle; golden sparkles drift from the book, lantern light flickers; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c6_whisper", "img/c6_whisper.png", 7,
     "Gentle blocky 3D toy animation: the boy in the mint-green shirt with brown suspenders leans close to the little girl's ear and whispers, his hand cupped beside his mouth; the girl in the blue apron listens with wide curious eyes, her head tilting slightly, then her eyebrows lift with wonder; warm lamp light glows softly; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c7_idea", "img/c7_idea.png", 5,
     "Gentle blocky 3D toy animation: the glowing yellow star with the lightbulb above her head pulses with warm light, sparkles spin and twinkle around it; the girl gasps with delight, her eyes shining, her little fists wiggling beside her cheeks; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c8_follow", "img/c8_follow.png", 9,
     "Gentle blocky 3D toy animation: the three gentlemen in dark suits and top hats walk away toward the iron gate talking, one writing in his notebook; the girl hurries after them with quick little steps, her arm reaching forward, pigtails bouncing; the iron gate creaks slightly, leaves rustle, clouds drift slowly; slow camera following behind her. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c9_shout", "img/c9_shout.png", 7,
     "Gentle blocky 3D toy animation: the girl raises her arm high and calls out with all her heart, waving her hand; the three gentlemen turn around in surprise, eyes wide, one lifts a hand toward his hat; petals drift in the warm spring breeze; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c10_smile", "img/c10_smile.png", 4,
     "Gentle blocky 3D toy animation: the three gentlemen smile warmly and nod, one tips his top hat kindly toward the girl; the girl beams with joy, clapping her hands together and bouncing a little; warm sun sparkles in the air; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c11_grad", "img/c11_grad.png", 9,
     "Gentle blocky 3D toy animation: the graduate in the mortarboard cap lifts her diploma with a proud radiant smile, looks around, and gives a happy little nod; colorful confetti keeps falling and twirling, the classmates on both sides clap their hands, the school bell swings gently in the clock tower; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c12_letter", "img/c12_letter.png", 6,
     "Gentle blocky 3D toy animation: the young woman on the porch reads the letter with a soft smile, then looks up toward the sunny garden with hope; the paper flutters slightly in the breeze, butterflies flutter around her, sunbeams shimmer; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c13_hand", "img/c13_hand.png", 5,
     "Gentle blocky 3D toy animation: the young teacher gently holds the little girl's hand and leads her a small step toward the stone well pump; the little girl looks at the pump with curious eyes; butterflies flutter, leaves sway softly; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
    ("c14_water", "img/c14_water.png", 10,
     "Gentle blocky 3D toy animation: the young teacher pumps the handle and cool sparkling water pours from the spout over their joined hands, droplets splashing into the basin; the little girl laughs with pure joy, her eyes crinkling into happy crescents, bouncing happily; the teacher smiles warmly; golden sunbeams shimmer through the trees, sparkles drift in the air; slow gentle camera push-in. Keep the characters exactly as in the image. No text, no captions, no speech, no music."),
]

want = sys.argv[1:]
log = open(f"{ROOT}/clips/gen_log.txt", "a")
for key, img, dur, prompt in CLIPS:
    if want and key not in want:
        continue
    out = f"{ROOT}/clips/{key}.mp4"
    if os.path.exists(out) and os.path.getsize(out) > 150000:
        print(key, "exists, skip", flush=True); continue
    for attempt in range(6):
        t0 = time.time()
        p = subprocess.run(["videos", prompt, "--image", f"{ROOT}/{img}", "--duration", str(dur), "--aspect-ratio", "9:16", "--out", out],
                           capture_output=True, text=True, cwd="/workspace")
        raw = (p.stdout + p.stderr).strip()
        line = f"{time.strftime('%H:%M:%S')} {key} dur={dur} attempt={attempt} {raw[-300:]}\n"
        log.write(line); log.flush()
        print(line.strip(), flush=True)
        if '"ok": true' in raw:
            break
        if "energy_exhausted" in raw:
            print("ENERGY_EXHAUSTED - stop", flush=True); sys.exit(42)
        if "rate_limited" in raw:
            time.sleep(30); continue
        if "invalid_input" in raw:
            break
        time.sleep(8)
print("batch done")
