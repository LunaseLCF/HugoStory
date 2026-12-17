#!/usr/bin/env python3
"""把泰语配音统一成单一音色（Niwat 男声），覆盖全部页面。"""
import json, asyncio, edge_tts, os, sys

BOOK = sys.argv[1] if len(sys.argv) > 1 else "."
VOICE = "th-TH-NiwatNeural"
GAP = 8

data = json.load(open(os.path.join(BOOK, "story_th_source.json"), encoding="utf-8"))
outdir = os.path.join(BOOK, "th", "audio")
os.makedirs(outdir, exist_ok=True)


async def gen(pg, path, retries=6):
    for a in range(retries):
        try:
            c = edge_tts.Communicate(pg["story_text"], VOICE, rate="-10%")
            await c.save(path)
            if os.path.getsize(path) > 1000:
                return True
        except Exception:
            pass
        if os.path.exists(path):
            os.remove(path)
        print(f"  p{pg['page']} retry {a+1} wait {20+a*5}s", flush=True)
        await asyncio.sleep(20 + a * 5)
    return False


async def main():
    ok = 0
    for pg in data["pages"]:
        path = os.path.join(outdir, f"page_{pg['page']:02d}.mp3")
        r = await gen(pg, path)
        if r:
            print(f"page_{pg['page']:02d} OK {os.path.getsize(path)//1024}KB", flush=True)
            ok += 1
        else:
            print(f"page_{pg['page']:02d} FAIL", flush=True)
        await asyncio.sleep(GAP)
    print(f"DONE {ok}/{len(data['pages'])}", flush=True)


asyncio.run(main())
