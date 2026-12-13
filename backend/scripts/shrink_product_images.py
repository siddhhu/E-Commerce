#!/usr/bin/env python3
"""
Shrink product images so the website and the app load faster.

What it does:
  1. Reads every product image URL from Supabase (product_images and products).
  2. Downloads the ones that are bigger than --min-kb.
  3. Resizes to --max-px, converts to JPEG quality --quality.
  4. Uploads the smaller file to the same bucket, then points the row at it.

Uses only the Python standard library + the macOS `sips` tool.

Run a dry run first (no writes):
    python3 backend/scripts/shrink_product_images.py --dry-run

Then apply it:
    python3 backend/scripts/shrink_product_images.py --apply --limit 50

The old file stays in storage, so nothing is lost.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ENV_PATH = os.path.join(ROOT, "backend", ".env")


def load_env(path=ENV_PATH):
    env = {}
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            env[key.strip()] = value.strip().strip('"').strip("'")
    return env


ENV = load_env()
BASE = ENV["SUPABASE_URL"].rstrip("/")
KEY = ENV["SUPABASE_KEY"]
BUCKET = ENV.get("SUPABASE_BUCKET", "products")

HEADERS = {
    "apikey": KEY,
    "Authorization": f"Bearer {KEY}",
}


def rest_get(path):
    req = urllib.request.Request(f"{BASE}/rest/v1/{path}", headers=HEADERS)
    with urllib.request.urlopen(req, timeout=60) as res:
        return json.loads(res.read().decode())


def rest_patch(path, body):
    data = json.dumps(body).encode()
    headers = dict(HEADERS)
    headers["Content-Type"] = "application/json"
    headers["Prefer"] = "return=minimal"
    req = urllib.request.Request(f"{BASE}/rest/v1/{path}", data=data, headers=headers, method="PATCH")
    with urllib.request.urlopen(req, timeout=60) as res:
        return res.status


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "PranjayImageSizer/1.0"})
    with urllib.request.urlopen(req, timeout=20) as res:
        return res.read()


def upload(name, blob):
    req = urllib.request.Request(
        f"{BASE}/storage/v1/object/{BUCKET}/{name}",
        data=blob,
        headers={**HEADERS, "Content-Type": "image/jpeg", "x-upsert": "true"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=120) as res:
        if res.status not in (200, 201):
            raise RuntimeError(f"upload failed: {res.status}")
    return f"{BASE}/storage/v1/object/public/{BUCKET}/{name}"


def shrink(blob, max_px, quality):
    with tempfile.TemporaryDirectory() as tmp:
        src = os.path.join(tmp, "in.img")
        dst = os.path.join(tmp, "out.jpg")
        with open(src, "wb") as fh:
            fh.write(blob)
        subprocess.run(["sips", "-s", "format", "jpeg", "-s", "formatOptions", str(quality),
                        "-Z", str(max_px), src, "--out", dst],
                       check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        with open(dst, "rb") as fh:
            return fh.read()


def rows():
    images = rest_get("product_images?select=id,image_url&limit=3000")
    products = rest_get("products?select=id,image_url&image_url=not.is.null&limit=3000")
    return images, products


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--apply", action="store_true", help="write the new URLs (default is a dry run)")
    ap.add_argument("--dry-run", action="store_true", help="only report sizes")
    ap.add_argument("--limit", type=int, default=40, help="how many images to handle")
    ap.add_argument("--min-kb", type=int, default=250, help="skip images below this size")
    ap.add_argument("--max-px", type=int, default=900)
    ap.add_argument("--quality", type=int, default=82)
    args = ap.parse_args()
    apply = args.apply and not args.dry_run

    images, products = rows()
    targets = []
    for row in images:
        targets.append(("product_images", row["id"], row["image_url"]))
    for row in products:
        targets.append(("products", row["id"], row["image_url"]))

    seen = set()
    done = saved = 0
    for table, row_id, url in targets:
        if done >= args.limit:
            break
        if not url or not url.startswith("http") or url in seen:
            continue
        # Old WordPress images are gone; skip them instead of waiting on timeouts.
        if "pranjay.com/wp-content" in url:
            continue
        seen.add(url)
        try:
            blob = fetch(url)
        except Exception as exc:
            print(f"skip (download) {url[:70]}: {exc}")
            continue
        if len(blob) < args.min_kb * 1024:
            continue
        try:
            small = shrink(blob, args.max_px, args.quality)
        except Exception as exc:
            print(f"skip (resize) {url[:70]}: {exc}")
            continue
        if len(small) >= len(blob) * 0.8:
            continue
        saved += len(blob) - len(small)
        done += 1
        print(f"{len(blob)//1024} KB -> {len(small)//1024} KB  {url.split('/')[-1][:50]}")
        if apply:
            name = f"products/small-{uuid.uuid4().hex}.jpg"
            new_url = upload(name, small)
            rest_patch(f"{table}?id=eq.{row_id}", {"image_url": new_url})
            rest_patch(f"products?image_url=eq.{urllib.parse.quote(url, safe='')}",
                       {"image_url": new_url})

    print(f"\n{'Applied' if apply else 'Dry run'}: {done} images, saved {saved // 1024} KB")
    if not apply:
        print("Run again with --apply to write the changes.")


if __name__ == "__main__":
    sys.exit(main())
