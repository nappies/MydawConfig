# Forge Lossless Compact FFmpeg Packages

Minimal, self-contained, statically linked `ffmpeg` + `ffprobe` builds tailored for the **Forge Lossless** 1-click downloader across all 5 desktop targets.

## Target Archives

| Platform | Archive | Contents | Direct Raw URL |
| --- | --- | --- | --- |
| Windows x64 | `forge-ffmpeg-win64.zip` | `bin/ffmpeg.exe`, `bin/ffprobe.exe`, `LICENSE.txt`, `BUILD_INFO.txt` | `https://raw.githubusercontent.com/nappies/MydawConfig/master/ffmpeg/forge-ffmpeg-win64.zip` |
| macOS Apple Silicon (arm64) | `forge-ffmpeg-macos-arm64.zip` | `bin/ffmpeg`, `bin/ffprobe`, `LICENSE.txt`, `BUILD_INFO.txt` | `https://raw.githubusercontent.com/nappies/MydawConfig/master/ffmpeg/forge-ffmpeg-macos-arm64.zip` |
| macOS Intel (x86_64) | `forge-ffmpeg-macos-x64.zip` | `bin/ffmpeg`, `bin/ffprobe`, `LICENSE.txt`, `BUILD_INFO.txt` | `https://raw.githubusercontent.com/nappies/MydawConfig/master/ffmpeg/forge-ffmpeg-macos-x64.zip` |
| Linux x64 (static musl) | `forge-ffmpeg-linux-x64.zip` | `bin/ffmpeg`, `bin/ffprobe`, `LICENSE.txt`, `BUILD_INFO.txt` | `https://raw.githubusercontent.com/nappies/MydawConfig/master/ffmpeg/forge-ffmpeg-linux-x64.zip` |
| Linux ARM64 (static musl) | `forge-ffmpeg-linux-arm64.zip` | `bin/ffmpeg`, `bin/ffprobe`, `LICENSE.txt`, `BUILD_INFO.txt` | `https://raw.githubusercontent.com/nappies/MydawConfig/master/ffmpeg/forge-ffmpeg-linux-arm64.zip` |

Machine-readable manifest with exact sizes and SHA256 hashes:
- `https://raw.githubusercontent.com/nappies/MydawConfig/master/ffmpeg/manifest.json`

## Build Profile & Included Components

Built with `--disable-everything --disable-autodetect --disable-doc --disable-ffplay --disable-network --disable-debug --enable-small --enable-gpl` (strictly **without `--enable-nonfree`**), `-Os`, dead-code section stripping (`-Wl,--gc-sections` / `-Wl,-dead_strip`), and `strip`:

- **Programs:** `ffmpeg`, `ffprobe`
- **Protocols:** `file`, `pipe`, `fd`
- **Input devices:** `lavfi` (`nullsrc`, `anullsrc`)
- **Demuxers:** `mp3`, `ogg` (Ogg/Opus/Vorbis), `flac`, `aac`, `wav`, `aiff`, `ac3`, `eac3`, `dts`, `mov` (MOV/MP4/M4A/iPod/3GP/3G2/F4V/ISMV), `matroska` (MKV/WebM), `mpegts`, `flv`, `avi`, `concat`, `ffmetadata`, `data`, `image2`, `image2pipe`, `srt`, `webvtt`, `ass`, `h264`, `hevc`, `mjpeg`, `image_{png,jpeg,webp}_pipe`
- **Muxers:** `mp3`, `ogg`, `oga`, `ogv`, `opus`, `flac`, `adts`, `wav`, `aiff`, `ac3`, `eac3`, `mov`, `mp4`, `ipod`, `tgp` (3GP), `tg2` (3G2), `f4v`, `ismv`, `matroska`, `matroska_audio`, `webm`, `mpegts`, `flv`, `avi`, `ffmetadata`, `null`, `data`, `image2`, `image2pipe`, `webp`, `srt`, `webvtt`, `ass`, `h264`, `hevc`, `mjpeg`
- **Decoders:** Audio (`mp3`, `mp3float`, `opus`, `vorbis`, `flac`, `aac`, `aac_latm`, `alac`, `ac3`, `eac3`, `dca`, `pcm_*`, `adpcm_*`); Video (`h264`, `hevc`, `vp8`, `vp9`, `av1`, `mpeg4`, `mpeg2video`, `mjpeg`, `png`, `webp`, `prores`, `dnxhd`, `wrapped_avframe`, `rawvideo`); Subtitles (`subrip`, `srt`, `webvtt`, `movtext`, `ass`, `ssa`, `text`)
- **Encoders:** Audio (`flac`, `aac`, `pcm_s16le`, `pcm_s24le`, `pcm_s32le`, `pcm_f32le`); Video (`libx264`, `mjpeg`, `png`, `mpeg4`, `libwebp`, `wrapped_avframe`, plus optional `libx265`); Subtitles (`srt`, `subrip`, `webvtt`, `movtext`, `ass`, `ssa`, `text`)
- **Parsers:** `aac`, `aac_latm`, `ac3`, `av1`, `dca`, `flac`, `h264`, `hevc`, `mjpeg`, `mpeg4video`, `mpegaudio`, `mpegvideo`, `opus`, `png`, `vorbis`, `vp8`, `vp9`, `webp`
- **Bitstream Filters:** `noise`, `aac_adtstoasc`, `h264_mp4toannexb`, `hevc_mp4toannexb`, `h264_metadata`, `hevc_metadata`, `extract_extradata`, `dump_extradata`, `remove_extradata`, `setts`, `vp9_superframe`, `vp9_superframe_split`, `null`
- **Filters:** `nullsrc`, `anullsrc`, `null`, `anull`, `silencedetect`, `blackdetect`, `select`, `metadata`, `scale`, `format`, `aformat`, `aresample`, `channelmap`, `pan`, `crop`, `setsar`, `transpose`, `hflip`, `vflip`, `fps`, `setpts`, `asetpts`, `copy`, `acopy`, `trim`, `atrim`

### Note on `libx265` (Optional HEVC Smart Cut)
- **Default (`include_x265=false`):** Keeps every platform archive ultra-compact (~6–9 MiB zipped). HEVC stream-copy cutting, lossless remuxing, HEVC decoding, and `hevc_metadata` / `hevc_mp4toannexb` BSFs all work natively without `libx265`.
- **Optional (`include_x265=true`):** Adds 8-bit static `libx265` + static C++ runtime (~4–6 MiB extra zipped per platform, ~10–15 MiB total). Toggleable via the workflow dispatch checkbox `include_x265`.

## Licensing & Corresponding Source (GPLv2)

Because these builds link static `x264` (`--enable-gpl`), the combined `ffmpeg` and `ffprobe` binaries are distributed under the **GNU General Public License v2.0 or later (GPL-2.0-or-later)**, strictly **without `--enable-nonfree`**.

- Every ZIP archive includes `LICENSE.txt` (full GPLv2 text) and `BUILD_INFO.txt` (exact FFmpeg version, component versions, SHA256 hashes, and `./configure` flags).
- **Corresponding Source** tarballs (exact byte-identical upstream archives used to build the binaries: FFmpeg, x264, libwebp, zlib, and x265 when enabled) are published alongside every build in the GitHub Release:
  - https://github.com/nappies/MydawConfig/releases/tag/ffmpeg-build-8.1.4
  - See `ffmpeg/versions.env` and `ffmpeg/manifest.json` for exact URLs and SHA256 checksums.

## Reproducing / Triggering a Build

Run the **Build Compact Forge Lossless FFmpeg** workflow (`.github/workflows/build-forge-ffmpeg.yml`) via GitHub Actions `workflow_dispatch`:
1. Open **Actions -> Build Compact Forge Lossless FFmpeg -> Run workflow**.
2. Leave defaults (`include_x265: false`, `include_webp: true`, `commit_binaries_to_repo: true`, `max_zip_mb: 20`).
3. Wait for all 5 platforms to build, run the 10-step smoke test + dynamic dependency audit, publish Corresponding Source tarballs to GitHub Release `ffmpeg-build-<version>`, and update `ffmpeg/manifest.json` + `ffmpeg/forge-ffmpeg-*.zip`.
