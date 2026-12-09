#!/usr/bin/env python3
"""Release manifest, version.h, and ReaPack index.xml manager for MydawConfig.

Supports both MyDaw (root directory, MyDaw_Extension.ext) and standalone Forge
(forge/ subdirectory, Forge_Extension.ext) via --product {mydaw,forge}.

Design guarantees:
- Beta builds NEVER modify version.h / forge/version.h (stable-only endpoints).
- Beta entries in index.xml always contain a pre-release tag (-beta.N), so default
  ReaPack users (prereleases=0) and ReaBoot (v=latest) stay on stable.
- Stable promotions validate SemVer AND exact ReaPack segment-comparison precedence
  (e.g. rejects 2.6.0 < 2.520) before mutating version.h, index.xml, and manifest.
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

RAW_BASE = "https://github.com/nappies/MydawConfig/raw/refs/heads/master"

CONFIG_ZIPS = (
    ("win64", "MyDaw/mydaw_config_win64.zip", "mydaw_config_win64.zip"),
    ("darwin64", "MyDaw/mydaw_config_macos_x64.zip", "mydaw_config_macos_x64.zip"),
    ("darwin-arm64", "MyDaw/mydaw_config_macos_arm64.zip", "mydaw_config_macos_arm64.zip"),
)

PRODUCTS: dict[str, dict[str, Any]] = {
    "mydaw": {
        "package_name": "MyDaw_Extension.ext",
        "subdir": "",
        "manifest_rel": "release-manifest.json",
        "version_h_rel": "version.h",
        # (platform, reapack_target_file, repo_rel_path, manifest_file_key)
        "stable_bins": (
            ("win64", "reaper_MyDaw_x64.dll", "reaper_MyDaw_x64.dll", "reaper_MyDaw_x64.dll"),
            ("darwin64", "reaper_MyDaw_x64.dylib", "reaper_MyDaw_x64.dylib", "reaper_MyDaw_x64.dylib"),
            ("darwin-arm64", "reaper_MyDaw_arm64.dylib", "reaper_MyDaw_arm64.dylib", "reaper_MyDaw_arm64.dylib"),
        ),
        "beta_bins": (
            ("win64", "reaper_MyDaw_x64.dll", "reaper_MyDaw_x64_beta.dll", "reaper_MyDaw_x64_beta.dll"),
            ("darwin64", "reaper_MyDaw_x64.dylib", "reaper_MyDaw_x64_beta.dylib", "reaper_MyDaw_x64_beta.dylib"),
            ("darwin-arm64", "reaper_MyDaw_arm64.dylib", "reaper_MyDaw_arm64_beta.dylib", "reaper_MyDaw_arm64_beta.dylib"),
        ),
        "extra_beta_files": [
            "MyDaw-Windows-x64_beta.exe",
            "MyDaw-Macos-Arm64_beta.zip",
            "MyDaw-Macos-x86_64_beta.zip",
        ],
        "extra_stable_files": [
            "MyDaw-Windows-x64.exe",
            "MyDaw-Macos-Arm64.zip",
            "MyDaw-Macos-x86_64.zip",
        ],
        "old_files": [
            "reaper_MyDaw_x64_old.dll",
            "reaper_MyDaw_x64_old.dylib",
            "reaper_MyDaw_arm64_old.dylib",
            "MyDaw-Windows-x64_old.exe",
            "MyDaw-Macos-Arm64_old.zip",
            "MyDaw-Macos-x86_64_old.zip",
        ],
        "supports_config_zips": True,
    },
    "forge": {
        "package_name": "Forge_Extension.ext",
        "subdir": "forge",
        "manifest_rel": "forge/release-manifest.json",
        "version_h_rel": "forge/version.h",
        "stable_bins": (
            ("win64", "reaper_Forge_x64.dll", "forge/reaper_Forge_x64.dll", "reaper_Forge_x64.dll"),
            ("darwin64", "reaper_Forge_x64.dylib", "forge/reaper_Forge_x64.dylib", "reaper_Forge_x64.dylib"),
            ("darwin-arm64", "reaper_Forge_arm64.dylib", "forge/reaper_Forge_arm64.dylib", "reaper_Forge_arm64.dylib"),
        ),
        "beta_bins": (
            ("win64", "reaper_Forge_x64.dll", "forge/reaper_Forge_x64_beta.dll", "reaper_Forge_x64_beta.dll"),
            ("darwin64", "reaper_Forge_x64.dylib", "forge/reaper_Forge_x64_beta.dylib", "reaper_Forge_x64_beta.dylib"),
            ("darwin-arm64", "reaper_Forge_arm64.dylib", "forge/reaper_Forge_arm64_beta.dylib", "reaper_Forge_arm64_beta.dylib"),
        ),
        "extra_beta_files": [],
        "extra_stable_files": [],
        "old_files": [
            "reaper_Forge_x64_old.dll",
            "reaper_Forge_x64_old.dylib",
            "reaper_Forge_arm64_old.dylib",
        ],
        "supports_config_zips": False,
    },
}

REAPACK_TOKEN_RE = re.compile(r"\d+|[a-zA-Z]+")
SEMVER_STABLE_RE = re.compile(r"^(\d+)\.(\d+)\.(\d+)$")
ISO_UTC_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")


def utc_now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_reapack_version(version_str: str) -> tuple[list[int | str], bool]:
    """Mirror cfillion/reapack VersionName::parse() exactly."""
    tokens = REAPACK_TOKEN_RE.findall(version_str)
    if not tokens:
        raise ValueError(f"Invalid ReaPack version string: {version_str!r}")
    segments: list[int | str] = []
    letters = 0
    for tok in tokens:
        if tok[0].isalpha():
            if not segments:
                raise ValueError(f"Version cannot start with letters: {version_str!r}")
            segments.append(tok)
            letters += 1
        else:
            segments.append(int(tok))
    return segments, (letters == 0)


def compare_reapack_versions(lhs: str, rhs: str) -> int:
    """Mirror cfillion/reapack VersionName::compare() exactly."""
    lsegs, _ = parse_reapack_version(lhs)
    rsegs, _ = parse_reapack_version(rhs)
    max_len = max(len(lsegs), len(rsegs))
    for i in range(max_len):
        lseg = lsegs[i] if i < len(lsegs) else 0
        rseg = rsegs[i] if i < len(rsegs) else 0
        if isinstance(lseg, int) and isinstance(rseg, int):
            if lseg != rseg:
                return -1 if lseg < rseg else 1
        elif isinstance(lseg, str) and isinstance(rseg, str):
            if lseg != rseg:
                return -1 if lseg < rseg else 1
        elif isinstance(lseg, int) and isinstance(rseg, str):
            return 1
        else:
            return -1
    return 0


def normalize_beta_version(tag: str) -> str:
    """Normalize a tag into a guaranteed ReaPack pre-release version name."""
    cleaned = tag.strip()
    if cleaned.lower().startswith("v") and len(cleaned) > 1 and cleaned[1].isdigit():
        cleaned = cleaned[1:]
    if not cleaned or not cleaned[0].isdigit():
        cleaned = f"0.0.0-beta.{re.sub(r'[^0-9A-Za-z]+', '.', cleaned).strip('.') or '1'}"
    _, is_stable = parse_reapack_version(cleaned)
    if is_stable:
        cleaned = f"{cleaned}-beta.1"
    return cleaned


def sha256_and_size(path: Path) -> dict[str, Any]:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return {"size": path.stat().st_size, "sha256": h.hexdigest()}


def collect_file_stats(base_dir: Path, names: list[str]) -> dict[str, dict[str, Any]]:
    stats: dict[str, dict[str, Any]] = {}
    for name in names:
        p = base_dir / name
        if p.is_file():
            stats[name] = sha256_and_size(p)
    return stats


def load_manifest(manifest_path: Path) -> dict[str, Any]:
    if manifest_path.is_file():
        return json.loads(manifest_path.read_text(encoding="utf-8"))
    return {
        "schema_version": 1,
        "updated_at": utc_now_iso(),
        "prod": None,
        "beta": None,
        "old": None,
    }


def save_manifest(manifest_path: Path, data: dict[str, Any]) -> None:
    data["schema_version"] = 1
    data["updated_at"] = utc_now_iso()
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def read_existing_reaper_version(version_h_path: Path) -> str:
    if version_h_path.is_file():
        text = version_h_path.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"#define\s+REA_VERSION\s+([0-9,\s]+)", text)
        if m:
            return m.group(1).strip()
    return "7,5,5,0"


def write_stable_version_h(
    version_h_path: Path, semver: str, commit_sha: str, product: str = "mydaw"
) -> None:
    m = SEMVER_STABLE_RE.match(semver)
    if not m:
        raise ValueError(f"Expected stable SemVer X.Y.Z, got {semver!r}")
    major, minor, patch = m.groups()
    commit_val = commit_sha.strip() or "@GIT_COMMIT@"
    version_h_path.parent.mkdir(parents=True, exist_ok=True)
    if product == "forge":
        content = (
            "#pragma once\n\n"
            f"#define FORGE_VERSION      {major},{minor},{patch},0\n"
            f'#define FORGE_VERSION_STR  "{major},{minor},{patch},0\\0"\n'
            f'#define FORGE_SEMVER_STR   "{semver}"\n'
            f"#define FORGE_VERSION_TYPE FORGE_VERSION_STABLE\n"
            f'#define FORGE_VERSION_STABLE   "Stable"\n'
            f'#define FORGE_VERSION_UNSTABLE "Pre-release"\n'
            f'#define GIT_COMMIT "{commit_val}"\n'
        )
    else:
        rea_ver = read_existing_reaper_version(version_h_path)
        content = (
            f"#define MYDAW_VERSION {major},{minor},{patch},0\n"
            f'#define MYDAW_VERSION_STR "{major},{minor},{patch},0\\0"\n'
            f'#define MYDAW_SEMVER_STR "{semver}"\n'
            f"#define MYDAW_VERSION_TYPE MYDAW_VERSION_STABLE\n"
            f'#define MYDAW_VERSION_STABLE   "Stable"\n'
            f'#define MYDAW_VERSION_UNSTABLE "Pre-release"\n'
            f'#define GIT_COMMIT "{commit_val}"\n'
            f"#define REA_VERSION {rea_ver}\n"
        )
    version_h_path.write_text(content, encoding="utf-8")


def get_existing_versions(
    index_path: Path, package_name: str = "MyDaw_Extension.ext"
) -> list[tuple[str, bool, str]]:
    tree = ET.parse(index_path)
    root = tree.getroot()
    out: list[tuple[str, bool, str]] = []
    for pkg in root.findall(".//reapack"):
        if pkg.attrib.get("name") != package_name:
            continue
        for ver in pkg.findall("version"):
            name = ver.attrib.get("name", "")
            time_attr = ver.attrib.get("time", "")
            _, is_stable = parse_reapack_version(name)
            out.append((name, is_stable, time_attr))
    return out


def escape_cdata(text: str) -> str:
    return text.replace("]]>", "]]]]><![CDATA[>")


def build_version_xml_block(
    version_name: str,
    timestamp_iso: str,
    sources: list[tuple[str, str, str, str | None]],
    changelog: str = "",
) -> str:
    lines = [f'      <version name="{version_name}" author="SineForge" time="{timestamp_iso}">']
    cleaned_changelog = changelog.strip()
    if cleaned_changelog:
        lines.append(f"        <changelog><![CDATA[{escape_cdata(cleaned_changelog)}]]></changelog>")
    for platform, target_file, repo_rel_path, source_type in sources:
        type_attr = f' type="{source_type}"' if source_type else ""
        lines.append(
            f'        <source platform="{platform}"{type_attr} file="{target_file}">{RAW_BASE}/{repo_rel_path}</source>'
        )
    lines.append("      </version>")
    return "\n".join(lines)


def upsert_version_in_index(
    index_path: Path,
    version_name: str,
    timestamp_iso: str,
    sources: list[tuple[str, str, str, str | None]],
    changelog: str = "",
    package_name: str = "MyDaw_Extension.ext",
) -> None:
    raw = index_path.read_text(encoding="utf-8")
    block = build_version_xml_block(version_name, timestamp_iso, sources, changelog)

    pkg_re = re.compile(
        rf'(<reapack\s+[^>]*name="{re.escape(package_name)}"[^>]*>)(.*?)(</reapack>)',
        re.DOTALL,
    )
    m_pkg = pkg_re.search(raw)
    if not m_pkg:
        raise ValueError(f'Could not find <reapack name="{package_name}"> in {index_path}')

    pkg_open, pkg_body, pkg_close = m_pkg.groups()

    existing_re = re.compile(
        rf'[ \t]*<version\s+name="{re.escape(version_name)}"[^>]*>.*?</version>',
        re.DOTALL,
    )
    if existing_re.search(pkg_body):
        new_body = existing_re.sub(block, pkg_body, count=1)
    else:
        trimmed = pkg_body.rstrip()
        new_body = trimmed + "\n\n" + block + "\n    "

    updated = raw[: m_pkg.start()] + pkg_open + new_body + pkg_close + raw[m_pkg.end() :]

    # Validate XML well-formedness before writing.
    ET.fromstring(updated.encode("utf-8"))
    index_path.write_text(updated, encoding="utf-8")


def cmd_record_beta(args: argparse.Namespace) -> int:
    product = getattr(args, "product", "mydaw")
    cfg = PRODUCTS[product]
    repo_dir = Path(args.repo_dir).resolve()
    base_dir = repo_dir / cfg["subdir"] if cfg["subdir"] else repo_dir
    index_path = repo_dir / "index.xml"
    manifest_path = repo_dir / cfg["manifest_rel"]

    for _, _, repo_rel_path, _ in cfg["beta_bins"]:
        if not (repo_dir / repo_rel_path).is_file():
            print(f"ERROR: Missing required beta binary: {repo_rel_path}", file=sys.stderr)
            return 1

    beta_version = normalize_beta_version(args.tag)
    now_iso = utc_now_iso()

    sources = [
        (platform, target_file, repo_rel_path, None)
        for platform, target_file, repo_rel_path, _ in cfg["beta_bins"]
    ]
    changelog = args.changelog.strip() or f"Beta build from tag {args.tag}"
    upsert_version_in_index(
        index_path,
        beta_version,
        now_iso,
        sources,
        changelog,
        package_name=cfg["package_name"],
    )

    beta_files = [file_key for _, _, _, file_key in cfg["beta_bins"]] + list(cfg["extra_beta_files"])
    manifest = load_manifest(manifest_path)
    manifest["beta"] = {
        "version": beta_version,
        "tag": args.tag,
        "commit": args.commit,
        "run_id": args.run_id,
        "published_at": now_iso,
        "files": collect_file_stats(base_dir, beta_files),
    }
    save_manifest(manifest_path, manifest)

    print(
        f"Recorded {product} beta {beta_version} (tag={args.tag}) in "
        f"{cfg['manifest_rel']} and index.xml ({cfg['package_name']})."
    )
    return 0


def cmd_validate_promote_version(args: argparse.Namespace) -> int:
    product = getattr(args, "product", "mydaw")
    cfg = PRODUCTS[product]
    repo_dir = Path(args.repo_dir).resolve()
    index_path = repo_dir / "index.xml"
    version = args.version.strip()

    if not SEMVER_STABLE_RE.match(version):
        print(
            f"ERROR: Stable version must match SemVer X.Y.Z (e.g. 1.0.0 or 3.0.0), got {version!r}",
            file=sys.stderr,
        )
        return 1

    existing = get_existing_versions(index_path, package_name=cfg["package_name"])
    stable_versions = [v for v, is_stable, _ in existing if is_stable]
    for prev in stable_versions:
        if compare_reapack_versions(version, prev) <= 0:
            print(
                f"ERROR: Target stable version {version!r} is NOT newer than existing stable version "
                f"{prev!r} in {cfg['package_name']} under ReaPack segment comparison!",
                file=sys.stderr,
            )
            return 1

    print(f"Validated {product} target stable version {version} > {stable_versions}")
    return 0


def cmd_promote(args: argparse.Namespace) -> int:
    if cmd_validate_promote_version(args) != 0:
        return 1

    product = getattr(args, "product", "mydaw")
    cfg = PRODUCTS[product]
    repo_dir = Path(args.repo_dir).resolve()
    base_dir = repo_dir / cfg["subdir"] if cfg["subdir"] else repo_dir
    index_path = repo_dir / "index.xml"
    version_h_path = repo_dir / cfg["version_h_rel"]
    manifest_path = repo_dir / cfg["manifest_rel"]
    version = args.version.strip()
    now_iso = utc_now_iso()

    for _, _, repo_rel_path, _ in cfg["stable_bins"]:
        if not (repo_dir / repo_rel_path).is_file():
            print(f"ERROR: Missing promoted stable binary: {repo_rel_path}", file=sys.stderr)
            return 1

    ext_sources: list[tuple[str, str, str, str | None]] = [
        (platform, target_file, repo_rel_path, None)
        for platform, target_file, repo_rel_path, _ in cfg["stable_bins"]
    ]
    config_sources: list[tuple[str, str, str, str | None]] = []
    if args.include_config_zips:
        if not cfg["supports_config_zips"]:
            print(
                f"ERROR: --include-config-zips is not supported for --product {product}",
                file=sys.stderr,
            )
            return 1
        for platform, target_path, repo_zip in CONFIG_ZIPS:
            if not (repo_dir / repo_zip).is_file():
                print(f"ERROR: --include-config-zips set, but missing {repo_zip}", file=sys.stderr)
                return 1
            config_sources.append((platform, target_path, repo_zip, None))

    manifest = load_manifest(manifest_path)
    prev_prod = manifest.get("prod")
    prev_beta = manifest.get("beta") or {}
    commit_sha = args.commit or prev_beta.get("commit", "")
    source_tag = prev_beta.get("tag", version)

    write_stable_version_h(version_h_path, version, commit_sha, product=product)
    upsert_version_in_index(
        index_path,
        version,
        now_iso,
        ext_sources,
        args.changelog or "",
        package_name=cfg["package_name"],
    )
    if config_sources:
        upsert_version_in_index(
            index_path,
            version,
            now_iso,
            config_sources,
            args.changelog or f"MyDaw configuration package for {version}",
            package_name="MyDaw_Config.zip",
        )

    stable_files = [file_key for _, _, _, file_key in cfg["stable_bins"]] + list(
        cfg["extra_stable_files"]
    )
    old_files = list(cfg["old_files"])

    if prev_prod:
        old_entry = dict(prev_prod)
        old_entry["demoted_at"] = now_iso
        old_entry["files"] = collect_file_stats(base_dir, old_files)
        manifest["old"] = old_entry

    manifest["prod"] = {
        "version": version,
        "promoted_from_tag": source_tag,
        "commit": commit_sha,
        "published_at": now_iso,
        "files": collect_file_stats(base_dir, stable_files),
    }
    if not args.keep_beta:
        manifest["beta"] = None

    save_manifest(manifest_path, manifest)
    print(
        f"Promoted {product} stable {version} -> updated {cfg['version_h_rel']}, "
        f"index.xml ({cfg['package_name']}), and {cfg['manifest_rel']}."
    )
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    repo_dir = Path(args.repo_dir).resolve()
    index_path = repo_dir / "index.xml"

    tree = ET.parse(index_path)
    root = tree.getroot()
    packages = root.findall(".//reapack")
    if not packages:
        print("ERROR: No <reapack> entries found in index.xml", file=sys.stderr)
        return 1

    total_versions = 0
    mydaw_versions = 0
    bad_times: list[tuple[str, str, str]] = []
    pkg_summary: list[str] = []

    for pkg in packages:
        pkg_name = pkg.attrib.get("name", "<unnamed>")
        ver_elems = pkg.findall("version")
        for ver in ver_elems:
            name = ver.attrib.get("name", "")
            time_attr = ver.attrib.get("time", "")
            parse_reapack_version(name)
            if not ISO_UTC_RE.match(time_attr):
                bad_times.append((pkg_name, name, time_attr))
        count = len(ver_elems)
        total_versions += count
        if pkg_name == "MyDaw_Extension.ext":
            mydaw_versions = count
        pkg_summary.append(f"{pkg_name}={count}")

    if mydaw_versions == 0:
        print("ERROR: No <version> entries found in MyDaw_Extension.ext", file=sys.stderr)
        return 1

    if bad_times:
        print(f"ERROR: Non-ISO-8601 timestamps in index.xml: {bad_times}", file=sys.stderr)
        return 1

    for mf_rel in ("release-manifest.json", "forge/release-manifest.json"):
        mf_path = repo_dir / mf_rel
        if mf_path.is_file():
            json.loads(mf_path.read_text(encoding="utf-8"))

    print(
        f"Validation OK: {total_versions} version(s) across {len(packages)} package(s) "
        f"({', '.join(pkg_summary)}), valid ISO-8601 UTC timestamps."
    )
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="MyDaw & Forge MydawConfig release automation helper")
    sub = parser.add_subparsers(dest="command", required=True)

    p_beta = sub.add_parser("record-beta")
    p_beta.add_argument("--repo-dir", required=True)
    p_beta.add_argument("--product", choices=("mydaw", "forge"), default="mydaw")
    p_beta.add_argument("--tag", required=True)
    p_beta.add_argument("--commit", default="")
    p_beta.add_argument("--run-id", default="")
    p_beta.add_argument("--changelog", default="")

    p_check = sub.add_parser("validate-promote-version")
    p_check.add_argument("--repo-dir", required=True)
    p_check.add_argument("--product", choices=("mydaw", "forge"), default="mydaw")
    p_check.add_argument("--version", required=True)

    p_prom = sub.add_parser("promote")
    p_prom.add_argument("--repo-dir", required=True)
    p_prom.add_argument("--product", choices=("mydaw", "forge"), default="mydaw")
    p_prom.add_argument("--version", required=True)
    p_prom.add_argument("--changelog", default="")
    p_prom.add_argument("--commit", default="")
    p_prom.add_argument("--include-config-zips", action="store_true")
    p_prom.add_argument("--keep-beta", action="store_true")

    p_val = sub.add_parser("validate")
    p_val.add_argument("--repo-dir", required=True)

    args = parser.parse_args()
    if args.command == "record-beta":
        return cmd_record_beta(args)
    if args.command == "validate-promote-version":
        return cmd_validate_promote_version(args)
    if args.command == "promote":
        return cmd_promote(args)
    if args.command == "validate":
        return cmd_validate(args)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
