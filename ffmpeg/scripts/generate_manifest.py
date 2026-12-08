#!/usr/bin/env python3
"""Generate ffmpeg/manifest.json and SHA256SUMS.txt for Forge Lossless FFmpeg packages."""

import argparse
import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

REPO_OWNER = "nappies"
REPO_NAME = "MydawConfig"
RAW_BASE = f"https://raw.githubusercontent.com/{REPO_OWNER}/{REPO_NAME}/master/ffmpeg"

PLATFORM_SPECS = [
    ("win64", "windows", "x86_64", "forge-ffmpeg-win64.zip", "bin/ffmpeg.exe", "bin/ffprobe.exe"),
    ("macos-arm64", "macos", "arm64", "forge-ffmpeg-macos-arm64.zip", "bin/ffmpeg", "bin/ffprobe"),
    ("macos-x64", "macos", "x86_64", "forge-ffmpeg-macos-x64.zip", "bin/ffmpeg", "bin/ffprobe"),
    ("linux-x64", "linux", "x86_64", "forge-ffmpeg-linux-x64.zip", "bin/ffmpeg", "bin/ffprobe"),
    ("linux-arm64", "linux", "arm64", "forge-ffmpeg-linux-arm64.zip", "bin/ffmpeg", "bin/ffprobe"),
]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def parse_versions_env(env_path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        v = v.strip().strip('"').strip("'")
        values[k.strip()] = v
    # Resolve simple ${VAR} references
    for _ in range(3):
        for k, v in list(values.items()):
            for rk, rv in values.items():
                v = v.replace(f"${{{rk}}}", rv)
            values[k] = v
    return values


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate Forge FFmpeg manifest.json & SHA256SUMS.txt")
    ap.add_argument("--versions-env", required=True, type=Path)
    ap.add_argument("--zips-dir", required=True, type=Path)
    ap.add_argument("--sources-dir", type=Path, default=None)
    ap.add_argument("--release-tag", required=True)
    ap.add_argument("--include-x264", type=int, default=1)
    ap.add_argument("--include-x265", type=int, default=0)
    ap.add_argument("--include-webp", type=int, default=1)
    ap.add_argument("--include-zlib", type=int, default=1)
    ap.add_argument("--commit-binaries", type=int, default=1)
    ap.add_argument("--out-manifest", required=True, type=Path)
    ap.add_argument("--out-sha256", required=True, type=Path)
    args = ap.parse_args()

    ver = parse_versions_env(args.versions_env)
    ff_ver = ver["FFMPEG_VERSION"]
    release_dl_base = f"https://github.com/{REPO_OWNER}/{REPO_NAME}/releases/download/{args.release_tag}"
    release_page = f"https://github.com/{REPO_OWNER}/{REPO_NAME}/releases/tag/{args.release_tag}"

    license_spdx = "GPL-2.0-or-later" if (args.include_x264 or args.include_x265) else "LGPL-2.1-or-later"

    platforms_obj = {}
    sha_lines = []
    for key, os_name, arch, zip_name, ff_rel, fp_rel in PLATFORM_SPECS:
        zip_path = args.zips_dir / zip_name
        if not zip_path.is_file():
            print(f"ERROR: Missing expected platform archive: {zip_path}", file=sys.stderr)
            return 1
        size = zip_path.stat().st_size
        digest = sha256_file(zip_path)
        sha_lines.append(f"{digest}  {zip_name}")
        entry = {
            "os": os_name,
            "arch": arch,
            "filename": zip_name,
            "size": size,
            "sha256": digest,
            "release_url": f"{release_dl_base}/{zip_name}",
            "raw_url": f"{RAW_BASE}/{zip_name}" if args.commit_binaries else None,
            "primary_url": f"{RAW_BASE}/{zip_name}" if args.commit_binaries else f"{release_dl_base}/{zip_name}",
            "fallback_url": f"{release_dl_base}/{zip_name}",
            "ffmpeg_path": ff_rel,
            "ffprobe_path": fp_rel,
        }
        platforms_obj[key] = entry

    sources_obj = {}
    if args.sources_dir and args.sources_dir.is_dir():
        source_map = [("ffmpeg", ver["FFMPEG_TARBALL"], ver["FFMPEG_VERSION"], ver["FFMPEG_URL"], "GPL-2.0-or-later")]
        if args.include_zlib:
            source_map.append(("zlib", ver["ZLIB_TARBALL"], ver["ZLIB_VERSION"], ver["ZLIB_URL"], "Zlib"))
        if args.include_x264:
            x264_rev = f"stable-{ver['X264_COMMIT'][:12]}"
            source_map.append(("x264", ver["X264_TARBALL"], x264_rev, ver["X264_URL"], "GPL-2.0-or-later"))
        if args.include_webp:
            source_map.append(("libwebp", ver["LIBWEBP_TARBALL"], ver["LIBWEBP_VERSION"], ver["LIBWEBP_URL"], "BSD-3-Clause"))
        if args.include_x265:
            source_map.append(("x265", ver["X265_TARBALL"], ver["X265_VERSION"], ver["X265_URL"], "GPL-2.0-or-later"))

        for comp, fname, cver, upstream_url, comp_lic in source_map:
            fpath = args.sources_dir / fname
            if fpath.is_file():
                sources_obj[comp] = {
                    "version": cver,
                    "filename": fname,
                    "size": fpath.stat().st_size,
                    "sha256": sha256_file(fpath),
                    "license": comp_lic,
                    "upstream_url": upstream_url,
                    "release_url": f"{release_dl_base}/{fname}",
                }

    manifest = {
        "schema_version": 1,
        "status": "published",
        "ffmpeg_version": ff_ver,
        "release_tag": args.release_tag,
        "built_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "license": license_spdx,
        "nonfree": False,
        "features": {
            "libx264": bool(args.include_x264),
            "libx265": bool(args.include_x265),
            "libwebp": bool(args.include_webp),
            "zlib": bool(args.include_zlib),
        },
        "corresponding_source_release_url": release_page,
        "corresponding_sources": sources_obj,
        "platforms": platforms_obj,
    }

    args.out_manifest.parent.mkdir(parents=True, exist_ok=True)
    args.out_manifest.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    args.out_sha256.write_text("\n".join(sha_lines) + "\n", encoding="utf-8")
    print(f"Wrote manifest: {args.out_manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
