#!/usr/bin/env python3
"""
3D 翻页阅读页生成器 —— HugoStory 所有绘本的统一阅读标准。

用法：
    python tools/build_3d.py                 # 处理 books/ 下所有含 meta.json 的书
    python tools/build_3d.py hugo-xmas       # 只处理指定书

为每种语言生成 <book>/<lang>/book-3d.html：
  - 3D 立体翻书（点右半页向前、左半页回翻、键盘 ← →）
  - 朗读本页 / 背景音乐 / 自动朗读（读毕自动翻页）
  - 字幕、封面、封底、按钮全部按语言本地化
  - 图片/角色/BGM 从书根共享资源读取，音频用各语言目录

字幕源约定（每个 <lang> 一个文件）：
    zh -> story.json        的 pages[].story_text
    th -> story_th_source.json 的 pages[].story_text
  新增语言：在 LANG_UI 加条目，并在书里放对应的字幕源 json。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent   # books/

# 语言 -> 字幕源文件 + 界面文案
LANG_UI = {
    "zh": {
        "source": "story.json",
        "doc_lang": "zh-CN",
        "kicker": "绘本",
        "cover_hint": "点我翻开",
        "end": "完",
        "end_sub": "谢谢阅读",
        "top_hint": "点书页右侧 → 向前翻 · 左侧 → 回翻 · 键盘 ← →",
        "pages_label": "共 %d 页",
        "prev": "‹ 回翻", "read": "🔊 朗读本页", "bgm": "🎵 音乐",
        "bgm_off": "🎵 停", "auto": "⚡ 自动朗读", "auto_off": "⚡ 停自动",
        "playall": "▶ 播放全书", "playall_off": "⏹ 停止播放",
        "fullscreen": "⛶ 全屏", "fullscreen_off": "⛶ 退出全屏",
        "next": "翻页 ›", "back": "← 书架", "toc": "← 回目录",
        "hint_normal": "← → 点左半页上一页 · 点右半页下一页",
        "hint_reading": "朗读中 · 读毕自动翻页",
        "hint_playing": "正在播放全书 · 点停止播放可中断",
    },
    "th": {
        "source": "story_th_source.json",
        "doc_lang": "th",
        "kicker": "หนังสือภาพ",
        "cover_hint": "โต้หนังสือ",
        "end": "จบ",
        "end_sub": "ขอบคุณที่อ่าน",
        "top_hint": "แตะด้านขวา → หน้าถัดไป · ด้านซ้าย → ย้อนกลับ · แป้น ← →",
        "pages_label": "ทั้งหมด %d หน้า",
        "prev": "‹ ย้อน", "read": "🔊 อ่านหน้านี้", "bgm": "🎵 เพลง",
        "bgm_off": "🎵 หยุด", "auto": "⚡ อ่านอัตโนมัติ", "auto_off": "⚡ หยุดอัตโนมัติ",
        "playall": "▶ เล่นทั้งเล่ม", "playall_off": "⏹ หยุดเล่น",
        "fullscreen": "⛛ เต็มจอ", "fullscreen_off": "⛛ ออกจากเต็มจอ",
        "next": "หน้าถัดไป ›", "back": "← ชั้นหนังสือ", "toc": "← กลับสารบัญ",
        "hint_normal": "← → แตะซ้ายคือหน้าก่อน · ขวาคือหน้าถัดไป",
        "hint_reading": "กำลังอ่าน · เปลี่ยนหน้าอัตโนมัติ",
        "hint_playing": "กำลังเล่นทั้งเล่ม · แตะหยุดเล่นเพื่อหยุด",
    },
}

TPL = r'''<!DOCTYPE html>
<html lang="@@DOC_LANG@@">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no" />
<title>@@TITLE@@ · 3D</title>
<style>
  :root { --accent:#ffd166; --night1:#1b2447; --night2:#0e1330; }
  * { box-sizing:border-box; margin:0; padding:0; -webkit-tap-highlight-color:transparent; }
  html,body { height:100%; overflow:hidden; }
  body {
    font-family:"PingFang SC","Microsoft YaHei","Noto Sans Thai",system-ui,sans-serif;
    background:radial-gradient(circle at 50% 35%, #2b2440, #100c1e 72%);
    color:#f4f1ff; height:100vh; display:flex; flex-direction:column;
    align-items:center; justify-content:center; position:relative;
  }
  .snow { position:fixed; inset:0; overflow:hidden; pointer-events:none; z-index:0; }
  .snow i { position:absolute; top:-10px; color:rgba(255,255,255,.75); animation:fall linear infinite; }
  @keyframes fall { to { transform:translateY(105vh) rotate(360deg); opacity:.15; } }
  .hint-top {
    position:absolute; top:12px; left:50%; transform:translateX(-50%);
    font-size:12px; color:rgba(255,255,255,.55); letter-spacing:1px; z-index:6; white-space:nowrap;
    padding:0 12px; text-align:center;
  }
  .home-btn {
    position:absolute; top:10px; left:12px; z-index:8;
    background:rgba(255,255,255,.12); border:1.5px solid rgba(255,255,255,.3); color:#fff;
    text-decoration:none; font-size:12px; padding:7px 12px; border-radius:999px;
    backdrop-filter:blur(6px); transition:background .15s,border-color .15s;
  }
  .home-btn:hover { background:rgba(255,255,255,.25); border-color:var(--accent); }
  #stage { position:relative; z-index:2; perspective:2200px; flex:1; min-height:0; display:flex; align-items:center; justify-content:center;
    width:100%; padding:36px 8px 92px; }
  #book { position:relative; width:min(94vw, 760px, calc((100vh - 150px) * 1.5)); aspect-ratio:3/2; transform-style:preserve-3d; }
  .board { position:absolute; top:0; height:100%; width:50%; background:linear-gradient(150deg,var(--night1),var(--night2)); }
  .board.left  { left:0;  border-radius:8px 0 0 8px; box-shadow:inset 4px 0 10px rgba(0,0,0,.4); }
  .board.right { left:50%;border-radius:0 8px 8px 0; box-shadow:inset -4px 0 10px rgba(0,0,0,.4); }
  .book-spine { position:absolute; top:0; left:50%; width:6px; height:100%; transform:translateX(-50%);
    background:linear-gradient(90deg,#0a0e22,#3a3358,#0a0e22); z-index:3; border-radius:3px; }
  .page-card {
    position:absolute; top:0; left:50%; width:50%; height:100%;
    transform-origin:left center; transform-style:preserve-3d;
    transition:transform .65s cubic-bezier(.4,.2,.2,1), z-index 0s;
  }
  .page-card .face {
    position:absolute; inset:0; backface-visibility:hidden; -webkit-backface-visibility:hidden;
    overflow:hidden; border-radius:0 8px 8px 0;
  }
  .page-card .front { background:#0e1330; }
  /* 左页：米白纸张文字页，与右页插画组成跨页（左文右图） */
  .page-card .back  { background:linear-gradient(155deg,#fffaf0,#f0e5cf); transform:rotateY(180deg);
    border-radius:8px 0 0 8px; box-shadow:inset 5px 0 14px rgba(90,60,20,.16);
    display:flex; align-items:center; justify-content:center; padding:12% 12%; }
  .page-card .back .txt { color:#3b2f24; font-size:15px; line-height:1.95; text-align:center;
    word-break:break-word; max-height:100%; overflow:auto; font-weight:500; letter-spacing:.3px; }
  .page-card .back .pn { position:absolute; bottom:13px; left:0; right:0; text-align:center;
    font-size:12px; color:#a78e6b; letter-spacing:2px; }
  .page-card .img { position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }
  .page-card .pg  { position:absolute; top:10px; right:14px; font-size:13px; font-weight:700;
    color:var(--accent); background:rgba(8,10,26,.6); padding:2px 10px; border-radius:999px; }
  .page-card.is-cover .front { background:linear-gradient(150deg,var(--night1),var(--night2));
    display:flex; flex-direction:column; align-items:center; justify-content:center; gap:10px;
    text-align:center; padding:16px; }
  .page-card.is-cover .kicker { font-size:13px; letter-spacing:5px; color:var(--accent); }
  .page-card.is-cover h1 { font-size:24px; font-weight:800; line-height:1.4; color:#fff; text-shadow:0 4px 14px rgba(0,0,0,.5); }
  .page-card.is-cover .hero { width:84px; height:84px; border-radius:50%; object-fit:cover;
    border:3px solid var(--accent); box-shadow:0 8px 20px rgba(0,0,0,.4); }
  .page-card.is-cover .hint { font-size:12px; color:rgba(255,255,255,.7); }
  .page-card.is-end .front { background:linear-gradient(150deg,var(--night1),var(--night2));
    display:flex; flex-direction:column; align-items:center; justify-content:center; gap:8px; text-align:center; }
  .page-card.is-end .big { font-size:40px; }
  .page-card.is-end .end { font-size:20px; font-weight:800; color:var(--accent); letter-spacing:4px; }
  .page-card.is-end .sub { font-size:12px; color:rgba(255,255,255,.6); }
  .bar { position:fixed; left:0; right:0; bottom:0; z-index:20; display:flex; gap:8px; flex-wrap:wrap;
    justify-content:center; align-content:center; padding:10px 10px calc(10px + env(safe-area-inset-bottom,0px));
    background:linear-gradient(0deg, rgba(8,10,26,.92), rgba(8,10,26,.72) 70%, rgba(8,10,26,0));
    backdrop-filter:blur(4px); }
  .bar button, .bar a {
    background:rgba(255,255,255,.1); border:1.5px solid rgba(255,255,255,.22); color:#fff;
    font-size:14px; padding:9px 15px; border-radius:999px; cursor:pointer; text-decoration:none;
    backdrop-filter:blur(6px); transition:background .15s; display:flex; align-items:center; gap:6px;
  }
  .bar button:hover, .bar a:hover { background:rgba(255,255,255,.22); }
  .bar button.on { background:var(--accent); color:#1b2440; border-color:var(--accent); font-weight:700; }
  .bar button.playall { background:var(--accent); color:#1b2440; border-color:var(--accent); font-weight:700; }
  .bar button.playall:hover { background:#ffe0a0; }
  .bar button:disabled { opacity:.35; cursor:not-allowed; }
  .hint-bottom { position:fixed; left:0; right:0; bottom:62px; z-index:19; font-size:11px; color:rgba(255,255,255,.45);
    white-space:normal; max-width:94vw; margin:0 auto; padding:0 12px; text-align:center; line-height:1.4;
    pointer-events:none; }
  .ready-flag { position:absolute; top:34px; left:50%; transform:translateX(-50%);
    font-size:11px; color:#7fd77f; z-index:6; opacity:0; }
  /* 全屏模式：书铺满可用区域，控制条仍悬浮在最上层 */
  body:fullscreen #stage, body:-webkit-full-screen #stage { padding:40px 8px 84px; }
  body:fullscreen #book, body:-webkit-full-screen #book { width:min(96vw, calc((100vh - 140px) * 1.5)); }
  .fs-btn { position:absolute; top:10px; right:12px; z-index:8;
    background:rgba(255,255,255,.12); border:1.5px solid rgba(255,255,255,.3); color:#fff;
    font-size:12px; padding:7px 12px; border-radius:999px; cursor:pointer;
    backdrop-filter:blur(6px); transition:background .15s,border-color .15s; }
  .fs-btn:hover { background:rgba(255,255,255,.25); border-color:var(--accent); }
  @media (max-width:480px){
    .page-card .back .txt{font-size:12px;line-height:1.8;padding:0}
    .page-card .back{padding:10% 9%}
    .page-card.is-cover h1{font-size:19px}
    .bar button,.bar a{font-size:12px;padding:8px 10px}
    .hint-top,.hint-bottom{display:none}
    .home-btn,.fs-btn{font-size:11px;padding:6px 10px}
    #stage{padding:34px 4px 88px}
  }
</style>
</head>
<body>
<div class="snow" id="snow"></div>
<a class="home-btn" href="../index.html">@@TOC@@</a>
<button class="fs-btn" id="fullscreen" title="@@FS_TITLE@@">@@FS@@</button>
<div class="hint-top">@@TOP_HINT@@</div>
<div class="ready-flag" id="ready">✔</div>

<div id="stage">
  <div id="book">
    <div class="board left"></div>
    <div class="board right"></div>
  </div>
</div>

<div class="bar">
  <a href="../../index.html">@@BACK@@</a>
  <button id="prev">@@PREV@@</button>
  <button id="read">@@READ@@</button>
  <button id="playall" class="playall">@@PLAYALL@@</button>
  <button id="bgm">@@BGM@@</button>
  <button id="auto">@@AUTO@@</button>
  <button id="next">@@NEXT@@</button>
</div>
<div class="hint-bottom" id="hintEl">@@HINT_NORMAL@@</div>

<script>
"use strict";
var CAP = @@CAP@@;
var TITLE = "@@TITLE@@";
var KICKER = "@@KICKER@@";
var COVER_HINT = "@@COVER_HINT@@";
var END_TXT = "@@END@@";
var END_SUB = "@@END_SUB@@";
var PAGES_LABEL = "@@PAGES_LABEL@@";
var HINT_NORMAL = "@@HINT_NORMAL@@";
var HINT_READING = "@@HINT_READING@@";
var BGM_ON = "@@BGM@@", BGM_OFF = "@@BGM_OFF@@";
var AUTO_ON = "@@AUTO@@", AUTO_OFF = "@@AUTO_OFF@@";
var PLAYALL_ON = "@@PLAYALL@@", PLAYALL_OFF = "@@PLAYALL_OFF@@";
var HINT_PLAYING = "@@HINT_PLAYING@@";
var FS_ON = "@@FS_ON@@", FS_OFF = "@@FS_OFF@@";
var IMG = "@@IMG_PREFIX@@", HERO = "@@HERO@@", BGM_SRC = "@@BGM_SRC@@", AUD = "@@AUD_PREFIX@@";

var N = 14;
var cur = 0, busy = false;
var bookEl = document.getElementById("book");

function pad(x){ return (x<10?"0":"")+x; }
function esc(s){ return String(s).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;"); }

for (var i = 0; i < N; i++) {
  var c = document.createElement("div");
  c.className = "page-card";
  var front = document.createElement("div"); front.className = "face front";
  var back = document.createElement("div"); back.className = "face back";
  // 左页文字：翻到第 N 页时，左边露出的是第 N-1 张纸的背面，
  // 所以每张纸的背面放「下一页」的字幕，使左文右图永远配对。
  var textPage = i + 1;
  var capText = CAP[textPage] || "";
  back.innerHTML = capText
    ? '<div class="txt">' + esc(capText) + '</div><div class="pn">' + textPage + '</div>'
    : '<span>· ' + esc(TITLE) + ' ·</span>';
  if (i === 0) {
    c.classList.add("is-cover");
    front.innerHTML =
      '<div class="kicker">' + esc(KICKER) + '</div>' +
      '<h1>' + esc(TITLE).replace(/\n/g,"<br/>") + '</h1>' +
      '<img class="hero" src="' + HERO + '" alt="hero" />' +
      '<div class="hint">👉 ' + esc(COVER_HINT) + '</div>';
  } else if (i === N - 1) {
    c.classList.add("is-end");
    front.innerHTML = '<div class="big">@@END_ICON@@</div><div class="end">THE END · ' + esc(END_TXT) +
      '</div><div class="sub">' + esc(END_SUB) + '</div>';
  } else {
    front.innerHTML =
      '<img class="img" src="' + IMG + 'page_' + pad(i) + '.png" alt="p' + i + '" loading="lazy" />' +
      '<span class="pg">' + i + '</span>';
  }
  c.appendChild(front); c.appendChild(back); bookEl.appendChild(c);
}
var spine = document.createElement("div"); spine.className = "book-spine"; bookEl.appendChild(spine);
var cards = Array.prototype.slice.call(bookEl.querySelectorAll(".page-card"));

function relayout(){
  for (var i = 0; i < N; i++) {
    var z, rot;
    if (i < cur) { z = i + 1; rot = "-180deg"; }
    else { z = N - i; rot = "0deg"; }
    cards[i].style.zIndex = z;
    cards[i].style.transform = "rotateY(" + rot + ")";
  }
}
function goTo(target){
  if (busy || target < 0 || target > N - 1 || target === cur) return;
  busy = true; cur = target; relayout();
  setTimeout(function(){ busy = false; updateUI(); if (autoOn) playPageVoice(cur); }, 680);
}
function next(){ goTo(cur + 1); }
function prev(){ goTo(cur - 1); }

var voice = new Audio(); voice.volume = 0.95;
var bgmAudio = new Audio(BGM_SRC); bgmAudio.loop = true; bgmAudio.volume = 0.32;
var audioUnlocked = false, autoOn = false, bgmOn = false;
function playPageVoice(idx){
  if (idx < 1 || idx > 12) return;
  voice.pause(); voice.src = AUD + "page_" + pad(idx) + ".mp3"; voice.currentTime = 0;
  voice.play().catch(function(){});
}
function stopAudio(){ try{ voice.pause(); voice.currentTime = 0; }catch(e){} }
function playBgm(){ try{ bgmAudio.volume = .3; bgmAudio.currentTime = 0;
  var p = bgmAudio.play(); if (p && p.catch) p.catch(function(){}); }catch(e){}
  bgmOn = true; bgmBtn.classList.add("on"); bgmBtn.textContent = BGM_OFF; }
function stopBgm(){ if (!bgmOn) return; try{ bgmAudio.pause(); }catch(e){}
  bgmOn = false; bgmBtn.classList.remove("on"); bgmBtn.textContent = BGM_ON; }

var readBtn = document.getElementById("read");
var bgmBtn  = document.getElementById("bgm");
var autoBtn = document.getElementById("auto");
var playAllBtn = document.getElementById("playall");
var playAllOn = false;
function updateUI(){
  var p = (cur >= 1 && cur <= 12) ? cur : 0;
  readBtn.disabled = !p;
  document.getElementById("prev").disabled = (cur === 0);
  document.getElementById("next").disabled = (cur === N - 1);
}
document.getElementById("next").addEventListener("click", function(){ if(playAllOn) stopPlayAll(); next(); });
document.getElementById("prev").addEventListener("click", function(){ if(playAllOn) stopPlayAll(); prev(); });
readBtn.addEventListener("click", function(){ audioUnlocked = true; playPageVoice(cur); });
bgmBtn.addEventListener("click", function(){ audioUnlocked = true; if(bgmAudio.paused) playBgm(); else stopBgm(); });
autoBtn.addEventListener("click", function(){
  audioUnlocked = true; autoOn = !autoOn;
  autoBtn.classList.toggle("on", autoOn);
  autoBtn.textContent = autoOn ? AUTO_OFF : AUTO_ON;
  document.getElementById("hintEl").textContent = autoOn ? HINT_READING : HINT_NORMAL;
  if (autoOn) playPageVoice(cur);
});
function stopPlayAll(){
  playAllOn = false; autoOn = false; stopAudio(); stopBgm();
  playAllBtn.classList.remove("on"); playAllBtn.textContent = PLAYALL_ON;
  autoBtn.classList.remove("on"); autoBtn.textContent = AUTO_ON;
  document.getElementById("hintEl").textContent = HINT_NORMAL;
}
function startPlayAll(){
  audioUnlocked = true; playAllOn = true; autoOn = true;
  playAllBtn.classList.add("on"); playAllBtn.textContent = PLAYALL_OFF;
  autoBtn.classList.add("on"); autoBtn.textContent = AUTO_OFF;
  document.getElementById("hintEl").textContent = HINT_PLAYING;
  if (!bgmOn) playBgm();
  // 从第1页开始；goTo 会因 autoOn 自动朗读
  if (cur === 0) { goTo(1); }
  else { cur = 0; relayout(); setTimeout(function(){ goTo(1); }, 120); }
}
playAllBtn.addEventListener("click", function(){
  if (playAllOn){ stopPlayAll(); return; }
  startPlayAll();
});
var hintEl = document.getElementById("hintEl");
var fsBtn = document.getElementById("fullscreen");
function isFull(){ return !!(document.fullscreenElement || document.webkitFullscreenElement); }
function syncFsBtn(){ fsBtn.textContent = isFull() ? FS_OFF : FS_ON; fsBtn.classList.toggle("on", isFull()); }
fsBtn.addEventListener("click", function(){
  try{
    if (isFull()){
      if (document.exitFullscreen) document.exitFullscreen();
      else if (document.webkitExitFullscreen) document.webkitExitFullscreen();
    } else {
      var el = document.body;
      if (el.requestFullscreen) el.requestFullscreen();
      else if (el.webkitRequestFullscreen) el.webkitRequestFullscreen();
    }
  }catch(e){}
});
document.addEventListener("fullscreenchange", syncFsBtn);
document.addEventListener("webkitfullscreenchange", syncFsBtn);
syncFsBtn();
function onNarrEnded(){
  if (!autoOn || cur < 0) return;
  if (cur >= N - 2){
    autoOn = false;
    if (playAllOn){ stopPlayAll(); }
    else { stopAudio(); autoBtn.classList.remove("on"); autoBtn.textContent = AUTO_ON;
      hintEl.textContent = HINT_NORMAL; }
    stopBgm(); return;
  }
  setTimeout(function(){ if (autoOn) goTo(cur + 1); }, 900);
}
voice.addEventListener("ended", onNarrEnded);
document.getElementById("stage").addEventListener("click", function(e){
  if (playAllOn) stopPlayAll();
  var r = bookEl.getBoundingClientRect();
  if (e.clientX > r.left + r.width / 2) next(); else prev();
});
document.addEventListener("keydown", function(e){
  if (e.key === "ArrowRight" || e.key === " ") { e.preventDefault(); if(playAllOn) stopPlayAll(); next(); }
  if (e.key === "ArrowLeft") { e.preventDefault(); if(playAllOn) stopPlayAll(); prev(); }
});
(function(){
  var s = document.getElementById("snow");
  for (var i = 0; i < 40; i++){
    var d = document.createElement("i"); d.textContent = "❄";
    d.style.left = (Math.random()*100)+"vw";
    d.style.fontSize = (8 + Math.random()*14) + "px";
    d.style.animationDuration = (6 + Math.random()*9) + "s";
    d.style.animationDelay = (-Math.random()*12) + "s";
    d.style.opacity = (0.3 + Math.random()*0.5);
    s.appendChild(d);
  }
})();
relayout(); updateUI(); document.getElementById("ready").style.opacity = "1";
</script>
</body>
</html>
'''


def pick_hero(book):
    ch = book / "characters"
    if not ch.exists():
        return "../characters/hero.png"
    pngs = sorted(ch.glob("*.png"))
    for p in pngs:
        if "model" in p.name.lower() or "hero" in p.name.lower():
            return "../characters/" + p.name
    return "../characters/" + (pngs[0].name if pngs else "hero.png")


def build(book):
    meta = json.loads((book / "meta.json").read_text(encoding="utf-8"))
    langs = meta.get("languages", ["zh"])
    titles = meta.get("title", {})
    if not isinstance(titles, dict):
        titles = {"zh": str(titles)}
    hero = pick_hero(book)
    made = []
    for lang in langs:
        ui = LANG_UI.get(lang)
        if not ui:
            print(f"  跳过语言 {lang}：LANG_UI 未定义")
            continue
        src = book / ui["source"]
        if not src.exists():
            print(f"  跳过语言 {lang}：缺字幕源 {src.name}")
            continue
        data = json.loads(src.read_text(encoding="utf-8"))
        caps = {}
        for pg in data.get("pages", []):
            n = pg.get("page") or pg.get("page_number")
            txt = pg.get("story_text") or pg.get("th") or ""
            if n:
                caps[int(n)] = txt
        if not caps:
            print(f"  跳过语言 {lang}：字幕为空")
            continue
        title = titles.get(lang) or data.get("title") or meta.get("book_id", "")
        out = {
            "DOC_LANG": ui["doc_lang"], "TITLE": title, "KICKER": ui["kicker"],
            "COVER_HINT": ui["cover_hint"], "END": ui["end"], "END_SUB": ui["end_sub"],
            "TOP_HINT": ui["top_hint"], "PAGES_LABEL": ui["pages_label"] % len(caps),
            "PREV": ui["prev"], "READ": ui["read"], "BGM": ui["bgm"], "BGM_OFF": ui["bgm_off"],
            "AUTO": ui["auto"], "AUTO_OFF": ui["auto_off"], "NEXT": ui["next"], "BACK": ui["back"],
            "HINT_NORMAL": ui["hint_normal"], "HINT_READING": ui["hint_reading"],
            "TOC": ui["toc"], "END_ICON": meta.get("end_icon", "⭐"),
            "PLAYALL": ui["playall"], "PLAYALL_OFF": ui["playall_off"],
            "HINT_PLAYING": ui["hint_playing"],
            "FS": ui["fullscreen"], "FS_OFF": ui["fullscreen_off"],
            "FS_TITLE": ui["fullscreen"], "FS_ON": ui["fullscreen"],
            "CAP": json.dumps(caps, ensure_ascii=False),
            "IMG_PREFIX": "../pages/", "HERO": hero,
            "BGM_SRC": "../bgm/reading.mp3", "AUD_PREFIX": "audio/",
        }
        html = TPL
        for k, v in out.items():
            html = html.replace("@@" + k + "@@", str(v))
        lang_dir = book / lang
        lang_dir.mkdir(exist_ok=True)
        target = lang_dir / "book-3d.html"
        target.write_text(html, encoding="utf-8")
        made.append(f"{lang}({len(caps)}页)")
    print(f"  {book.name}: " + ", ".join(made) if made else f"  {book.name}: 无输出")


if __name__ == "__main__":
    args = sys.argv[1:]
    if args:
        books = [ROOT / args[0]]
    else:
        books = [p for p in ROOT.iterdir() if (p / "meta.json").exists() and p.is_dir()]
    print(f"生成 3D 阅读页，共 {len(books)} 本书")
    for b in books:
        build(b)
