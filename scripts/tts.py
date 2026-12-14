#!/usr/bin/env python3
"""批量生成绘本旁白。

读 <dir>/lines.json，写 <dir>/audio/scene1..N.mp3 和 audio/durations.json。

    python tts.py --dir .

lines.json:
    {"voice": "zh-CN-XiaoxiaoNeural", "rate": "-6%",
     "lines": ["第一句", {"text": "第二句", "caption": "字幕可短一点"}]}
"""

import argparse
import asyncio
import json
import os
import subprocess
import sys

import edge_tts

DEFAULT_VOICE = "zh-CN-XiaoxiaoNeural"
DEFAULT_RATE = "-6%"
MAX_SECONDS = 9.5


def duration_of(p):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", p],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return float(out)


def load_lines(path):
    with open(path, encoding="utf-8-sig") as fh:
        data = json.load(fh)
    raw = data["lines"] if isinstance(data, dict) else data
    items = []
    for entry in raw:
        if isinstance(entry, str):
            items.append({"text": entry, "caption": entry})
        else:
            items.append({"text": entry["text"], "caption": entry.get("caption") or entry["text"]})
    return items, data.get("voice", DEFAULT_VOICE) if isinstance(data, dict) else DEFAULT_VOICE, \
        data.get("rate", DEFAULT_RATE) if isinstance(data, dict) else DEFAULT_RATE


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default=".")
    ap.add_argument("--lines", default=None, help="默认 <dir>/lines.json")
    ap.add_argument("--force", action="store_true", help="覆盖已有 mp3")
    args = ap.parse_args()

    root = os.path.abspath(args.dir)
    lines_path = args.lines or os.path.join(root, "lines.json")
    items, voice, rate = load_lines(lines_path)

    aud = os.path.join(root, "audio")
    os.makedirs(aud, exist_ok=True)

    durations = []
    for i, item in enumerate(items, 1):
        p = os.path.join(aud, f"scene{i}.mp3")
        if args.force or not os.path.exists(p):
            await edge_tts.Communicate(item["text"], voice, rate=rate).save(p)
        d = duration_of(p)
        durations.append(round(d, 3))
        flag = "  <-- 太长，改短" if d > MAX_SECONDS else ""
        print(f"scene{i}: {d:.2f}s  {len(item['text'])}字{flag}")

    with open(os.path.join(aud, "durations.json"), "w", encoding="utf-8") as fh:
        json.dump(durations, fh, ensure_ascii=False, indent=1)

    total = sum(durations) + 1.5 * (len(durations) - 1) + 2.7
    print(f"\n共 {len(durations)} 句，旁白 {sum(durations):.1f}s，预估成片 {total:.1f}s")
    if total > 62:
        print("超过 62 秒：删句或改短第 2、4 句。", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
