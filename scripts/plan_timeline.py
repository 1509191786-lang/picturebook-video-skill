#!/usr/bin/env python3
"""把旁白时长 + 图片 + 字幕算成 Concat 时间轴计划。

    python plan_timeline.py --dir . --name 勇敢的小兔子

读：lines.json、audio/durations.json、images/*.png（跳过 00_character*）
写：timeline_plan.json（贴进 references/concat-recipe.md 的 JS 里）
"""

import argparse
import json
import os

LEAD = 0.4        # 旁白比画面晚 0.4 秒进来
TAIL = 1.5        # 每幕旁白结束后留 1.5 秒
LAST_TAIL = 2.7   # 最后一幕多留一点
CAP_TAIL = 0.5    # 字幕比旁白晚一点收
ZOOMS = [1.05, 1.06, 1.07]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    ap.add_argument("--name", required=True)
    ap.add_argument("--lead", type=float, default=LEAD)
    ap.add_argument("--tail", type=float, default=TAIL)
    ap.add_argument("--last-tail", type=float, default=LAST_TAIL)
    ap.add_argument("--min-len", type=float, default=6.0, help="单幕最短时长，太短会显得赶")
    args = ap.parse_args()

    root = os.path.abspath(args.dir)
    with open(os.path.join(root, "lines.json"), encoding="utf-8-sig") as fh:
        data = json.load(fh)
    raw = data["lines"] if isinstance(data, dict) else data
    lines = [e if isinstance(e, dict) else {"text": e, "caption": e} for e in raw]

    with open(os.path.join(root, "audio", "durations.json"), encoding="utf-8-sig") as fh:
        durs = json.load(fh)

    imgs = sorted(f for f in os.listdir(os.path.join(root, "images"))
                  if f.lower().endswith(".png") and not f.startswith("00_character"))
    if len(imgs) != len(lines) or len(durs) != len(lines):
        raise SystemExit(f"数量不一致：图 {len(imgs)} / 旁白 {len(durs)} / 句子 {len(lines)}")

    scenes, t = [], 0.0
    for i, (line, dur, img) in enumerate(zip(lines, durs, imgs)):
        tail = args.last_tail if i == len(lines) - 1 else args.tail
        length = round(max(dur + tail, args.min_len), 2)
        voice_start = round(t + args.lead, 2)
        cap_end = min(round(voice_start + dur + CAP_TAIL, 2), round(t + length - 0.2, 2))
        scenes.append({
            "i": i + 1,
            "image": img,
            "start": round(t, 2),
            "len": length,
            "voiceStart": voice_start,
            "voiceLen": round(dur, 2),
            "caption": line.get("caption") or line["text"],
            "captionStart": voice_start,
            "captionEnd": cap_end,
            "zoomTo": ZOOMS[i % len(ZOOMS)],
        })
        t = round(t + length, 2)

    plan = {
        "name": args.name,
        "total": round(t, 2),
        "images": imgs,
        "scenes": scenes,
        "music": {"file": "music.wav", "len": round(t, 2),
                  "volume": 0.22, "fadeIn": 2.0, "fadeOut": 2.5},
    }

    out = os.path.join(root, "timeline_plan.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(plan, fh, ensure_ascii=False, indent=1)

    print(f"{'#':<3}{'图':<20}{'起点':>7}{'长度':>7}{'旁白':>7}{'字幕止':>8}{'放大':>7}")
    for s in scenes:
        print(f"{s['i']:<3}{s['image']:<20}{s['start']:>7.1f}{s['len']:>7.1f}"
              f"{s['voiceStart']:>7.1f}{s['captionEnd']:>8.1f}{s['zoomTo']:>7.2f}")
    print(f"\n全片 {plan['total']:.1f}s  ->  {out}")
    if plan["total"] > 62:
        print("超过 62 秒：回去删句或改短第 2、4 句。")
        return 1
    long_caps = [s["i"] for s in scenes if len(s["caption"]) > 26]
    if long_caps:
        print(f"字幕偏长（>26 字）：第 {long_caps} 幕，考虑截短。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
