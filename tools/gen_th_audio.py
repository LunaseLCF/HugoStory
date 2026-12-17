#!/usr/bin/env python3
"""为指定书生成泰语配音（edge-tts），断点续跑、温和限流策略。"""
import json, asyncio, edge_tts, os, sys

BOOK = sys.argv[1] if len(sys.argv) > 1 else "."
VOICES = ["th-TH-PremwadeeNeural", "th-TH-NiwatNeural"]  # 主音色 + 备选
GAP = 8          # 每页成功后间隔
BACKOFF = 20     # 失败退避

data = json.load(open(os.path.join(BOOK, "story_th_source.json"), encoding="utf-8"))
outdir = os.path.join(BOOK, "th", "audio")
os.makedirs(outdir, exist_ok=True)


async def gen_one(pg, path, retries=8):
    txt = pg["story_text"]
    for a in range(retries):
        voice = VOICES[0] if a % 2 == 0 else VOICES[1]  # 交替音色尝试
        try:
            c = edge_tts.Communicate(txt, voice, rate="-10%")
            await c.save(path)
            if os.path.getsize(path) > 1000:
                return True, voice
        except Exception as e:
            pass
        if os.path.exists(path):
            os.remove(path)
        wait = BACKOFF + a * 5
        print(f"  p{pg['page']} retry {a+1} ({voice[-12:]}) wait {wait}s", flush=True)
        await asyncio.sleep(wait)
    return False, None


async def main():
    ok = 0
    need = []
    for pg in data["pages"]:
        path = os.path.join(outdir, f"page_{pg['page']:02d}.mp3")
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            print(f"page_{pg['page']:02d} skip", flush=True)
            ok += 1
        else:
            need.append(pg)
    print(f"待生成 {len(need)} 页", flush=True)
    for pg in need:
        path = os.path.join(outdir, f"page_{pg['page']:02d}.mp3")
        r, voice = await gen_one(pg, path)
        if r:
            print(f"page_{pg['page']:02d} OK {os.path.getsize(path)//1024}KB [{voice}]", flush=True)
            ok += 1
        else:
            print(f"page_{pg['page']:02d} FAIL", flush=True)
        await asyncio.sleep(GAP)
    print(f"DONE {ok}/{len(data['pages'])}", flush=True)


asyncio.run(main())
