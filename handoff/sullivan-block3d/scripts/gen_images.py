import subprocess, sys, os

BASE = "work_sullivan_block"
IMG = f"{BASE}/img"
STYLE = (" Original chunky blocky 3D toy mini-figure world made of soft rounded cubes, like a miniature "
         "storybook diorama, matte satin vinyl plastic toy finish, bright warm pastel colors, soft golden "
         "lighting, smooth cute 3D render, vertical 9:16 portrait composition. "
         "No text, no letters, no numbers, no signs, no labels, no logos, no watermark.")

CHILD = "the little girl block-toy character from the reference image (brown hair in two low pigtails, round glasses, beige dress, sky-blue apron)"
ADULT = "the young adult woman block-toy character from the reference image (brown hair in a high bun, round glasses, navy blue Victorian dress with white collar)"
MAGGIE = "the warm older aunt block-toy character from the reference image (grey-brown hair in a low bun, soft mauve dress, white apron)"
HELEN = "the 7-year-old girl block-toy character from the reference image (curly brown hair with a ribbon bow, light cream dress)"

IMAGES = {
    "c1_hook": ([f"{IMG}/ref_child_annie.png"],
        f"Place {CHILD} in a new scene: she walks along a little cobblestone path through a sparkling miniature toy-block village on a golden morning, squinting her eyes gently with a shy sweet smile because she can hardly see, one hand held slightly forward. Around her: a cute cube-built little library with a round window full of colorful books, tiny block trees, a round glowing lamppost, little flowers. Tiny magical sparkles float in the warm air. The girl is centered, full figure, with clean soft sky above her and clean path below her." + STYLE),
    "c2_arrive": ([f"{IMG}/ref_child_annie.png"],
        f"Place {CHILD} in a new scene with a small 6-year-old brother beside her: a shorter chubby block-toy boy with short brown hair, cream shirt, brown suspenders and brown short trousers, holding her hand. They stand together in front of an old modest brick house made of toy blocks with a crooked little chimney and a round attic window; a tiny suitcase sits at their feet. Warm sunset dusk light, a few tiny stars appearing in the big soft sky above. The girl gently squints, looking up at the house and holding her little brother's hand protectively. Children in the middle of the frame, clean sky at top, clean ground at bottom." + STYLE),
    "c3_star": ([f"{IMG}/ref_child_annie.png"],
        f"Place {CHILD} in a new cozy small attic bedroom at night: she sits alone by a round window, a single warm candle glowing on a little wooden stool beside her, her hands folded in her lap, looking up through the round window at one big bright golden star twinkling in a deep blue star-filled sky. Soft warm candlelight on her face, gentle, calm and comforting storybook mood, never scary. She sits in the middle of the frame, clean dark-blue sky above." + STYLE),
    "c4_hug": ([f"{IMG}/ref_child_annie.png", f"{IMG}/ref_maggie.png"],
        f"{MAGGIE[0].upper()+MAGGIE[1:]} kneels and gently hugs {CHILD} in a cozy warm room with a round window and soft lamp light. The little girl's eyes are wide with surprise but her shoulders relax as she leans into the hug; the aunt has a kind loving smile. Warm golden light, tiny heart-like sparkles in the air, the two figures centered in the middle of the frame." + STYLE),
    "c5_library": ([f"{IMG}/ref_child_annie.png"],
        f"Place {CHILD} in a new scene: she sits at a round wooden table in a small cozy miniature block library with tall cube bookshelves full of colorful books, listening with sparkling wide eyes and a big happy smile. Around the table sit three other block-toy children (a boy with messy black hair and green shirt, a girl with curly yellow hair and pink dress, a small boy with a red cap), taking turns reading picture books aloud, one holding up a big open storybook. Warm glowing lamps, floating tiny golden sparkles and dreamy picture-book light. Everyone centered in the middle of the frame." + STYLE),
    "c6_whisper": ([f"{IMG}/ref_child_annie.png"],
        f"Place {CHILD} in a new scene inside the cozy block library: a sweet block-toy boy friend with short messy chestnut-brown hair, a mint-green shirt with brown suspenders and brown short trousers, gentle closed eyes and a kind smile, leans close to her ear and whispers a secret, one hand cupped beside his mouth; the little girl listens with curious wide eyes. The boy holds a small book. Warm lamp light, bookshelves softly blurred behind them, the two children in the middle of the frame." + STYLE),
    "c7_idea": ([f"{IMG}/ref_child_annie.png"],
        f"Close-up of {CHILD} in the cozy block library: her eyes wide and glowing with excitement, her mouth open in a happy little oh, both hands raised near her cheeks. Floating right above her head is a big glowing warm yellow star with a tiny lightbulb-shaped sparkle and small twinkling sparkles around it. Soft bokeh bookshelf background, warm lamp glow, the girl centered in the middle of the frame with clear space above her head for the glowing star." + STYLE),
    "c8_follow": ([f"{IMG}/ref_child_annie.png"],
        f"Place {CHILD} in a new scene: a slightly taller 14-year-old version of her (same brown pigtails, round glasses, beige dress with sky-blue apron) hurries after three gentlemen inspectors in dark Victorian suits and top hats (one holding a small notebook, one with a kind round face and grey mustache) who walk away toward an open iron gate of a big old brick building on a sunny spring day. She has a brave hopeful face, one hand slightly raised and reaching forward. The men and the girl in the middle of the frame, sunny sky above." + STYLE),
    "c9_shout": ([f"{IMG}/ref_child_annie.png"],
        f"The 14-year-old version of {CHILD} stands at the open iron gate of a big old brick building on a sunny spring day, one arm raised high in the air, calling out with all her heart, mouth open, earnest determined eyes. The three gentlemen in dark Victorian suits and top hats have turned around in surprise, eyes wide, one with a notebook. Warm sunlight, the girl in the middle of the frame, clean sky at the top." + STYLE),
    "c10_smile": ([f"{IMG}/ref_child_annie.png"],
        f"The three gentlemen in dark Victorian suits and top hats smile warmly and nod kindly, one bending slightly toward the 14-year-old version of {CHILD} who smiles brightly with her hands clasped at her chest. Sunny gate of the big old brick building, warm golden spring light, tiny friendly sparkles in the air, figures in the middle of the frame." + STYLE),
    "c11_grad": ([f"{IMG}/ref_adult_annie.png"],
        f"Place {ADULT} as a 20-year-old graduating student in a new scene: she wears a black graduation mortarboard cap and holds a rolled white diploma tied with a ribbon, beaming with a radiant proud smile. Behind her stands a pretty bright block-toy school building with a small clock tower and arched windows. Colorful confetti and tiny golden sparkles float in the sunny air, little block-toy classmates clapping on both sides. She is centered in the middle of the frame, clean bright sky at top." + STYLE),
    "c12_letter": ([f"{IMG}/ref_adult_annie.png"],
        f"Place {ADULT} in a new scene on a warm sunny afternoon: she stands on the porch of a small house holding an open letter and a cream envelope in her hands, looking up with wonder and a soft smile toward the bright sunny flowery yard ahead of her. Warm sunbeams, butterflies, flowers and a little garden gate. She is centered in the middle of the frame." + STYLE),
    "c13_hand": ([f"{IMG}/ref_adult_annie.png", f"{IMG}/ref_helen.png"],
        f"Place {ADULT} and {HELEN} together in a new sunny flowery backyard: the young woman teacher kneels a little and gently holds the little girl's hand; beside them is an old stone well with a hand water pump. The little girl looks curious with big bright eyes. Warm sunshine, butterflies, flowers, a white fence, both figures centered in the middle of the frame." + STYLE),
    "c14_water": ([f"{IMG}/ref_adult_annie.png", f"{IMG}/ref_helen.png"],
        f"Place {ADULT} and {HELEN} together in a new close scene at the old stone well: cool sparkling water pours from the hand water pump over their joined hands; the 7-year-old curly-haired girl's face is lit up with pure joy, laughing with a huge bright smile and shining eyes, tiny water sparkles and golden sparkles in the air; the young teacher smiles proudly with warm loving eyes. Golden sunbeams, flowers around the well, both in the middle of the frame." + STYLE),
}

want = sys.argv[1:]
for key, (refs, prompt) in IMAGES.items():
    if want and key not in want:
        continue
    out = f"{IMG}/{key}.png"
    if not want and os.path.exists(out):
        print(key, "exists, skip"); continue
    cmd = ["images", prompt, "--out", out]
    for r in refs:
        cmd += ["--edit", r]
    p = subprocess.run(cmd, capture_output=True, text=True, cwd="/workspace")
    print(key, (p.stdout + p.stderr).strip()[-200:], flush=True)
