---
name: 绘本视频skill
description: 从零做一部 50~60 秒的手绘绘本短视频：写 6 句旁白分镜 → 生成原创角色设定图与 6 张 2K/16:9 钢笔线稿水彩插画（Agnes agnes-image-2.5-flash）→ edge-tts 中文旁白 → 本地合成音乐盒配乐 → Concat 剪辑（缓慢推拉、叠化、字幕）→ 导出 1920×1080 H.264 并校验交付，同时产出脚本分镜与发布标题/简介/话题。Use when the user wants an original illustrated storybook video (绘本视频、绘本动画、睡前故事、儿童故事短片、手绘绘本、picture-book video、kids story video) produced end to end, or asks to continue this series with a new episode. 不用于剪辑已有实拍视频，不用于改编第三方 IP。
---

# 绘本视频skill

## 产出

一部约 55 秒的绘本短片，加三份文字文件：

| 交付物 | 规格 |
|---|---|
| `<名字>.mp4` | 1920×1080 / 30fps / H.264（Main）/ AAC 192k 48kHz，约 50~60 MB |
| `脚本与分镜.md` | 6 幕分镜表 + 视觉规范 + 版权合规 |
| `发布文案.md` | 标题 + ≤300 字简介（含 AI 标注）+ 话题 |
| `timeline_plan.json` | 时间轴计划，Concat 建轴时逐字段消费 |

6 个分镜 = 6 张插画 = 6 句旁白。旁白每句 20~30 字，第 6 句是收束定义。

## 0. 环境前提（缺一条就停下说明，别硬跑）

- Concat 窗口开着，且 设置 → 自动化 → "脚本和外部应用" 已开（MCP `concat` 是 window 模式）。先 `concat_version` 探活，`mcp.mode` 应为 `window`。
- `AGNES_API_KEY`、`AGNES_BASE_URL=https://api.agnes-ai.cn/v1` 已设置。
- python + `edge_tts` + `numpy`/`scipy`；`ffmpeg`/`ffprobe` 在 PATH。
- 视频只落 D:。C: 只放 Concat 工程，且工程必须在 `C:\Users\MSI` 下（window 模式写盘限制）。开工前后都查 C: 剩余空间。
- 免费额度有 API 速率限制：出图一次 1~2 张、间隔 10~12 秒；并行 3 张必 429。

## 1. 先写文字，再画

建工作目录 `D:\手机文件\open code\绘本视频_<名字>\`，写 `lines.json`：

```json
{"voice":"zh-CN-XiaoxiaoNeural","rate":"-6%","lines":[
  {"text":"旁白正文（20~30 字）。","caption":"字幕，可只留前半句"},
  {"text":"…"}
]}
```

写故事时守这几条：

- 只写原创角色。不得出现维尼、彼得兔、好饿的毛毛虫等第三方 IP 的形象、名字、配色组合。
- 面向儿童：无血腥、无尖牙黑影、无突然巨响。危险要可解决，结尾要落地在安全里。
- 冲突必须具体（一片叶子落下 → 树枝压住小田鼠），不要抽象情绪独白。
- 第 6 句给一句可记的定义，句式「X 不是 A。是 B。」或同等力度的一句。
- **每集换一种收束说法**，不与已发过的重复。已用过的定义见 `references/series-log.md`。
- 字幕每行 ≤ 22 字，超过就截到句号/逗号处。

按 `assets/脚本与分镜_模板.md` 写 `脚本与分镜.md`（6 行表格 + 视觉规范 + 合规段）。

## 2. 角色设定图（锁形象用，不进片）

一张 2K 16:9 设定图，定死外形与画风，后面 6 张都拿它当参考图。prompt 用 `references/prompts.md` 的「设定图模板」，把角色外形写成一句可核对的特征串（如「浅灰褐短毛，白肚皮，圆黑眼睛，左耳尖微微下垂，无衣物配饰」）。

```bash
python scripts/gen_images.py --prompts prompts_character.json --out images --size 2K --ratio 16:9
```

## 3. 画 6 张分镜插画

```bash
python scripts/gen_images.py --prompts prompts_scenes.json --out images --ref images/00_character.png --gap 12
```

- prompt 用 `references/prompts.md` 的「分镜模板」；**每张都必须带** `One single scene, full frame, no character sheet, no repeated copies of the character, no text, no border`。
- 指名角色时用肯定句（"a small grey-brown rabbit with a white belly"），再补否定的颜色（"NOT orange, NOT a bear"）。
- 免费额度下顺序出图，脚本自带 429 退避；不要手动并发。
- 逐张看。出现多格排版、角色走了样、多出第二个角色、画面里有文字 → 重画，存 `0X_name_v2.png`，最后在 `timeline_plan.json` 里替换文件名，别覆盖旧图。

## 4. 旁白

```bash
python scripts/tts.py --dir .        # 读 lines.json，写 audio/scene1..6.mp3 和 audio/durations.json
```

固定 `zh-CN-XiaoxiaoNeural`、`rate -6%`（慢一点，童声语速）。跑完读 `durations.json`，任何一句超过 9.5 秒就把那句改短。

## 5. 配乐

用第 4 步打印的「预估成片」加 12 秒，出音乐（多出来的会被 Concat 裁掉）：

```bash
python scripts/make_music.py --seconds <预估成片+12> --melody 1 --out audio/music.wav
```

- `--melody` 1/2/3 各是一套 3/4 拍音乐盒旋律，**每集换一套**，同一集不要复用上一集的。
- 音乐只做底：Concat 里音量 0.22。

## 6. 建时间轴（Concat）

```bash
python scripts/plan_timeline.py --dir . --name <名字>
```

它会读 `durations.json` + `images/` + `lines.json`，算出每幕长度、旁白起点、字幕起止、缩放目标，写 `timeline_plan.json`，并打印总长。规则：

- 每幕长度 = 旁白时长 + 1.5 秒，最短 6 秒；最后一幕 + 2.7 秒（留白收尾）。
- 旁白起点 = 幕起点 + 0.4 秒；音量 1.45。
- 字幕起 = 旁白起点，止 = 旁白结束 + 0.5 秒。
- 音乐 = 全片长，音量 0.22，淡入 2 秒、淡出 2.5 秒。
- 插画每张 1.0 → 1.05~1.07 的缓慢放大；第 2~6 张入场 0.8 秒 `concat.dissolve` 叠化。

把 `references/concat-recipe.md` 里的 JS 贴进 `execute`，把 `plan` 换成 `timeline_plan.json` 的内容，按里面的顺序跑。顺序不能乱：建工程 → 导入 → 排图 → 精剪 → 音轨 → 转场/关键帧 → 字幕 → 保存 → 看帧 → 导出。

导出参数固定：`width:1920, height:1080, rateNum:30, rateDen:1, codec:"h264", crf:18, preset:"slow", colorRange:"limited"`，输出写到工程目录 `out\<名字>.mp4`。

## 7. 校验与交付

```bash
python scripts/check_and_deliver.py --mp4 "<工程>\out\<名字>.mp4" --dest "D:\视频输出\C盘迁入\Concat_<名字>_导出" --move
```

它验：时长、1920×1080、30fps、h264、aac、音频码率、响度（平均 −20~−21 dB，峰值 −1~−3 dB）；然后复制到 D:，核对大小一致后再删 C: 里的 mp4。响度偏离就回 Concat 调音量重导，不要用 ffmpeg 二次处理。

最后写 `发布文案.md`（模板 `assets/发布文案_模板.md`）：标题带书名号 + 一句记忆点；简介 ≤300 字且必须含「本片画面与配音由 AI 生成」；话题 6 个。

## 常见坑

- **没 `project_save` 就导出** → 内存改动全丢。导出前必存。
- **`timeline_read` 在长脚本里偶发 `Unknown tool`** → 单独一个 `execute` 块读，或整体重跑该步。
- **id 靠猜** → 一律从 `timeline_read` / `media_import.createdId` 取。未知 id 会被静默跳过。
- **尺寸/偏移写像素** → 报错或错位。尺寸、offset、关键帧 `at` 都是 0..1 的比例。
- **字幕带背景板** → `style.background` 必须是 `""`，否则渲染成整条色带。
- **改单条字幕** → 用 `clip_update` 传完整 `text` 对象（含整套 style）+ `name`，不要只改 content。
- **图比画幅窄** → 2K/16:9 出图即 2624×1472，直接铺满；不要用 `clip_frame fill` 裁掉留白。
