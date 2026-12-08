#!/usr/bin/env bash
# Smoke-test and dynamic-dependency verification suite for Forge Lossless FFmpeg.
#
# Usage:
#   ./ffmpeg/scripts/smoke_test.sh <target> <dist-dir>
#
# Example:
#   ./ffmpeg/scripts/smoke_test.sh win64 ./dist/win64

set -euo pipefail

if [ $# -lt 2 ]; then
  echo "Usage: $0 <win64|macos-arm64|macos-x64|linux-x64|linux-arm64> <dist-dir>" >&2
  exit 1
fi

TARGET="$1"
DIST_DIR="$2"
INCLUDE_X264="${INCLUDE_X264:-1}"
INCLUDE_X265="${INCLUDE_X265:-0}"
INCLUDE_WEBP="${INCLUDE_WEBP:-1}"
INCLUDE_ZLIB="${INCLUDE_ZLIB:-1}"

EXE_EXT=""
if [ "${TARGET}" = "win64" ]; then
  EXE_EXT=".exe"
fi

FFMPEG="${DIST_DIR}/bin/ffmpeg${EXE_EXT}"
FFPROBE="${DIST_DIR}/bin/ffprobe${EXE_EXT}"

for bin in "${FFMPEG}" "${FFPROBE}"; do
  if [ ! -f "${bin}" ]; then
    echo "FAIL: Missing binary: ${bin}" >&2
    exit 1
  fi
done

for meta in "${DIST_DIR}/LICENSE.txt" "${DIST_DIR}/BUILD_INFO.txt"; do
  if [ ! -s "${meta}" ]; then
    echo "FAIL: Missing or empty metadata file: ${meta}" >&2
    exit 1
  fi
done

TMP_TEST="$(mktemp -d 2>/dev/null || mktemp -d -t forge_ff_test)"
trap 'rm -rf "${TMP_TEST}"' EXIT

echo "=== [1/10] Version & strict nonfree check ==="
FF_VER="$("${FFMPEG}" -version)"
FP_VER="$("${FFPROBE}" -version)"
head -n 3 <<< "${FF_VER}"
head -n 3 <<< "${FP_VER}"

if grep -qi -- "--enable-nonfree" <<< "${FF_VER}"; then
  echo "FAIL: ffmpeg contains --enable-nonfree!" >&2
  exit 1
fi
if grep -qi -- "--enable-nonfree" <<< "${FP_VER}"; then
  echo "FAIL: ffprobe contains --enable-nonfree!" >&2
  exit 1
fi
echo "PASS: No --enable-nonfree detected."

echo "=== [2/10] LosslessEngine::checkHealth (lavfi nullsrc -> null) ==="
"${FFMPEG}" -hide_banner -f lavfi -i nullsrc=s=64x64:d=0.1 -f null -
echo "PASS: nullsrc health check succeeded."

echo "=== [3/10] FLAC lossless re-framing (-frame_size 4608) + ffprobe JSON ==="
"${FFMPEG}" -hide_banner -y -f lavfi -i "anullsrc=channel_layout=stereo:sample_rate=44100" \
  -t 0.5 -acodec flac -frame_size 4608 "${TMP_TEST}/test.flac"
PROBE_JSON="$("${FFPROBE}" -v error -print_format json -show_format -show_streams "${TMP_TEST}/test.flac")"
grep -q '"codec_name": "flac"' <<< "${PROBE_JSON}"
echo "PASS: FLAC -frame_size 4608 + ffprobe JSON verified."

echo "=== [4/10] silencedetect filter ==="
SILENCE_OUT="$("${FFMPEG}" -hide_banner -i "${TMP_TEST}/test.flac" \
  -filter:a "silencedetect=n=-30dB:d=0.1" -f null - 2>&1)"
grep -q "silence_start:" <<< "${SILENCE_OUT}"
echo "PASS: silencedetect verified."

echo "=== [5/10] blackdetect filter ==="
BLACK_OUT="$("${FFMPEG}" -hide_banner -f lavfi -i "nullsrc=s=64x64:d=0.5" \
  -filter:v "blackdetect=d=0.1:pic_th=0.98:pix_th=0.10" -f null - 2>&1)"
grep -q "black_start:" <<< "${BLACK_OUT}"
echo "PASS: blackdetect verified."

echo "=== [6/10] select + metadata scene detection filter ==="
"${FFMPEG}" -hide_banner -f lavfi -i "nullsrc=s=64x64:d=0.2" \
  -filter:v "select='gt(scene,0.3)',metadata=print:file=-:direct=1" -f null - >/dev/null
echo "PASS: select+metadata verified."

if [ "${INCLUDE_X264}" = "1" ]; then
  echo "=== [7/10] libx264 Video Smart Cut + proxy filters + concat stdin pipe + BSFs ==="
  "${FFMPEG}" -hide_banner -y -f lavfi -i "nullsrc=s=128x72:r=25:d=0.4" \
    -vf "scale=-2:64,format=yuv420p" -c:v libx264 -profile:v baseline -preset:v ultrafast -crf 28 \
    "${TMP_TEST}/seg1.mp4"
  cp -f "${TMP_TEST}/seg1.mp4" "${TMP_TEST}/seg2.mp4"

  # Normalize path for Windows MSYS2 vs native ffmpeg.exe
  SEG1_PATH="${TMP_TEST}/seg1.mp4"
  SEG2_PATH="${TMP_TEST}/seg2.mp4"
  if [ "${TARGET}" = "win64" ] && command -v cygpath >/dev/null 2>&1; then
    SEG1_PATH="$(cygpath -m "${SEG1_PATH}")"
    SEG2_PATH="$(cygpath -m "${SEG2_PATH}")"
  fi

  # Concat via stdin pipe (matches LosslessEngine::concatFiles)
  printf "file 'file:%s'\nfile 'file:%s'\n" "${SEG1_PATH}" "${SEG2_PATH}" | \
    "${FFMPEG}" -hide_banner -y -f concat -safe 0 -protocol_whitelist file,pipe,fd -i - \
      -c copy -movflags +faststart "${TMP_TEST}/merged.mp4"
  MERGED_JSON="$("${FFPROBE}" -v error -print_format json -show_streams "${TMP_TEST}/merged.mp4")"
  grep -q '"codec_name": "h264"' <<< "${MERGED_JSON}"

  # decimateKeyframes BSF: noise + setts
  "${FFMPEG}" -hide_banner -y -i "${TMP_TEST}/merged.mp4" -map v:0 -c copy \
    -bsf:v "noise=drop=not(key),setts=ts='N/25/TB_OUT'" -an "${TMP_TEST}/decimated.mp4"

  # h264_metadata + h264_mp4toannexb BSFs
  "${FFMPEG}" -hide_banner -y -i "${TMP_TEST}/seg1.mp4" -c copy \
    -bsf:v "h264_metadata=sample_aspect_ratio=1/1,h264_mp4toannexb" -f mpegts "${TMP_TEST}/out.ts"
  echo "PASS: libx264, concat pipe, noise+setts BSF, h264_metadata BSF verified."
else
  echo "=== [7/10] Skipping libx264 tests (INCLUDE_X264=0) ==="
fi

echo "=== [8/10] Frame capture (JPEG / PNG / WebP) & subtitles ==="
if [ "${INCLUDE_X264}" = "1" ]; then
  "${FFMPEG}" -hide_banner -y -i "${TMP_TEST}/seg1.mp4" -frames:v 1 -f image2 "${TMP_TEST}/frame.jpg"
  if [ "${INCLUDE_ZLIB}" = "1" ]; then
    "${FFMPEG}" -hide_banner -y -i "${TMP_TEST}/seg1.mp4" -frames:v 1 -f image2 "${TMP_TEST}/frame.png"
  fi
  if [ "${INCLUDE_WEBP}" = "1" ]; then
    "${FFMPEG}" -hide_banner -y -i "${TMP_TEST}/seg1.mp4" -frames:v 1 -c:v libwebp -f image2 "${TMP_TEST}/frame.webp"
  fi
fi

cat > "${TMP_TEST}/sub.srt" <<'EOF'
1
00:00:00,000 --> 00:00:01,000
Forge Lossless smoke test
EOF
"${FFMPEG}" -hide_banner -y -i "${TMP_TEST}/sub.srt" -f webvtt "${TMP_TEST}/sub.vtt"
"${FFMPEG}" -hide_banner -y -i "${TMP_TEST}/sub.srt" -c:s mov_text -f mp4 "${TMP_TEST}/sub.mp4"
echo "PASS: Frame capture & subtitle encoders verified."

if [ "${INCLUDE_X265}" = "1" ]; then
  echo "=== [9/10] Optional libx265 HEVC Smart Cut check ==="
  "${FFMPEG}" -hide_banner -y -f lavfi -i "nullsrc=s=128x72:r=25:d=0.2" \
    -vf "format=yuv420p" -c:v libx265 -preset ultrafast -crf 28 "${TMP_TEST}/hevc.mp4"
  HEVC_JSON="$("${FFPROBE}" -v error -print_format json -show_streams "${TMP_TEST}/hevc.mp4")"
  grep -q '"codec_name": "hevc"' <<< "${HEVC_JSON}"
  echo "PASS: libx265 verified."
else
  echo "=== [9/10] Skipping libx265 test (INCLUDE_X265=0) ==="
fi

echo "=== [10/10] Dynamic library dependency audit (${TARGET}) ==="
case "${TARGET}" in
  win64)
    for bin in "${FFMPEG}" "${FFPROBE}"; do
      echo "Checking DLL imports for $(basename "${bin}"):"
      DLLS="$(objdump -p "${bin}" | awk '/DLL Name:/ {print $3}')"
      echo "${DLLS}"
      while IFS= read -r dll; do
        [ -z "${dll}" ] && continue
        low="$(echo "${dll}" | tr '[:upper:]' '[:lower:]')"
        case "${low}" in
          kernel32.dll|user32.dll|advapi32.dll|shell32.dll|ole32.dll|bcrypt.dll|ws2_32.dll|msvcrt.dll|ucrtbase.dll|ntdll.dll|api-ms-win-crt-*.dll)
            ;;
          *)
            echo "FAIL: Disallowed non-OS DLL dependency on Windows: ${dll}" >&2
            exit 1
            ;;
        esac
      done <<< "${DLLS}"
    done
    ;;
  macos-*)
    for bin in "${FFMPEG}" "${FFPROBE}"; do
      echo "Checking dylib imports for $(basename "${bin}"):"
      DYLIBS="$(otool -L "${bin}" | tail -n +2 | awk '{print $1}')"
      echo "${DYLIBS}"
      while IFS= read -r lib; do
        [ -z "${lib}" ] && continue
        case "${lib}" in
          /usr/lib/libSystem.B.dylib|/usr/lib/libc++.1.dylib|/usr/lib/libobjc.A.dylib|/System/Library/Frameworks/*)
            ;;
          *)
            echo "FAIL: Disallowed non-system dylib dependency on macOS: ${lib}" >&2
            exit 1
            ;;
        esac
      done <<< "${DYLIBS}"
      # Verify architecture matches target
      EXPECTED_ARCH="arm64"
      [ "${TARGET}" = "macos-x64" ] && EXPECTED_ARCH="x86_64"
      ARCHS="$(lipo -archs "${bin}")"
      grep -qw "${EXPECTED_ARCH}" <<< "${ARCHS}"
    done
    ;;
  linux-*)
    for bin in "${FFMPEG}" "${FFPROBE}"; do
      echo "Checking shared libraries for $(basename "${bin}"):"
      LDD_OUT="$(ldd "${bin}" 2>&1 || true)"
      echo "${LDD_OUT}"
      # Static musl binaries report "Not a valid dynamic program" / "not a dynamic executable" / "statically linked"
      if grep -qiE "not a dynamic executable|statically linked|Not a valid dynamic program" <<< "${LDD_OUT}"; then
        echo "  -> Fully statically linked binary!"
      else
        # Fallback if built on glibc: ensure only core OS libs
        if grep -vE '(linux-vdso|libc\.so|libm\.so|libpthread\.so|libdl\.so|librt\.so|ld-linux|libgcc_s\.so)' <<< "${LDD_OUT}" | grep '=>' >/dev/null; then
          echo "FAIL: Disallowed shared library dependency on Linux!" >&2
          exit 1
        fi
      fi
    done
    ;;
esac

echo "================================================================"
echo "ALL SMOKE TESTS PASSED for ${TARGET}!"
echo "================================================================"
