#!/usr/bin/env python3
"""audio/*.mp3 клипүүдийг нэг audio/sprite.mp3 болгож, байрлалыг audio/sprite.js-д бичнэ.
Шинэ дуу нэмсэн бол: python3 tools/build_sprite.py  (ffmpeg хэрэгтэй)"""
import json, os, subprocess, sys, tempfile, wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUD = os.path.join(ROOT, "audio")
RATE, GAP = 24000, 0.15  # 24 кГц моно, клип хооронд 0.15 сек чимээгүй
# урт чимээгүйг (0.25с-ээс урт) 0.15с болгож богиносгоно, эхний чимээгүйг авна
FILTER = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02:"
          "stop_periods=-1:stop_duration=0.25:stop_threshold=-45dB:stop_silence=0.15")

import re
STORY = re.compile(r"^(a\d+|w\d+_\d+)$")  # өгүүлбэртэй бодлогын клипүүд тусдаа файлд (хэрэгтэй үед татна)
SHOP = re.compile(r"^(sh_\w+|it\d+|h\d+|k\d+|km\d+|tg)$")  # дэлгүүрийн клипүүд audio/sprite_shop.mp3-д

def build(clips, out_name):
    gap = b"\x00\x00" * int(RATE * GAP)
    pcm, idx, pos = bytearray(gap), {}, len(gap) // 2
    with tempfile.TemporaryDirectory() as tmp:
        for k in clips:
            out = os.path.join(tmp, k + ".wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(AUD, k + ".mp3"), "-af", FILTER,
                            "-ac", "1", "-ar", str(RATE), "-sample_fmt", "s16", out], check=True)
            with wave.open(out) as w:
                data = w.readframes(w.getnframes())
            n = len(data) // 2
            idx[k] = [round(pos / RATE, 3), round(n / RATE, 3)]
            pcm += data + gap
            pos += n + len(gap) // 2
        raw = os.path.join(tmp, "all.wav")
        with wave.open(raw, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(RATE); w.writeframes(bytes(pcm))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-c:a", "libmp3lame", "-b:a", "48k",
                        os.path.join(AUD, out_name)], check=True)
    size = os.path.getsize(os.path.join(AUD, out_name))
    print(out_name, len(clips), "clips,", size, "bytes")
    return {"v": str(size), "clips": idx}

def main():
    names = sorted(f[:-4] for f in os.listdir(AUD)
                   if f.endswith(".mp3") and not f.startswith("sprite") and not f.endswith(".raw.mp3"))
    data = build([k for k in names if not STORY.match(k) and not SHOP.match(k)], "sprite.mp3")
    story = [k for k in names if STORY.match(k)]
    if story:
        data["story"] = build(story, "sprite_story.mp3")
    shop = [k for k in names if SHOP.match(k)]
    if shop:
        data["shop"] = build(shop, "sprite_shop.mp3")
    with open(os.path.join(AUD, "sprite.js"), "w") as f:
        f.write("// tools/build_sprite.py үүсгэсэн. Гараар бүү засаарай.\n")
        f.write("window.SPRITE = " + json.dumps(data, separators=(",", ":")) + ";\n")

if __name__ == "__main__":
    sys.exit(main())
