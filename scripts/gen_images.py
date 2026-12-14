#!/usr/bin/env python3
"""按清单顺序出图（Agnes agnes-image-2.5-flash），带 429 退避。

    python gen_images.py --prompts prompts_scenes.json --out images --ref images/00_character.png

prompts.json:
    [{"file": "01_hide", "prompt": "..."}, {"file": "02_branch", "prompt": "..."}]

环境变量：AGNES_API_KEY（必需）、AGNES_BASE_URL（默认 https://api.agnes-ai.cn/v1）。
一次只发一张（免费额度并发 3 张必 429），间隔 --gap 秒。
"""

import argparse
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

MODEL = "agnes-image-2.5-flash"
BACKOFF = [15, 30, 60, 90]


def data_uri(path):
    ext = os.path.splitext(path)[1].lower().lstrip(".") or "png"
    mime = {"jpg": "jpeg", "jpeg": "jpeg", "png": "png", "webp": "webp"}.get(ext, "png")
    with open(path, "rb") as fh:
        return f"data:image/{mime};base64," + base64.b64encode(fh.read()).decode("ascii")


def call(prompt, size, ratio, refs, key, base):
    body = {"model": MODEL, "prompt": prompt, "size": size, "ratio": ratio,
            "response_format": "b64_json"}
    if refs:
        body["image"] = [data_uri(p) if os.path.exists(p) else p for p in refs]
    req = urllib.request.Request(
        base.rstrip("/") + "/images/generations",
        data=json.dumps(body).encode(),
        headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=300) as resp:
        return json.loads(resp.read().decode())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--prompts", required=True)
    ap.add_argument("--out", default="images")
    ap.add_argument("--ref", action="append", default=[])
    ap.add_argument("--size", default="2K", choices=["1K", "2K", "3K", "4K"])
    ap.add_argument("--ratio", default="16:9")
    ap.add_argument("--gap", type=float, default=12.0)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args()

    key = os.environ.get("AGNES_API_KEY")
    if not key:
        print("AGNES_API_KEY 没设置", file=sys.stderr)
        return 2
    base = os.environ.get("AGNES_BASE_URL", "https://api.agnes-ai.cn/v1")

    with open(args.prompts, encoding="utf-8-sig") as fh:
        data = json.load(fh)
    items = data["prompts"] if isinstance(data, dict) else data

    os.makedirs(args.out, exist_ok=True)
    for i, item in enumerate(items):
        out = os.path.join(args.out, item["file"] + ".png")
        if os.path.exists(out) and not args.force:
            print(f"[{i+1}/{len(items)}] skip {out}")
            continue
        for attempt in range(len(BACKOFF) + 1):
            try:
                res = call(item["prompt"], args.size, args.ratio, args.ref or item.get("ref"), key, base)
                d = (res.get("data") or [{}])[0]
                if d.get("b64_json"):
                    with open(out, "wb") as fh:
                        fh.write(base64.b64decode(d["b64_json"]))
                elif d.get("url"):
                    urllib.request.urlretrieve(d["url"], out)
                else:
                    raise RuntimeError("返回里没有图片：" + json.dumps(res)[:200])
                print(f"[{i+1}/{len(items)}] ok {out}")
                break
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "ignore")[:200]
                if e.code in (429, 500, 502, 503, 504) and attempt < len(BACKOFF):
                    wait = BACKOFF[attempt]
                    print(f"[{i+1}/{len(items)}] {e.code} 退避 {wait}s  {body}")
                    time.sleep(wait)
                    continue
                print(f"[{i+1}/{len(items)}] 失败 {e.code} {body}", file=sys.stderr)
                return 1
            except Exception as e:  # noqa: BLE001
                if attempt < len(BACKOFF):
                    print(f"[{i+1}/{len(items)}] 出错重试：{e}")
                    time.sleep(BACKOFF[attempt])
                    continue
                print(f"[{i+1}/{len(items)}] 失败：{e}", file=sys.stderr)
                return 1
        if i < len(items) - 1:
            time.sleep(args.gap)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
