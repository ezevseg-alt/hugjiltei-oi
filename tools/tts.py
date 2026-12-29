#!/usr/bin/env python3
"""Дутуу байгаа монгол хоолойн клипүүдийг (stories.js-ийн өгүүлбэрүүд, a1..a20 тоонууд, дэлгүүрийн клипүүд) audio/ дотор үүсгэнэ.
Анхны клипүүдтэй ижил хоолой, тохиргоо: mn-MN-YesuiNeural, -15%, +6Hz.
GitHub Actions дээр ажиллана (.github/workflows/tts.yml). edge-tts, ffmpeg хэрэгтэй."""
import asyncio, json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "audio")
ATTR = ["", "нэг", "хоёр", "гурван", "дөрвөн", "таван", "зургаан", "долоон", "найман", "есөн", "арван",
        "арван нэгэн", "арван хоёр", "арван гурван", "арван дөрвөн", "арван таван", "арван зургаан",
        "арван долоон", "арван найман", "арван есөн", "хорин"]

def wanted():
    src = open(os.path.join(ROOT, "stories.js"), encoding="utf-8").read()
    stories = json.loads(re.search(r"window\.STORIES\s*=\s*(\[.*\]);", src, re.S).group(1))
    clips = {"a%d" % n: ATTR[n] for n in range(1, 21)}
    for si, st in enumerate(stories):
        for pi, part in enumerate(st["parts"]):
            if not part.startswith("{"):
                clips["w%d_%d" % (si, pi)] = part
    clips.update(shop_clips())
    return clips

def shop_clips():
    """Дэлгүүрийн ертөнц: мөнгөний дүн (зуу, мянга), "төгрөг", барааны нэр, асуултууд."""
    c = {"tg": "төгрөг",
         "sh_q_count": "Хэдэн төгрөг байна вэ?",
         "sh_q_total": "Бүгд хэдэн төгрөг вэ?",
         "sh_gave": "өгөв.",
         "sh_q_change": "Хэдэн төгрөг хариулт авах вэ?"}
    for n in range(1, 10):
        c["h%d" % n] = "зуун" if n == 1 else ATTR[n] + " зуун"      # 300 -> гурван зуун
        c["k%d" % n] = "мянга" if n == 1 else ATTR[n] + " мянга"    # 2500 -> хоёр мянга (таван зуун)
    for n in range(1, 11):
        c["km%d" % n] = "мянган" if n == 1 else ATTR[n] + " мянган" # 2000 -> хоёр мянган (төгрөг)
    # index.html-ийн ITEMS-тэй ижил дараалал
    for i, name in enumerate(["Алим", "Бөмбөг", "Ном", "Харандаа", "Зайрмаг", "Талх", "Машин", "Бамбарууш"]):
        c["it%d" % i] = name
    return c

async def main():
    import edge_tts
    todo = {k: t for k, t in wanted().items() if not os.path.exists(os.path.join(AUD, k + ".mp3"))}
    print(len(todo), "clips to make")
    flt = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.03,areverse,"
           "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,loudnorm=I=-16:TP=-1.5:LRA=7")
    for k, t in todo.items():
        raw = os.path.join(AUD, k + ".raw.mp3")
        for attempt in range(4):
            try:
                await edge_tts.Communicate(t, "mn-MN-YesuiNeural", rate="-15%", pitch="+6Hz").save(raw)
                if os.path.getsize(raw) > 0: break
            except Exception as e:
                print("retry", k, e); await asyncio.sleep(3)
        else:
            sys.exit("failed: " + k)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", flt, "-ar", "44100", "-b:a", "96k",
                        os.path.join(AUD, k + ".mp3")], check=True)
        os.remove(raw)
        print("made", k, t)

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--list":
        print(json.dumps(wanted(), ensure_ascii=False, indent=1))
    else:
        asyncio.run(main())
