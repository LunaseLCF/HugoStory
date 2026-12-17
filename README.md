# HugoStory

以 Hugo 为主角的系列绘本，用 GitHub Pages 在线展示。每本书独立成一个目录，书内可选中文 / 泰文朗读版。

## 在线阅读

打开仓库首页 `index.html`（即 GitHub Pages 站点根）→ 点书封 → 选语言 → 翻页。

## 目录结构

```
.
├── index.html              # 书架首页，由 tools/build_index.py 自动生成，别手改
├── build_index.py 在 tools/ 下
├── tools/
│   └── build_index.py      # 扫所有书生成 index.html
├── .nojekyll               # 让 GitHub Pages 不跳过下划线开头文件
└── hugo-xmas/              # 一本书一个目录
    ├── meta.json           # 书的元数据（书级，含各语言入口）
    ├── index.html          # 语言选择页（中文 / ไทย）
    ├── pages/              # 插画，中泰共用一份
    ├── characters/         # 主角定妆照，共用
    ├── bgm/                # 背景音乐，共用
    ├── story.json          # 中文故事源
    ├── story_th.json       # 泰文故事源
    ├── zh/
    │   ├── book.html         # 单文件离线版（内嵌图+音，约26MB）
    │   ├── book_external.html# 外链版（Pages 阅读用，14KB）
    │   └── audio/            # 中文配音
    └── th/
        ├── book.html
        ├── book_external.html
        └── audio/            # 泰文配音
```

**为什么要 zh/ th/ 分开**：中泰共用插画和 BGM（放在书根），但配音和朗读文本不同，各自独立。加新语言就是新建一个语言子目录。

## 加一本新书

1. 在根目录建 `books/<book_id>/`（如 `hugo-colors/`）。
2. 按上面的结构放：书根的 `pages/`、`characters/`、`bgm/`、`meta.json`、`index.html`（语言选择页）。
3. 每种语言建一个子目录（`zh/`、`th/`…），放 `book.html`、`book_external.html`、`audio/`。
4. 外链版里图片路径用 `../pages/page_XX.png`，BGM 用 `../bgm/xxx.mp3`，音频用 `audio/page_XX.mp3`，返回链接 `../index.html`。
5. 写好 `meta.json`（照 `hugo-xmas/meta.json` 改）。
6. 跑一次 `python tools/build_index.py` 重新生成书架首页。

单文件版 `book.html` 是全内嵌的，可以直接双击离线看，不用改路径。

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
