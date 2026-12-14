#!/usr/bin/env python3
"""校验成片并交付到 D:（C: 只留工程，不留视频）。

    python check_and_deliver.py --mp4 "<工程>\\out\\<名字>.mp4" \
        --dest "D:\\视频输出\\C盘迁入\\Concat_<名字>_导出" --move

校验：1920×1080 / 30fps / h264 / aac 48k ~192k / 时长 45~65s / 响度。
复制到 D:，比对大小后（--move）删掉 C: 里的 mp4。
"""

import argparse
import json
import os
import shutil
import subprocess
import sys

WANT_W, WANT_H = 1920, 1080
MEAN_RANGE = (-23.0, -18.0)   # 目标 -20~-21 附近
PEAK_RANGE = (-6.0, -0.5)     # 目标 -1~-3


def probe(mp4):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries",
         "stream=codec_type,codec_name,width,height,r_frame_rate,bit_rate,sample_rate,channels",
         "-show_entries", "format=duration,size", "-of", "json", mp4],
        capture_output=True, text=True, check=True,
    ).stdout
    return json.loads(out)


def loudness(mp4):
    r = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-af", "volumedetect",
         "-f", "null", "-"],
        capture_output=True, text=True,
    )
    mean = peak = None
    for line in r.stderr.splitlines():
        if "mean_volume:" in line:
            mean = float(line.split("mean_volume:")[1].split("dB")[0])
        if "max_volume:" in line:
            peak = float(line.split("max_volume:")[1].split("dB")[0])
    return mean, peak


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mp4", required=True)
    ap.add_argument("--dest", required=True)
    ap.add_argument("--move", action="store_true")
    ap.add_argument("--min-dur", type=float, default=45.0)
    ap.add_argument("--max-dur", type=float, default=65.0)
    ap.add_argument("--min-gb", type=float, default=5.0)
    args = ap.parse_args()

    mp4 = os.path.abspath(args.mp4)
    if not os.path.exists(mp4):
        print("找不到成片：" + mp4, file=sys.stderr)
        return 1

    info = probe(mp4)
    v = next((s for s in info["streams"] if s["codec_type"] == "video"), {})
    a = next((s for s in info["streams"] if s["codec_type"] == "audio"), {})
    dur = float(info["format"]["duration"])
    size_mb = int(info["format"]["size"]) / 1e6

    mean, peak = loudness(mp4)
    abr = int(a.get("bit_rate", 0)) / 1000

    rows, fails = [], []
    def check(name, ok, detail):
        rows.append((name, "OK " if ok else "FAIL", detail))
        if not ok:
            fails.append(name)

    check("时长", args.min_dur <= dur <= args.max_dur, f"{dur:.1f}s（{args.min_dur:.0f}~{args.max_dur:.0f}）")
    check("画幅", v.get("width") == WANT_W and v.get("height") == WANT_H, f"{v.get('width')}×{v.get('height')}")
    check("帧率", v.get("r_frame_rate") == "30/1", str(v.get("r_frame_rate")))
    check("视频编码", v.get("codec_name") == "h264", str(v.get("codec_name")))
    check("音频编码", a.get("codec_name") == "aac", str(a.get("codec_name")))
    check("音频参数", a.get("sample_rate") == "48000" and int(a.get("channels", 0)) == 2,
          f"{a.get('sample_rate')} / {a.get('channels')}ch / {abr:.0f}k")
    check("音频码率", 160 <= abr <= 220, f"{abr:.0f}k")
    if mean is not None:
        check("平均响度", MEAN_RANGE[0] <= mean <= MEAN_RANGE[1], f"{mean:.1f} dB")
    if peak is not None:
        check("峰值", PEAK_RANGE[0] <= peak <= PEAK_RANGE[1], f"{peak:.1f} dB")
    check("文件大小", size_mb >= 20, f"{size_mb:.1f} MB")

    print(f"\n{os.path.basename(mp4)}")
    for name, flag, detail in rows:
        print(f"  [{flag}] {name:<8}{detail}")

    if fails:
        print(f"\n不合格：{', '.join(fails)}。回 Concat 改，不要用 ffmpeg 二次处理。", file=sys.stderr)
        return 1

    dest_dir = os.path.abspath(args.dest)
    os.makedirs(dest_dir, exist_ok=True)
    target = os.path.join(dest_dir, os.path.basename(mp4))
    shutil.copy2(mp4, target)
    if os.path.getsize(target) != os.path.getsize(mp4):
        print("复制后大小不一致，保留 C: 原件：" + mp4, file=sys.stderr)
        return 1
    print(f"\n已交付：{target}")

    if args.move:
        os.remove(mp4)
        print("已删除 C: 上的 mp4：" + mp4)

    free = shutil.disk_usage("C:\\").free / 1e9
    if free < args.min_gb:
        print(f"C: 只剩 {free:.1f} GB，清一下工程缓存。", file=sys.stderr)
    else:
        print(f"C: 剩余 {free:.1f} GB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
