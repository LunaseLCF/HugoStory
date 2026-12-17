#!/usr/bin/env python3
"""
扫描本目录（books/）下所有含 meta.json 的子目录，生成书架首页 index.html。
用法：python tools/build_index.py
以后每加一本新书，写好 books/<book_id>/meta.json 后跑一次即可。
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent          # books/
INDEX = ROOT / "index.html"

LANG_LABEL = {
    "zh": "中文", "th": "ไทย", "en": "English",
    "ms": "Melayu", "ja": "日本語",
}


def load_books():
    books = []
    for meta in sorted(ROOT.glob("*/meta.json")):
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"跳过 {meta}: {e}")
            continue
        book_id = data.get("book_id") or meta.parent.name
        title = data.get("title", book_id)
        if isinstance(title, dict):
            title = title.get("zh") or title.get("en") or next(iter(title.values()))
        cover = data.get("cover") or "pages/page_01.png"
        cover_url = f"{book_id}/{cover}"
        langs = data.get("languages") or ["zh"]
        lang_text = " · ".join(LANG_LABEL.get(l, l) for l in langs)
        pages = data.get("page_count", "")
        created = data.get("created_at", "")
        books.append({
            "book_id": book_id,
            "title": title,
            "cover": cover_url,
            "langs": lang_text,
            "pages": pages,
            "created": created,
        })
    books.sort(key=lambda b: b["created"], reverse=True)
    return books


def render(books):
    cards = []
    for b in books:
        cards.append(f'''<a class="card" href="{b["book_id"]}/index.html">
<div class="thumb"><img class="cover" src="{b["cover"]}" alt="{b["title"]} 封面" loading="lazy"></div>
<div class="info"><h3>{b["title"]}</h3><p class="langs">{b["langs"]}</p>
<p class="meta">{b["created"]}{" · " + str(b["pages"]) + " 页" if b["pages"] else ""}</p>
<span class="btn">翻开阅读 &rarr;</span></div></a>''')
    cards_html = "\n".join(cards) if cards else '<p class="empty">还没有绘本。先把一本放进 books/ 再跑本脚本。</p>'

    return f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Hugo 绘本馆</title>
<style>
  :root{{--bg:#fbf7ef;--card:#fff;--ink:#3a332b;--muted:#9b8f7e;--accent:#e8923c;--shadow:0 6px 20px rgba(120,90,40,.12)}}
  *{{box-sizing:border-box}}
  body{{margin:0;font-family:-apple-system,"PingFang SC","Microsoft YaHei",sans-serif;background:var(--bg);color:var(--ink);min-height:100vh}}
  header{{padding:36px 24px 8px;text-align:center}}
  header h1{{margin:0;font-size:28px;letter-spacing:3px}}
  header p{{margin:8px 0 0;color:var(--muted);font-size:14px}}
  .grid{{max-width:1100px;margin:0 auto;padding:28px 24px 56px;display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:24px}}
  .card{{display:flex;flex-direction:column;background:var(--card);border-radius:16px;overflow:hidden;text-decoration:none;color:inherit;box-shadow:var(--shadow);transition:transform .15s ease,box-shadow .15s ease}}
  .card:hover{{transform:translateY(-4px);box-shadow:0 14px 30px rgba(120,90,40,.22)}}
  .thumb{{aspect-ratio:3/4;background:#efe7d8;overflow:hidden}}
  .thumb .cover{{width:100%;height:100%;object-fit:cover;display:block}}
  .info{{padding:14px 16px 18px}}
  .info h3{{margin:0 0 6px;font-size:18px;line-height:1.3}}
  .langs{{margin:0 0 4px;color:var(--accent);font-size:13px}}
  .meta{{margin:0;color:var(--muted);font-size:12px}}
  .btn{{display:inline-block;margin-top:12px;padding:7px 15px;background:var(--accent);color:#fff;border-radius:999px;font-size:13px}}
  .empty{{grid-column:1/-1;text-align:center;color:var(--muted);padding:70px 0;font-size:15px}}
  footer{{text-align:center;color:var(--muted);font-size:12px;padding:0 0 36px}}
</style>
</head>
<body>
<header><h1>Hugo 绘本馆</h1><p>共 {len(books)} 本绘本 · 点开后可选中文 / 泰文</p></header>
<main class="grid">
{cards_html}
</main>
<footer>由 picture-book 技能生成 · 每本独立存放、互不覆盖</footer>
</body>
</html>
'''


if __name__ == "__main__":
    books = load_books()
    INDEX.write_text(render(books), encoding="utf-8")
    print(f"已生成 {INDEX} · {len(books)} 本绘本")
    for b in books:
        print(f"  - {b['book_id']}: {b['title']} [{b['langs']}]")
