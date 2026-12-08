#!/usr/bin/env python3
"""Package a built Forge Lossless FFmpeg dist directory into a deterministic ZIP archive.

Archive layout:
  bin/ffmpeg(.exe)
  bin/ffprobe(.exe)
  LICENSE.txt
  BUILD_INFO.txt

Preserves Unix executable bits (0755) for macOS and Linux binaries inside the ZIP.
"""

import argparse
import hashlib
import os
import stat
import sys
import zipfile
from pathlib import Path

FIXED_ZIP_TIME = (2026, 1, 1, 0, 0, 0)


def add_file(zf: zipfile.ZipFile, src: Path, arcname: str, executable: bool = False) -> None:
    if not src.is_file():
        raise FileNotFoundError(f"Required package file missing: {src}")
    data = src.read_bytes()
    info = zipfile.ZipInfo(filename=arcname, date_time=FIXED_ZIP_TIME)
    info.compress_type = zipfile.ZIP_DEFLATED
    mode = 0o100755 if executable else 0o100644
    info.external_attr = (mode & 0xFFFF) << 16
    info.create_system = 3  # Unix permissions respected by unzip/macOS/Linux
    zf.writestr(info, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)


def main() -> int:
    ap = argparse.ArgumentParser(description="Package Forge Lossless FFmpeg ZIP archive")
    ap.add_argument("--target", required=True, choices=["win64", "macos-arm64", "macos-x64", "linux-x64", "linux-arm64"])
    ap.add_argument("--dist-dir", required=True, type=Path)
    ap.add_argument("--out-zip", required=True, type=Path)
    ap.add_argument("--max-mb", type=float, default=25.0, help="Hard size guard in MiB (0 to disable)")
    args = ap.parse_args()

    exe_ext = ".exe" if args.target == "win64" else ""
    is_unix = args.target != "win64"

    dist = args.dist_dir.resolve()
    out_zip = args.out_zip.resolve()
    out_zip.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(out_zip, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        add_file(zf, dist / "bin" / f"ffmpeg{exe_ext}", f"bin/ffmpeg{exe_ext}", executable=is_unix)
        add_file(zf, dist / "bin" / f"ffprobe{exe_ext}", f"bin/ffprobe{exe_ext}", executable=is_unix)
        add_file(zf, dist / "LICENSE.txt", "LICENSE.txt", executable=False)
        add_file(zf, dist / "BUILD_INFO.txt", "BUILD_INFO.txt", executable=False)

    size_bytes = out_zip.stat().st_size
    size_mb = size_bytes / (1024.0 * 1024.0)
    sha256 = hashlib.sha256(out_zip.read_bytes()).hexdigest()

    print(f"Packaged {out_zip.name}: {size_bytes} bytes ({size_mb:.2f} MiB)  sha256={sha256}")

    if args.max_mb > 0 and size_mb > args.max_mb:
        print(
            f"ERROR: Archive {out_zip.name} ({size_mb:.2f} MiB) exceeds max allowed size ({args.max_mb:.2f} MiB)!",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
