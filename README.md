# 绘本视频 Skill（picturebook-video-skill）

一个为 OpenCode / Codex 等 Agent 编写的 **Skill**：从零制作一部 50~60 秒的**手绘绘本短视频**（1920×1080 / 30fps / H.264），并同步产出脚本分镜表与发布文案。

```
故事 → 6 句旁白分镜 → 原创角色设定图 → 6 张 2K 钢笔线稿水彩插画
     → edge-tts 中文童声旁白 → 本地合成音乐盒配乐
     → Concat 自动剪辑（缓慢推拉 / 叠化 / 字幕）→ 导出校验交付
```

## 特点

- **全自动流水线**：Agent 按 `SKILL.md` 的步骤依次执行，脚本全部参数化、可复现
- **原创合规**：只生成原创角色，内置版权合规检查（不碰第三方 IP 形象）
- **风格锁定**：先出一张角色设定图，后续 6 张分镜插画全部以它为参考图
- **音频本地合成**：旁白走 edge-tts，配乐为脚本实时合成的 3/4 拍音乐盒旋律，三套可轮换
- **交付即校验**：自动核验分辨率、帧率、码率、响度（−20~−21 dB），不达标回炉重剪

## 示例成片

4 部全自动产出的绘本短片（演示版，1080p / H.264 / 约 3.5Mbps）：

| 视频 | 说明 |
|---|---|
| [勇敢的小兔子](examples/勇敢的小兔子.mp4) | 原创角色，55 秒绘本短片 |
| [小猫咪的秘密](examples/小猫咪的秘密.mp4) | 原创角色，55 秒绘本短片 |
| [稻草人](examples/稻草人.mp4) | 原创角色，55 秒绘本短片 |
| [窗边的小花](examples/窗边的小花.mp4) | 原创角色，55 秒绘本短片 |

> 仓库中为演示压缩版；原始成片规格为 1920×1080 / 30fps / H.264 (Main) / AAC 192k，约 45~70 MB。

## 目录结构

```
├── SKILL.md                  # 技能主文档（Agent 按此执行）
├── examples/                 # 示例成片（4 部）
├── assets/
│   ├── 发布文案_模板.md       # 视频标题 / 简介 / 话题模板
│   └── 脚本与分镜_模板.md    # 6 幕分镜表 + 视觉规范模板
├── references/
│   ├── concat-recipe.md     # Concat MCP 剪辑配方（JS 代码）
│   ├── prompts.md            # 设定图 / 分镜插画提示词模板
│   └── series-log.md         # 系列记录（已用过的收束句式，防重复）
└── scripts/
    ├── gen_images.py         # Agnes 出图（429 自动退避，支持参考图）
    ├── tts.py                # edge-tts 旁白 + 时长统计
    ├── make_music.py         # 音乐盒配乐合成（3 套旋律）
    ├── plan_timeline.py      # 时间轴计划生成
    └── check_and_deliver.py  # 成片校验与交付
```

## 环境要求

| 依赖 | 说明 |
|---|---|
| OpenCode | 提供 `execute`（Code Mode）与 skill 运行时 |
| Agnes API | 出图模型 `agnes-image-2.5-flash`，需设置 `AGNES_API_KEY`、`AGNES_BASE_URL` |
| Python | `edge_tts`、`numpy`、`scipy` |
| ffmpeg / ffprobe | 在 PATH 中 |
| [Concat](https://concat.video/) | 免费开源视频剪辑器，开启 设置 → 自动化 →「脚本和外部应用」（MCP window 模式） |

## 安装

把本仓库整个目录复制到 OpenCode 的 skills 目录（默认 `~/.config/opencode/skills/`）：

```bash
git clone https://github.com/1509191786-lang/picturebook-video-skill
# 复制目录内容到 skills 目录，重启或 /reload 即可
```

## 使用

对 Agent 说：

> 做一部 50 秒的绘本视频，故事关于 ……

Skill 会自动完成全流程，交付：

| 产出 | 规格 |
|---|---|
| `<名字>.mp4` | 1920×1080 / 30fps / H.264 / AAC，约 50~60 MB |
| `脚本与分镜.md` | 6 幕分镜表 + 视觉规范 + 版权合规说明 |
| `发布文案.md` | 标题 + ≤300 字简介（含 AI 生成标注）+ 话题 |
| `timeline_plan.json` | 时间轴计划文件 |

## 许可证

MIT License，见 [LICENSE](LICENSE)。
