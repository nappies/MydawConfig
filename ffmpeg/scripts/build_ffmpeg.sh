#!/usr/bin/env bash
# Unified cross-platform static builder for Forge Lossless FFmpeg.
#
# Usage:
#   ./ffmpeg/scripts/build_ffmpeg.sh <target>
#
# Targets:
#   win64        (Windows x64 via MSYS2 UCRT64/MINGW64)
#   macos-arm64  (macOS Apple Silicon, MACOSX_DEPLOYMENT_TARGET=11.0)
#   macos-x64    (macOS Intel x86_64, MACOSX_DEPLOYMENT_TARGET=11.0)
#   linux-x64    (Linux x86_64 static musl inside Alpine container)
#   linux-arm64  (Linux ARM64 static musl inside Alpine container)
#
# Environment overrides:
#   WORK_DIR      (default: ./build-work/<target>)
#   SOURCES_DIR   (default: ./build-sources)
#   OUT_DIR       (default: ./dist/<target>)
#   INCLUDE_X264  (default: 1)
#   INCLUDE_X265  (default: 0)
#   INCLUDE_WEBP  (default: 1)
#   INCLUDE_ZLIB  (default: 1)
#   RELEASE_TAG   (default: ffmpeg-build-${FFMPEG_VERSION})

set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <win64|macos-arm64|macos-x64|linux-x64|linux-arm64>" >&2
  exit 1
fi

TARGET="$1"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FFMPEG_DIR="$(cd "${SCRIPT_DIR}/.." && pwd)"

# shellcheck source=../versions.env
source "${FFMPEG_DIR}/versions.env"
# shellcheck source=./configure_flags.sh
source "${SCRIPT_DIR}/configure_flags.sh"

INCLUDE_X264="${INCLUDE_X264:-1}"
INCLUDE_X265="${INCLUDE_X265:-0}"
INCLUDE_WEBP="${INCLUDE_WEBP:-1}"
INCLUDE_ZLIB="${INCLUDE_ZLIB:-1}"
RELEASE_TAG="${RELEASE_TAG:-ffmpeg-build-${FFMPEG_VERSION}}"

WORK_DIR="${WORK_DIR:-$(pwd)/build-work/${TARGET}}"
SOURCES_DIR="${SOURCES_DIR:-$(pwd)/build-sources}"
OUT_DIR="${OUT_DIR:-$(pwd)/dist/${TARGET}}"
PREFIX="${WORK_DIR}/prefix"
SRC_BUILD="${WORK_DIR}/src"

mkdir -p "${WORK_DIR}" "${SOURCES_DIR}" "${OUT_DIR}/bin" "${PREFIX}/lib/pkgconfig" "${SRC_BUILD}"

NPROC="$(nproc 2>/dev/null || sysctl -n hw.ncpu 2>/dev/null || echo 4)"

# Strictly isolate pkg-config so host Homebrew / system dynamic libs can never leak in
export PKG_CONFIG_LIBDIR="${PREFIX}/lib/pkgconfig"
export PKG_CONFIG_PATH="${PREFIX}/lib/pkgconfig"
export PATH="${PREFIX}/bin:${PATH}"

download_if_missing() {
  local url="$1"
  local filename="$2"
  local dest="${SOURCES_DIR}/${filename}"
  if [ -f "${dest}" ] && [ -s "${dest}" ]; then
    echo "[sources] Reusing cached ${filename}"
  else
    echo "[sources] Downloading ${url} -> ${dest}"
    curl -fsSL --retry 3 --retry-delay 3 -o "${dest}.part" "${url}"
    mv "${dest}.part" "${dest}"
  fi
}

echo "================================================================"
echo "Forge Lossless FFmpeg Build"
echo "  Target       : ${TARGET}"
echo "  FFmpeg       : ${FFMPEG_VERSION}"
echo "  x264         : ${INCLUDE_X264} (${X264_VERSION})"
echo "  x265         : ${INCLUDE_X265} (${X265_VERSION})"
echo "  libwebp      : ${INCLUDE_WEBP} (${LIBWEBP_VERSION})"
echo "  zlib         : ${INCLUDE_ZLIB} (${ZLIB_VERSION})"
echo "  Jobs         : ${NPROC}"
echo "  Prefix       : ${PREFIX}"
echo "  Output       : ${OUT_DIR}"
echo "================================================================"

# Target-specific compiler & linker setup
EXE_EXT=""
TARGET_CFLAGS="-Os -ffunction-sections -fdata-sections"
TARGET_CXXFLAGS="-Os -ffunction-sections -fdata-sections"
TARGET_LDFLAGS=""
CMAKE_EXTRA_ARGS=(-DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCMAKE_BUILD_TYPE=MinSizeRel -DCMAKE_INSTALL_PREFIX="${PREFIX}" -DCMAKE_INSTALL_LIBDIR=lib)
FFMPEG_PLATFORM_FLAGS=(--pkg-config-flags=--static)
X264_EXTRA_FLAGS=()

case "${TARGET}" in
  win64)
    EXE_EXT=".exe"
    TARGET_LDFLAGS="-static -static-libgcc -Wl,--gc-sections"
    if [ "${INCLUDE_X265}" = "1" ]; then
      TARGET_LDFLAGS="${TARGET_LDFLAGS} -static-libstdc++"
    fi
    CMAKE_EXTRA_ARGS+=(-G "Unix Makefiles")
    FFMPEG_PLATFORM_FLAGS+=(
      --arch=x86_64
      --target-os=mingw32
      --disable-pthreads
      --enable-w32threads
    )
    X264_EXTRA_FLAGS+=(--enable-win32thread)
    ;;
  macos-arm64)
    export MACOSX_DEPLOYMENT_TARGET="11.0"
    TARGET_CFLAGS="-Os -arch arm64 -mmacosx-version-min=11.0 -ffunction-sections -fdata-sections"
    TARGET_CXXFLAGS="${TARGET_CFLAGS}"
    TARGET_LDFLAGS="-arch arm64 -mmacosx-version-min=11.0 -Wl,-dead_strip"
    CMAKE_EXTRA_ARGS+=(
      -G "Unix Makefiles"
      -DCMAKE_OSX_ARCHITECTURES=arm64
      -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0
    )
    FFMPEG_PLATFORM_FLAGS+=(
      --arch=arm64
      --target-os=darwin
      --enable-pthreads
      --disable-audiotoolbox
      --disable-videotoolbox
      --disable-coreimage
      --disable-appkit
      --disable-avfoundation
      --disable-securetransport
    )
    ;;
  macos-x64)
    export MACOSX_DEPLOYMENT_TARGET="11.0"
    TARGET_CFLAGS="-Os -arch x86_64 -mmacosx-version-min=11.0 -ffunction-sections -fdata-sections"
    TARGET_CXXFLAGS="${TARGET_CFLAGS}"
    TARGET_LDFLAGS="-arch x86_64 -mmacosx-version-min=11.0 -Wl,-dead_strip"
    CMAKE_EXTRA_ARGS+=(
      -G "Unix Makefiles"
      -DCMAKE_OSX_ARCHITECTURES=x86_64
      -DCMAKE_OSX_DEPLOYMENT_TARGET=11.0
    )
    FFMPEG_PLATFORM_FLAGS+=(
      --arch=x86_64
      --target-os=darwin
      --enable-pthreads
      --disable-audiotoolbox
      --disable-videotoolbox
      --disable-coreimage
      --disable-appkit
      --disable-avfoundation
      --disable-securetransport
    )
    ;;
  linux-x64)
    TARGET_LDFLAGS="-static -Wl,--gc-sections"
    CMAKE_EXTRA_ARGS+=(-G "Unix Makefiles")
    FFMPEG_PLATFORM_FLAGS+=(
      --arch=x86_64
      --target-os=linux
      --enable-pthreads
    )
    ;;
  linux-arm64)
    TARGET_LDFLAGS="-static -Wl,--gc-sections"
    CMAKE_EXTRA_ARGS+=(-G "Unix Makefiles")
    FFMPEG_PLATFORM_FLAGS+=(
      --arch=aarch64
      --target-os=linux
      --enable-pthreads
    )
    ;;
  *)
    echo "Unsupported target: ${TARGET}" >&2
    exit 1
    ;;
esac

# 1. Fetch required upstream tarballs
download_if_missing "${FFMPEG_URL}" "${FFMPEG_TARBALL}"
if [ "${INCLUDE_ZLIB}" = "1" ]; then
  download_if_missing "${ZLIB_URL}" "${ZLIB_TARBALL}"
fi
if [ "${INCLUDE_X264}" = "1" ]; then
  download_if_missing "${X264_URL}" "${X264_TARBALL}"
fi
if [ "${INCLUDE_WEBP}" = "1" ]; then
  download_if_missing "${LIBWEBP_URL}" "${LIBWEBP_TARBALL}"
fi
if [ "${INCLUDE_X265}" = "1" ]; then
  download_if_missing "${X265_URL}" "${X265_TARBALL}"
fi

# 2. Build static zlib
if [ "${INCLUDE_ZLIB}" = "1" ]; then
  echo "[build] Building static zlib ${ZLIB_VERSION}..."
  rm -rf "${SRC_BUILD}/zlib"
  mkdir -p "${SRC_BUILD}/zlib"
  tar -xf "${SOURCES_DIR}/${ZLIB_TARBALL}" -C "${SRC_BUILD}/zlib" --strip-components=1
  pushd "${SRC_BUILD}/zlib" >/dev/null
  if [ "${TARGET}" = "win64" ]; then
    make -f win32/Makefile.gcc PREFIX="" libz.a CFLAGS="${TARGET_CFLAGS}" -j"${NPROC}"
    mkdir -p "${PREFIX}/include" "${PREFIX}/lib/pkgconfig"
    cp zlib.h zconf.h "${PREFIX}/include/"
    cp libz.a "${PREFIX}/lib/"
    cat > "${PREFIX}/lib/pkgconfig/zlib.pc" <<EOF
prefix=${PREFIX}
exec_prefix=\${prefix}
libdir=\${prefix}/lib
includedir=\${prefix}/include

Name: zlib
Description: zlib compression library
Version: ${ZLIB_VERSION}
Libs: -L\${libdir} -lz
Cflags: -I\${includedir}
EOF
  else
    CFLAGS="${TARGET_CFLAGS}" ./configure --static --prefix="${PREFIX}"
    make -j"${NPROC}"
    make install
  fi
  popd >/dev/null
fi

# 3. Build static x264 (8-bit, GPLv2+)
if [ "${INCLUDE_X264}" = "1" ]; then
  echo "[build] Building static x264 ${X264_VERSION}..."
  rm -rf "${SRC_BUILD}/x264"
  mkdir -p "${SRC_BUILD}/x264"
  tar -xf "${SOURCES_DIR}/${X264_TARBALL}" -C "${SRC_BUILD}/x264" --strip-components=1
  pushd "${SRC_BUILD}/x264" >/dev/null
  ./configure \
    --prefix="${PREFIX}" \
    --enable-static \
    --disable-shared \
    --disable-cli \
    --disable-opencl \
    --disable-lavf \
    --disable-ffms \
    --disable-gpac \
    --disable-lsmash \
    --disable-swscale \
    --bit-depth=8 \
    --enable-pic \
    --extra-cflags="${TARGET_CFLAGS}" \
    --extra-ldflags="${TARGET_LDFLAGS}" \
    ${X264_EXTRA_FLAGS[@]+"${X264_EXTRA_FLAGS[@]}"}
  make -j"${NPROC}"
  make install-lib-static
  popd >/dev/null
fi

# 4. Build static libwebp (BSD-3-Clause)
if [ "${INCLUDE_WEBP}" = "1" ]; then
  echo "[build] Building static libwebp ${LIBWEBP_VERSION}..."
  rm -rf "${SRC_BUILD}/libwebp"
  mkdir -p "${SRC_BUILD}/libwebp"
  tar -xf "${SOURCES_DIR}/${LIBWEBP_TARBALL}" -C "${SRC_BUILD}/libwebp" --strip-components=1
  cmake -S "${SRC_BUILD}/libwebp" -B "${SRC_BUILD}/libwebp/build" \
    "${CMAKE_EXTRA_ARGS[@]}" \
    -DCMAKE_C_FLAGS="${TARGET_CFLAGS}" \
    -DBUILD_SHARED_LIBS=OFF \
    -DWEBP_BUILD_ANIM_UTILS=OFF \
    -DWEBP_BUILD_CWEBP=OFF \
    -DWEBP_BUILD_DWEBP=OFF \
    -DWEBP_BUILD_GIF2WEBP=OFF \
    -DWEBP_BUILD_IMG2WEBP=OFF \
    -DWEBP_BUILD_VWEBP=OFF \
    -DWEBP_BUILD_WEBPINFO=OFF \
    -DWEBP_BUILD_LIBWEBPMUX=ON \
    -DWEBP_BUILD_WEBPMUX=OFF \
    -DWEBP_BUILD_EXTRAS=OFF
  cmake --build "${SRC_BUILD}/libwebp/build" -j"${NPROC}"
  cmake --install "${SRC_BUILD}/libwebp/build"
fi

# 5. Optional: Build static x265 (8-bit, GPLv2+)
if [ "${INCLUDE_X265}" = "1" ]; then
  echo "[build] Building static x265 ${X265_VERSION}..."
  rm -rf "${SRC_BUILD}/x265"
  mkdir -p "${SRC_BUILD}/x265"
  tar -xf "${SOURCES_DIR}/${X265_TARBALL}" -C "${SRC_BUILD}/x265" --strip-components=1
  X265_CMAKE_FLAGS=(
    "${CMAKE_EXTRA_ARGS[@]}"
    -DCMAKE_C_FLAGS="${TARGET_CFLAGS}"
    -DCMAKE_CXX_FLAGS="${TARGET_CXXFLAGS}"
    -DENABLE_SHARED=OFF
    -DENABLE_CLI=OFF
    -DHIGH_BIT_DEPTH=OFF
    -DENABLE_TESTS=OFF
  )
  cmake -S "${SRC_BUILD}/x265/source" -B "${SRC_BUILD}/x265/build" "${X265_CMAKE_FLAGS[@]}"
  cmake --build "${SRC_BUILD}/x265/build" -j"${NPROC}"
  cmake --install "${SRC_BUILD}/x265/build"
fi

# 6. Build static FFmpeg (ffmpeg + ffprobe only)
echo "[build] Extracting FFmpeg ${FFMPEG_VERSION}..."
rm -rf "${SRC_BUILD}/ffmpeg" "${WORK_DIR}/ffmpeg-build"
mkdir -p "${SRC_BUILD}/ffmpeg" "${WORK_DIR}/ffmpeg-build"
tar -xf "${SOURCES_DIR}/${FFMPEG_TARBALL}" -C "${SRC_BUILD}/ffmpeg" --strip-components=1

build_ffmpeg_configure_flags

FFMPEG_FULL_FLAGS=(
  --prefix="${PREFIX}"
  "${FFMPEG_PLATFORM_FLAGS[@]}"
  --extra-cflags="-I${PREFIX}/include ${TARGET_CFLAGS}"
  --extra-ldflags="-L${PREFIX}/lib ${TARGET_LDFLAGS}"
  "${FFMPEG_CONFIGURE_FLAGS[@]}"
)

# On Windows with x265 (C++ static lib), link libstdc++ statically
if [ "${TARGET}" = "win64" ] && [ "${INCLUDE_X265}" = "1" ]; then
  FFMPEG_FULL_FLAGS+=(--extra-libs="-lstdc++")
fi

pushd "${WORK_DIR}/ffmpeg-build" >/dev/null
echo "[build] Configuring FFmpeg ${FFMPEG_VERSION}..."
"${SRC_BUILD}/ffmpeg/configure" "${FFMPEG_FULL_FLAGS[@]}"

echo "[build] Compiling FFmpeg (${NPROC} jobs)..."
make -j"${NPROC}" ffmpeg"${EXE_EXT}" ffprobe"${EXE_EXT}"
popd >/dev/null

cp -f "${WORK_DIR}/ffmpeg-build/ffmpeg${EXE_EXT}" "${OUT_DIR}/bin/ffmpeg${EXE_EXT}"
cp -f "${WORK_DIR}/ffmpeg-build/ffprobe${EXE_EXT}" "${OUT_DIR}/bin/ffprobe${EXE_EXT}"

# Strip binaries for minimal archive size
echo "[build] Stripping binaries..."
case "${TARGET}" in
  macos-*)
    strip -x "${OUT_DIR}/bin/ffmpeg" "${OUT_DIR}/bin/ffprobe"
    chmod 0755 "${OUT_DIR}/bin/ffmpeg" "${OUT_DIR}/bin/ffprobe"
    # Ad-hoc codesign required on Apple Silicon and recommended on Intel macOS
    codesign --force --sign - "${OUT_DIR}/bin/ffmpeg"
    codesign --force --sign - "${OUT_DIR}/bin/ffprobe"
    ;;
  linux-*)
    strip --strip-all "${OUT_DIR}/bin/ffmpeg" "${OUT_DIR}/bin/ffprobe"
    chmod 0755 "${OUT_DIR}/bin/ffmpeg" "${OUT_DIR}/bin/ffprobe"
    ;;
  win64)
    strip --strip-all "${OUT_DIR}/bin/ffmpeg.exe" "${OUT_DIR}/bin/ffprobe.exe"
    ;;
esac

# Copy exact license text (GPLv2 when --enable-gpl is active, LGPLv2.1 otherwise)
if [ "${INCLUDE_X264}" = "1" ] || [ "${INCLUDE_X265}" = "1" ]; then
  LICENSE_NAME="GPL-2.0-or-later"
  cp -f "${SRC_BUILD}/ffmpeg/COPYING.GPLv2" "${OUT_DIR}/LICENSE.txt"
else
  LICENSE_NAME="LGPL-2.1-or-later"
  cp -f "${SRC_BUILD}/ffmpeg/COPYING.LGPLv2.1" "${OUT_DIR}/LICENSE.txt"
fi

# Compute binary SHA256 hashes
sha256_file() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{print $1}'
  else
    python3 -c "import hashlib, sys; print(hashlib.sha256(open(sys.argv[1],'rb').read()).hexdigest())" "$1"
  fi
}

FFMPEG_SHA256="$(sha256_file "${OUT_DIR}/bin/ffmpeg${EXE_EXT}")"
FFPROBE_SHA256="$(sha256_file "${OUT_DIR}/bin/ffprobe${EXE_EXT}")"
FFMPEG_BYTES="$(wc -c < "${OUT_DIR}/bin/ffmpeg${EXE_EXT}" | tr -d ' ')"
FFPROBE_BYTES="$(wc -c < "${OUT_DIR}/bin/ffprobe${EXE_EXT}" | tr -d ' ')"
BUILD_UTC="$(date -u +%Y-%m-%dT%H:%M:%SZ)"
CONFIGURE_LINE="$(printf '%s ' "${FFMPEG_FULL_FLAGS[@]}")"

cat > "${OUT_DIR}/BUILD_INFO.txt" <<EOF
Forge Lossless Compact FFmpeg Build
===================================

Target Platform : ${TARGET}
Build Timestamp : ${BUILD_UTC}
License         : ${LICENSE_NAME} (strictly WITHOUT --enable-nonfree)
Corresponding Source Release:
  https://github.com/nappies/MydawConfig/releases/tag/${RELEASE_TAG}

Included Binaries:
  bin/ffmpeg${EXE_EXT}
    Size   : ${FFMPEG_BYTES} bytes
    SHA256 : ${FFMPEG_SHA256}
  bin/ffprobe${EXE_EXT}
    Size   : ${FFPROBE_BYTES} bytes
    SHA256 : ${FFPROBE_SHA256}

Upstream Component Versions:
  FFmpeg  : ${FFMPEG_VERSION} (${FFMPEG_URL})
  zlib    : $( [ "${INCLUDE_ZLIB}" = "1" ] && echo "${ZLIB_VERSION} (${ZLIB_URL})" || echo "disabled" )
  x264    : $( [ "${INCLUDE_X264}" = "1" ] && echo "${X264_VERSION} (${X264_URL})" || echo "disabled" )
  libwebp : $( [ "${INCLUDE_WEBP}" = "1" ] && echo "${LIBWEBP_VERSION} (${LIBWEBP_URL})" || echo "disabled" )
  x265    : $( [ "${INCLUDE_X265}" = "1" ] && echo "${X265_VERSION} (${X265_URL})" || echo "disabled" )

FFmpeg ./configure Flags:
  ${CONFIGURE_LINE}
EOF

echo "[build] Done! Binary sizes:"
ls -lh "${OUT_DIR}/bin/ffmpeg${EXE_EXT}" "${OUT_DIR}/bin/ffprobe${EXE_EXT}"
