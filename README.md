# HugoStory

以 Hugo 为主角的系列绘本，用 GitHub Pages 在线展示。每本书独立成一个目录，书内可选中文 / 泰文朗读版。

**所有绘本统一用 3D 立体翻页阅读**（`book-3d.html`）：像真书一样点右半页向前翻、左半页回翻，带朗读、背景音乐、自动朗读读毕自动翻页。

## 在线阅读

打开仓库首页 `index.html`（即 GitHub Pages 站点根）→ 点书封 → 选语言 → 3D 翻页。

## 目录结构

```
.
├── index.html              # 书架首页，由 tools/build_index.py 自动生成，别手改
├── build_index.py 在 tools/ 下
├── tools/
│   ├── build_index.py      # 扫所有书生成 index.html
│   └── build_3d.py         # 生成各语言的 3D 翻页阅读页（标准阅读器）
├── .nojekyll               # 让 GitHub Pages 不跳过下划线开头文件
└── hugo-xmas/              # 一本书一个目录
    ├── meta.json           # 书的元数据（书级，含各语言入口）
    ├── index.html          # 语言选择页（中文 / ไทย）
    ├── pages/              # 插画，中泰共用一份
    ├── characters/         # 主角定妆照，共用
    ├── bgm/                # 背景音乐，共用
    ├── story.json          # 中文故事源（字幕来源）
    ├── story_th_source.json# 泰文故事源（字幕来源）
    ├── zh/
    │   ├── book-3d.html      # 3D 翻页阅读页（Pages 阅读用，标准）
    │   ├── book.html         # 单文件离线版（内嵌图+音，约26MB）
    │   ├── book_external.html# 旧版外链阅读页（保留备份）
    │   └── audio/            # 中文配音
    └── th/
        ├── book-3d.html      # 3D 翻页阅读页
        ├── book.html
        ├── book_external.html
        └── audio/            # 泰文配音
```

**为什么要 zh/ th/ 分开**：中泰共用插画和 BGM（放在书根），但配音和朗读文本不同，各自独立。加新语言就是新建一个语言子目录。

## 加一本新书

1. 在根目录建 `books/<book_id>/`（如 `hugo-colors/`）。
2. 按上面的结构放：书根的 `pages/`、`characters/`、`bgm/`、`meta.json`、`index.html`（语言选择页）。
3. 每种语言建一个子目录（`zh/`、`th/`…），放字幕源 json（含 `pages[].story_text`）和 `audio/`。
4. 写好 `meta.json`（照 `hugo-xmas/meta.json` 改）：`languages` 列出语言，`title` 按语言给标题，`reader` 指向 `<lang>/book-3d.html`。
5. 跑 `python tools/build_3d.py <book_id>` 生成各语言的 3D 翻页阅读页。
6. 跑一次 `python tools/build_index.py` 重新生成书架首页。

**加新语言**：在 `tools/build_3d.py` 的 `LANG_UI` 里加一个语言条目（界面文案），书里放对应字幕源，meta 的 `languages` 加上它，再跑 build_3d.py。

单文件版 `book.html` 是全内嵌的，可以直接双击离线看，不用改路径（非必须，可不做）。

## 发布到 GitHub Pages

仓库 → Settings → Pages → Build and deployment：
- Source 选 **Deploy from a branch**
- Branch 选 **main**，目录选 **/(root)**

保存后 `https://LunaseLCF.github.io/HugoStory/` 即可访问。每次 `git push` 后 1–2 分钟自动更新。

## 上传

```
git add .
git commit -m "加新书：hugo-xxx"
git push
```

## 注意

- 单文件版各约 26MB，两本合计 50MB+。GitHub 单文件上限 100MB、仓库软上限 1GB，书多了要留意体积。
- 别把 API key、token 提交进来。`.gitignore` 已屏蔽常见敏感文件。
- 配音是 edge-tts 合成的，不是真人录音。
