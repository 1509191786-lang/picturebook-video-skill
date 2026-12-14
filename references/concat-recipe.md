# Concat 建轴配方（照抄，只替换 plan 和目录）

前提：Concat 窗口开着、自动化开着；`timeline_plan.json` 已由 `scripts/plan_timeline.py` 生成。

把下面整段贴进一次 `execute`。需要改的只有三处：`DIR`（素材目录）、`NAME`、`plan`（贴 `timeline_plan.json` 的全文）。

```js
const DIR  = "D:\\手机文件\\open code\\绘本视频_<名字>";   // images/ audio/ 所在目录
const NAME = "<名字>";                                   // 片子名，不带书名号

const plan = /* timeline_plan.json 全文 */ ;

const P = "C:\\Users\\MSI\\Videos\\Concat剪辑_" + NAME;

// ---- 工具函数：timeline_read 的返回结构两种形态都吃得下 ----
const asList = (v) => {
  if (!v) return [];
  if (Array.isArray(v)) return v;
  if (typeof v === "object") return Object.entries(v).map(([k, o]) => ({ id: k, ...(typeof o === "object" ? o : {}) }));
  return [];
};
const tracksOf = (tl) => asList(tl.tracks ?? tl.lanes ?? tl.track);
const clipsOf  = (tl) => asList(tl.clips ?? tl.items);
const laneOf   = (c) => c.track ?? c.trackId ?? c.lane ?? c.track_id;
const mediaOf  = (c) => c.mediaId ?? (typeof c.media === "string" ? c.media : c.media?.media)
                           ?? c.content?.media?.media;
const startOf  = (c) => c.start;
const lenOf    = (c) => c.end != null ? c.end - c.start
                       : (c.len ?? c.duration ?? c.length);
const byStart  = (a, b) => startOf(a) - startOf(b);

const ver = await tools.concat.concat_version();
if ((ver?.mcp?.mode ?? "window") !== "window") throw new Error("Concat 不是 window 模式，先开窗口+自动化");

// 1) 建工程（1080p30；工程必须在 C:\Users\MSI 下）
const proj = await tools.concat.project_create({
  location: "C:\\Users\\MSI\\Videos",
  name: "Concat剪辑_" + NAME,
  video: { width: 1920, height: 1080, rateNum: 30, rateDen: 1, colorSpace: "sdr" },
});
const path = typeof proj === "string" ? proj : (proj.path ?? proj.dir ?? P);

// 2) 导入素材，拿 createdId
const imp = async (file) => {
  const r = await tools.concat.media_import({ path, file });
  return r.createdId ?? r.id ?? r.mediaId ?? r;
};
const imgs = [];
for (const f of plan.images) imgs.push(await imp(DIR + "\\images\\" + f));
const voices = [];
for (let i = 1; i <= plan.scenes.length; i++) voices.push(await imp(DIR + "\\audio\\scene" + i + ".mp3"));
const musicId = await imp(DIR + "\\audio\\music.wav");

// 3) 图片排进主轨（默认键位 5 秒/张）
let tl0 = await tools.concat.timeline_read({ path });
const base = tracksOf(tl0).map(t => t.id ?? t.trackId)[0];
await tools.concat.clips_add_sequence({ path, mediaIds: imgs, start: 0, ...(base ? { trackId: base } : {}) });

// 4) 逐张精剪到计划长度（ripple，顺序不能反）
let tl = await tools.concat.timeline_read({ path });
const imgSet = new Set(imgs);
const imgClips = clipsOf(tl)
  .filter(c => imgSet.has(mediaOf(c)))
  .sort(byStart);
if (imgClips.length !== plan.scenes.length)
  throw new Error("图片片段数不对：" + imgClips.length + "，先 console.log(JSON.stringify(tl).slice(0,2000)) 看结构");

for (let i = 0; i < imgClips.length; i++) {
  const cur = lenOf(imgClips[i]);
  const delta = plan.scenes[i].len - cur;
  if (Math.abs(delta) > 0.005)
    await tools.concat.clip_trim({ path, clipId: imgClips[i].id, edge: "end", delta, ripple: true });
}

// 5) 音轨：加轨 → 读时间轴 → 取"新出现的那条"id（不要猜）
const newTrack = async () => {
  const before = new Set(tracksOf(await tools.concat.timeline_read({ path })).map(t => t.id ?? t.trackId));
  const r = await tools.concat.track_add({ path });
  const direct = r?.trackId ?? r?.id;
  if (direct) return direct;
  const after = tracksOf(await tools.concat.timeline_read({ path })).map(t => t.id ?? t.trackId);
  return after.find(id => !before.has(id));
};

// 6) 旁白：每句落在"幕起点 + 0.4 秒"，音量 1.45
const voiceTrack = await newTrack();
for (let i = 0; i < plan.scenes.length; i++) {
  const r = await tools.concat.clip_add({ path, mediaId: voices[i], trackId: voiceTrack, start: plan.scenes[i].voiceStart });
  const cid = r?.clipId ?? r?.id ?? clipsOf(await tools.concat.timeline_read({ path }))
    .filter(c => laneOf(c) === voiceTrack).sort(byStart)[i]?.id;
  if (cid) await tools.concat.clip_update({ path, clipId: cid, patch: { volume: 1.45 } });
}

// 7) 音乐：铺全长，音量 0.22，淡入 2 秒 / 淡出 2.5 秒
const musicTrack = await newTrack();
const mr = await tools.concat.clip_add({ path, mediaId: musicId, trackId: musicTrack, start: 0 });
let tl2 = await tools.concat.timeline_read({ path });
const mClip = clipsOf(tl2).filter(c => laneOf(c) === musicTrack).sort(byStart)[0];
const mId = mr?.clipId ?? mr?.id ?? mClip?.id;
const mEnd = mClip ? (mClip.end ?? mClip.start + lenOf(mClip)) : null;
if (mEnd != null && Math.abs(plan.total - mEnd) > 0.02)
  await tools.concat.clip_trim({ path, clipId: mId, edge: "end", delta: plan.total - mEnd });
await tools.concat.clip_update({ path, clipId: mId, patch: { volume: 0.22, fadeIn: 2.0, fadeOut: 2.5 } });

// 8) 画面：第 2~6 张 0.8 秒叠化；每张缓慢放大
for (let i = 0; i < imgClips.length; i++) {
  const clipId = imgClips[i].id;
  if (i > 0)
    await tools.concat.clip_update({ path, clipId, patch: { transitionIn: { id: "concat.dissolve", duration: 0.8 } } });
  await tools.concat.keyframe_set({ path, clipId, property: "scale", at: 0, value: 1.0 });
  await tools.concat.keyframe_set({ path, clipId, property: "scale", at: 1.0, value: plan.scenes[i].zoomTo });
}

// 9) 字幕：一次放整套（会自建字幕轨）
await tools.concat.captions_add({
  path,
  offsetY: 0.36,
  style: {
    background: "",
    color: "#f8f2e8",
    strokeColor: "#241a10",
    strokeWidth: 0.0035,
    shadow: true,
    fontFamily: "Microsoft YaHei",
    fontSize: 0.042,
    fontWeight: 600,
    lineHeight: 1.45,
    maxWidth: 0.82,
    align: "center",
  },
  captions: plan.scenes.map(s => ({ start: s.captionStart, end: s.captionEnd, text: s.caption })),
});

// 10) 保存 → 看两帧 → 导出
await tools.concat.project_save({ path });
// 看完下面两帧再继续：字幕没贴边、画面没撞边、叠化处没黑闪
// await tools.concat.preview_frame({ path, time: 2.0 });
// await tools.concat.preview_frame({ path, time: plan.scenes[3].start + 2.0 });

const out = path + "\\out\\" + NAME + ".mp4";
const exp = await tools.concat.export_start({
  path, output: out,
  width: 1920, height: 1080, rateNum: 30, rateDen: 1,
  codec: "h264", crf: 18, preset: "slow", colorRange: "limited",
});
console.log("export job", JSON.stringify(exp));
const done = await tools.concat.export_wait({ job: exp.job ?? exp.id, timeoutSeconds: 600 });
console.log("done", JSON.stringify(done), out);
```

## 参数表（实测值，别改）

| 项 | 值 |
|---|---|
| 工程位置 | `C:\Users\MSI\Videos\Concat剪辑_<名字>` |
| 画幅/帧率 | 1920×1080 / 30fps |
| 图片片段 | 每张 = 旁白时长 + 1.5s，末张 + 2.7s |
| 叠化 | `concat.dissolve`，0.8s，加在第 2~6 张的 `transitionIn` |
| 缩放 | `scale` 关键帧 1.0 → 1.05~1.07 |
| 旁白 | 幕起点 + 0.4s，`volume 1.45` |
| 音乐 | 铺满全片，`volume 0.22`，fadeIn 2.0 / fadeOut 2.5 |
| 字幕 | 见上方 style；`offsetY 0.36`（中心偏下） |
| 导出 | h264 / crf 18 / preset slow / limited / AAC 192k 48kHz |

## 踩过的坑

- 文件里时间存的是 ns，工具 API 收的是**秒**；关键帧 `at` 是 **0..1 的比例**。别混。
- `media_import` 的 id 在返回的 `createdId`。
- `clip_add` 的 id 在 `clipId`；拿不到就重读 `timeline_read` 按 `lane` + `start` 排序取第 i 条。
- `captions_add` 自建一条字幕轨（实测 `t37`），之后要改某一条，用 `clip_update` 传**完整** `text` 对象 + `name`。
- `timeline_read` 在长脚本里偶发 `Unknown tool 'timeline_read'` → 换一个 `execute` 块单独读；整个脚本重跑也安全（先 `project_create` 会撞名，所以重跑前把同名工程删掉或换名）。
- 导出前必须 `project_save`，否则改动全丢。
- 导出写 C:，`check_and_deliver.py --move` 才搬到 D: 并删掉 C: 的 mp4。
