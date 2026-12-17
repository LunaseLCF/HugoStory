#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
绘本逐页朗读音频生成（神经网络 TTS，自然类人声，非机器人腔）。

依赖：edge-tts（pip install edge-tts，免费、无需密钥、中文效果自然）
用法（在绘本目录 <BOOK_DIR> 运行，或传 --book-dir）：
    python3 generate_audio.py                      # 以当前目录为 <BOOK_DIR>，默认女声、舒缓语速
    python3 generate_audio.py --book-dir /path/to/book
    python3 generate_audio.py --voice male    # 青年男声（Yunxi，偏年轻）
    python3 generate_audio.py --voice mature  # 中年磁性男声（Yunyang，播音腔沉稳）
    python3 generate_audio.py --voice female  # 温润女声（默认）
    python3 generate_audio.py --rate=-25%   # 更慢(注意用 --rate= 形式,负值才不会被判成选项)
会把每页 story_text 合成为 <BOOK_DIR>/audio/page_NN.mp3
"""
import argparse, asyncio, json, os, sys
import edge_tts

# 性别 -> 微软神经网络语音（自然类人声）
VOICE_FEMALE = "zh-CN-XiaoxiaoNeural"   # 温润知性女声，适合亲子共读
VOICE_MALE = "zh-CN-YunxiNeural"        # 青年男声，偏年轻清亮
VOICE_MATURE = "zh-CN-YunyangNeural"    # 中年磁性男声，播音腔、沉稳大气

def resolve_voice(v):
    v = (v or "female").lower()
    if v in ("male", "m", "男", "男声"):
        return VOICE_MALE
    if v in ("mature", "磁性", "中年", "磁性男声", "中年男声"):
        return VOICE_MATURE
    return VOICE_FEMALE

async def gen(text, path, voice, rate, retries=4):
    last = None
    for i in range(1, retries + 1):
        try:
            comm = edge_tts.Communicate(text, voice, rate=rate)
            await comm.save(path)
            return True
        except Exception as e:
            last = e
            print(f"  retry {i}/{retries} failed: {type(e).__name__} {e}")
            await asyncio.sleep(2 * i)
    print(f"  GAVE UP {os.path.basename(path)}: {last}")
    return False

async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--voice", default="female", help="female(默认) / male(青年男声) / mature(中年磁性男声)")
    ap.add_argument("--rate", default="-20%", help='语速，如 "-10%" "-20%" "-25%"')
    ap.add_argument("--book-dir", default=None,
                    help="绘本目录(含 story.json);默认当前目录。用于多本输出互不覆盖。")
    ap.add_argument("--out-dir", default=None,
                    help="音频输出目录;默认 <book-dir>/audio。双语书用 <book-dir>/zh/audio。")
    # 修复:--rate 的值以 "-" 开头(如 -20%)时,argparse 会误判为另一个选项。
    # 把 "--rate <负值>" 归一化为 "--rate=<负值>",避免直接调用时报错。
    for i, a in enumerate(sys.argv):
        if a == "--rate" and i + 1 < len(sys.argv) and sys.argv[i + 1].startswith("-"):
            sys.argv[i:i + 2] = ["--rate=" + sys.argv[i + 1]]
    args = ap.parse_args()

    BASE = args.book_dir if args.book_dir else os.getcwd()
    STORY = os.path.join(BASE, "story.json")
    OUT_DIR = args.out_dir if args.out_dir else os.path.join(BASE, "audio")
    os.makedirs(OUT_DIR, exist_ok=True)

    voice = resolve_voice(args.voice)
    rate = args.rate
    print(f"voice={voice}  rate={rate}  book_dir={BASE}")

    with open(STORY, encoding="utf-8") as f:
        story = json.load(f)

    for m in sorted(story["pages"], key=lambda x: x["page"]):
        n = m["page"]
        text = m["story_text"]
        path = os.path.join(OUT_DIR, f"page_{n:02d}.mp3")
        if os.path.exists(path) and os.path.getsize(path) > 1000:
            print(f"page_{n:02d}.mp3  SKIP (已存在)")
            continue
        ok = await gen(text, path, voice, rate)
        size = os.path.getsize(path) // 1024 if os.path.exists(path) else 0
        print(f"page_{n:02d}.mp3  {'OK' if ok else 'FAIL'}  {size} KB  | {text[:18]}...")

asyncio.run(main())
print("ALL DONE")
