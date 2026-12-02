#!/usr/bin/env python3
"""Clean and rebuild production mydaw_config_{win64,macos_arm64,macos_x64}.zip archives.

Removes author-machine scan caches and stale runtime keys, sets manifest config_version,
and injects a clean starter files/reapack.ini pointing to master/index.xml (preserved if
the user already has reapack.ini via manifest preserve_if_exists).
"""

from __future__ import annotations

import argparse
import json
import re
import zipfile
from pathlib import Path

PLATFORMS = (
    "mydaw_config_win64.zip",
    "mydaw_config_macos_arm64.zip",
    "mydaw_config_macos_x64.zip",
)

DROP_FILES_LOWER = {
    "files/reaper-recentfx.ini",
    "files/reaper-vstplugins64.ini",
    "files/reaper-jsfx.ini",
    "files/reaper-auplugins64.ini",
    "files/reaper-auplugins64-bc.ini",
    "files/reaper-configzip-info",
}

CLEAN_REAPACK_INI = """\
[general]
version=4
[install]
autoinstall=0
prereleases=0
promptobsolete=1
[network]
proxy=
verifypeer=1
stalethreshold=604800
[remotes]
remote0=ReaPack|https://reapack.com/index.xml|1|2
remote1=ReaTeam Scripts|https://github.com/ReaTeam/ReaScripts/raw/master/index.xml|1|2
remote2=ReaTeam JSFX|https://github.com/ReaTeam/JSFX/raw/master/index.xml|1|2
remote3=ReaTeam Themes|https://github.com/ReaTeam/Themes/raw/master/index.xml|1|2
remote4=ReaTeam LangPacks|https://github.com/ReaTeam/LangPacks/raw/master/index.xml|1|2
remote5=ReaTeam Extensions|https://github.com/ReaTeam/Extensions/raw/master/index.xml|1|2
remote6=MPL Scripts|https://github.com/MichaelPilyavskiy/ReaScripts/raw/master/index.xml|1|2
remote7=X-Raym Scripts|https://github.com/X-Raym/REAPER-ReaScripts/raw/master/index.xml|1|2
remote8=MyDaw|https://raw.githubusercontent.com/nappies/MydawConfig/master/index.xml|1|2
size=9
"""


def clean_reaper_extstate(text: str) -> str:
    lines = text.splitlines(keepends=True)
    cleaned = [l for l in lines if not re.match(r"^\s*last_update_check\s*=", l, re.IGNORECASE)]
    return "".join(cleaned)


DROP_REAPER_INI_KEYS_RE = re.compile(
    r"^\s*("
    r"lastcwd"
    r"|coreaudioindevnew|coreaudiooutdevnew|coreaudioindev|coreaudiooutdev"
    r"|asio_driver|wasapi_indev|wasapi_outdev|waveout_indev|waveout_outdev|dsound_indev|dsound_outdev"
    r")\s*=",
    re.IGNORECASE,
)


def clean_reaper_ini(text: str) -> str:
    lines = text.splitlines(keepends=True)
    cleaned = [l for l in lines if not DROP_REAPER_INI_KEYS_RE.match(l)]
    return "".join(cleaned)


def clean_zip(src_zip: Path, dst_zip: Path, config_version: str) -> dict[str, int]:
    dropped = 0
    kept = 0
    has_reapack_ini = False

    dst_zip.parent.mkdir(parents=True, exist_ok=True)
    tmp_zip = dst_zip.with_suffix(".zip.tmp")

    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(
        tmp_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6
    ) as zout:
        for info in zin.infolist():
            norm = info.filename.replace("\\", "/")
            low = norm.lower()

            if low in DROP_FILES_LOWER or low.endswith("/.ds_store") or low.endswith("/thumbs.db") or low in (".ds_store", "thumbs.db"):
                dropped += 1
                continue

            data = zin.read(info.filename)

            if low == "manifest.json":
                manifest = json.loads(data.decode("utf-8"))
                manifest["config_version"] = config_version
                preserve = manifest.get("preserve_if_exists") or []
                for req in ("reapack.ini", "ReaPack/registry.db"):
                    if req not in preserve:
                        preserve.append(req)
                manifest["preserve_if_exists"] = preserve
                data = (json.dumps(manifest, indent=2) + "\n").encode("utf-8")
            elif low == "files/reaper-extstate.ini":
                data = clean_reaper_extstate(data.decode("utf-8", errors="replace")).encode("utf-8")
            elif low == "files/reaper.ini":
                data = clean_reaper_ini(data.decode("utf-8", errors="replace")).encode("utf-8")
            elif low == "files/reapack.ini":
                has_reapack_ini = True
                data = CLEAN_REAPACK_INI.encode("utf-8")

            new_info = zipfile.ZipInfo(filename=norm, date_time=info.date_time)
            new_info.compress_type = info.compress_type
            new_info.external_attr = info.external_attr
            zout.writestr(new_info, data)
            kept += 1

        if not has_reapack_ini:
            rp_info = zipfile.ZipInfo(filename="files/reapack.ini", date_time=(2026, 12, 2, 0, 0, 0))
            rp_info.compress_type = zipfile.ZIP_DEFLATED
            rp_info.external_attr = 0o100644 << 16
            zout.writestr(rp_info, CLEAN_REAPACK_INI.encode("utf-8"))
            kept += 1

    tmp_zip.replace(dst_zip)
    return {"kept": kept, "dropped": dropped, "size": dst_zip.stat().st_size}


def main() -> int:
    parser = argparse.ArgumentParser(description="Clean production mydaw_config_*.zip packages")
    parser.add_argument("--src-dir", required=True, help="Directory with source mydaw_config_*.zip files")
    parser.add_argument("--dst-dir", required=True, help="Output directory for cleaned zips")
    parser.add_argument("--config-version", required=True, help="Target manifest.json config_version (e.g. 3.0.0)")
    args = parser.parse_args()

    src_dir = Path(args.src_dir)
    dst_dir = Path(args.dst_dir)

    for name in PLATFORMS:
        src = src_dir / name
        if not src.is_file():
            raise FileNotFoundError(f"Missing source config zip: {src}")
        res = clean_zip(src, dst_dir / name, args.config_version)
        print(f"{name}: kept={res['kept']}, dropped={res['dropped']}, size={res['size']:,} bytes")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
