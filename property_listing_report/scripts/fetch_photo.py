#!/usr/bin/env python3
"""Fetch or load one listing photo and inject it into the report data JSON.

Usage:
  python3 scripts/fetch_photo.py <image URL | local image path> --inject data.json [--referer URL]
  python3 scripts/fetch_photo.py <image URL | local image path> --uri-out uri.txt

- Source may be an http(s) image URL (the listing photo's direct link) or a
  local image file (e.g. a browser region screenshot saved to disk).
- JPEG / PNG / WEBP, detected by magic bytes (an HTML error page is rejected).
- If the original is already <= 1 MB it is embedded as-is; otherwise it is
  converted to JPEG (long edge <= 1280 px, quality 80, shrinking until it fits
  within 1 MB). Pillow is used if importable, else ffmpeg if on PATH. If
  neither can do it, the script prints FAIL: and leaves the data file untouched
  (the skill then tries `python3 -m pip install --user Pillow` or falls back to
  a smaller gallery photo, e.g. Realtor.ca's).
- --inject writes the data URI into fields.HERO_IMAGE_URL and sets
  optional.HERO_PLACEHOLDER to false (atomic replace). Exit code 0 = success.
Stdlib only (Pillow, if present, is an optional accelerator).
"""

import argparse
import base64
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

# Keep status lines printable even on a non-UTF-8 console (e.g. cp1252 Windows).
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(errors="replace")
    except Exception:  # noqa: BLE001  (Python < 3.7 has no reconfigure)
        pass

MAX_BYTES = 1024 * 1024
LONG_EDGE = 1280
QUALITY = 80
MAX_DOWNLOAD = 15 * 1024 * 1024
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
)


class PhotoError(Exception):
    pass


def sniff(data):
    if data[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "image/webp"
    return None


def load_bytes(src, referer, timeout):
    if re.match(r"^https?://", src, re.I):
        headers = {"User-Agent": UA, "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"}
        if referer:
            headers["Referer"] = referer
        req = urllib.request.Request(src, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                length = resp.headers.get("Content-Length")
                if length and length.isdigit() and int(length) > MAX_DOWNLOAD:
                    raise PhotoError("图片超过 %d MB，放弃下载" % (MAX_DOWNLOAD // (1024 * 1024)))
                data = resp.read(MAX_DOWNLOAD + 1)
        except PhotoError:
            raise
        except urllib.error.HTTPError as exc:
            raise PhotoError("下载失败：HTTP %s" % exc.code)
        except Exception as exc:  # noqa: BLE001
            raise PhotoError("下载失败：%s" % exc)
        if len(data) > MAX_DOWNLOAD:
            raise PhotoError("图片超过 %d MB，放弃下载" % (MAX_DOWNLOAD // (1024 * 1024)))
        return data
    if os.path.isfile(src):
        with open(src, "rb") as fh:
            data = fh.read(MAX_DOWNLOAD + 1)
        if len(data) > MAX_DOWNLOAD:
            raise PhotoError("本地图片超过 %d MB，放弃读取" % (MAX_DOWNLOAD // (1024 * 1024)))
        return data
    raise PhotoError("找不到文件，或不是 http(s) 链接：%s" % src)


def _pil_lanczos(pil_image):
    resampling = getattr(pil_image, "Resampling", pil_image)
    return getattr(resampling, "LANCZOS", pil_image.LANCZOS)


def compress_pil(data):
    try:
        from PIL import Image, ImageOps
    except Exception:  # noqa: BLE001
        return None, None
    try:
        im = Image.open(io.BytesIO(data))
        im.load()
        if hasattr(ImageOps, "exif_transpose"):
            try:
                im = ImageOps.exif_transpose(im)
            except Exception:  # noqa: BLE001
                pass
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            bg = Image.new("RGB", im.size, (255, 255, 255))
            bg.paste(im, mask=im.split()[-1])
            im = bg
        elif im.mode != "RGB":
            im = im.convert("RGB")
    except Exception:  # noqa: BLE001
        return None, None
    for edge in (LONG_EDGE, 1024, 960, 864, 800, 720):
        w, h = im.size
        scale = min(1.0, float(edge) / float(max(w, h)))
        nw, nh = max(1, int(round(w * scale))), max(1, int(round(h * scale)))
        cur = im if (nw, nh) == (w, h) else im.resize((nw, nh), _pil_lanczos(Image))
        for q in (QUALITY, 72, 64, 56, 48):
            buf = io.BytesIO()
            cur.save(buf, "JPEG", quality=q, optimize=True)
            if buf.tell() <= MAX_BYTES:
                return buf.getvalue(), (nw, nh)
    return None, None


def compress_ffmpeg(data):
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None
    tmp = tempfile.mkdtemp(prefix="fetch_photo_")
    try:
        src = os.path.join(tmp, "in.img")
        with open(src, "wb") as fh:
            fh.write(data)
        for edge in (LONG_EDGE, 1024, 900, 800, 720):
            for q in (4, 6, 8, 10):
                out = os.path.join(tmp, "out_%d_%d.jpg" % (edge, q))
                cmd = [
                    ffmpeg, "-y", "-loglevel", "error", "-i", src,
                    "-vf", "scale=%d:%d:force_original_aspect_ratio=decrease" % (edge, edge),
                    "-frames:v", "1", "-q:v", str(q), out,
                ]
                try:
                    subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=60)
                except Exception:  # noqa: BLE001
                    continue
                if os.path.isfile(out) and os.path.getsize(out) > 0:
                    with open(out, "rb") as fh:
                        blob = fh.read()
                    if sniff(blob) == "image/jpeg" and len(blob) <= MAX_BYTES:
                        return blob
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return None


def inject(path, uri):
    if not os.path.isfile(path):
        raise PhotoError("数据文件不存在：%s（先写好数据 JSON 再注入）" % path)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception as exc:  # noqa: BLE001
        raise PhotoError("读不了数据文件 %s：%s" % (path, exc))
    if not isinstance(data, dict) or not isinstance(data.get("fields"), dict):
        raise PhotoError("数据文件缺少 fields 对象：%s" % path)
    optional = data.get("optional")
    if not isinstance(optional, dict):
        optional = {}
        data["optional"] = optional
    data["fields"]["HERO_IMAGE_URL"] = uri
    optional["HERO_PLACEHOLDER"] = False
    abs_path = os.path.abspath(path)
    fd, tmp = tempfile.mkstemp(prefix=".photo_", suffix=".json", dir=os.path.dirname(abs_path))
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        os.replace(tmp, abs_path)
    except Exception:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def run(args):
    data = load_bytes(args.source, args.referer, args.timeout)
    mime = sniff(data)
    if not mime:
        raise PhotoError("不是 JPEG / PNG / WEBP 图片（可能是防盗链返回的网页或登录页）")
    orig = len(data)
    dims = None
    if orig <= MAX_BYTES:
        out, out_mime, how = data, mime, "原图已达标直接内嵌"
    else:
        blob, dims = compress_pil(data)
        how = "Pillow 压缩"
        if blob is None:
            blob = compress_ffmpeg(data)
            dims = None
            how = "ffmpeg 压缩"
        if blob is None:
            raise PhotoError(
                "原图 %.1f KB 超过 1 MB，但压不下来（没有可用的 Pillow / ffmpeg，或图片无法解码）；"
                "可先试 python3 -m pip install --user Pillow；或改用 Realtor.ca 图库小图、浏览器区域截图、更小的图片链接" % (orig / 1024.0)
            )
        out, out_mime = blob, "image/jpeg"
    if len(out) > MAX_BYTES:
        raise PhotoError("最终图片 %.1f KB 仍超过 1 MB" % (len(out) / 1024.0))
    uri = "data:%s;base64,%s" % (out_mime, base64.b64encode(out).decode("ascii"))
    summary = "%s（原图 %.1f KB → 最终 %.1f KB" % (how, orig / 1024.0, len(out) / 1024.0)
    if dims:
        summary += "，%d×%d" % dims
    summary += "，data URI %d 字符）" % len(uri)
    print("OK: " + summary)
    if args.uri_out:
        with open(args.uri_out, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(uri)
        print("OK: data URI 已写入 %s" % args.uri_out)
    if args.inject:
        inject(args.inject, uri)
        print("OK: 已写入 %s：fields.HERO_IMAGE_URL，optional.HERO_PLACEHOLDER=false" % args.inject)


def main(argv=None):
    ap = argparse.ArgumentParser(
        description="Fetch or load one listing photo and inject it into the report data JSON."
    )
    ap.add_argument("source", help="http(s) image URL or local image file path")
    ap.add_argument("--inject", help="data JSON path: set fields.HERO_IMAGE_URL and optional.HERO_PLACEHOLDER=false")
    ap.add_argument("--uri-out", help="write the data URI to this file instead of printing it")
    ap.add_argument("--referer", help="optional Referer header for hotlink-protected image URLs")
    ap.add_argument("--timeout", type=float, default=20.0, help="download timeout in seconds (default 20)")
    args = ap.parse_args(argv)
    if not args.inject and not args.uri_out:
        ap.error("需要 --inject data.json 或 --uri-out 文件")
    try:
        run(args)
    except PhotoError as exc:
        print("FAIL: %s" % exc)
        print("数据文件未改动。")
        return 1
    except Exception as exc:  # noqa: BLE001
        print("FAIL: 意外错误：%s" % exc)
        print("数据文件未改动。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
