#!/usr/bin/env bash
# Single source of truth for Forge Lossless FFmpeg ./configure flags.
# Sourced by build_ffmpeg.sh and local configure validation tests.
#
# Environment toggles (default values):
#   INCLUDE_X264=1   (GPLv2+ H.264 encoder for Video Smart Cut & proxy)
#   INCLUDE_X265=0   (Optional GPLv2+ HEVC encoder; adds ~4-6 MB zipped + C++ runtime)
#   INCLUDE_WEBP=1   (BSD-3-Clause WebP encoder for frame capture)
#   INCLUDE_ZLIB=1   (zlib license; required for PNG & compressed MOV/MKV)

set -euo pipefail

INCLUDE_X264="${INCLUDE_X264:-1}"
INCLUDE_X265="${INCLUDE_X265:-0}"
INCLUDE_WEBP="${INCLUDE_WEBP:-1}"
INCLUDE_ZLIB="${INCLUDE_ZLIB:-1}"

build_ffmpeg_configure_flags() {
  FFMPEG_CONFIGURE_FLAGS=(
    --disable-everything
    --disable-autodetect
    --disable-doc
    --disable-htmlpages
    --disable-manpages
    --disable-podpages
    --disable-txtpages
    --disable-ffplay
    --disable-network
    --disable-debug
    --disable-shared
    --enable-static
    --enable-small
    --enable-ffmpeg
    --enable-ffprobe
    --enable-avdevice
    --enable-avcodec
    --enable-avformat
    --enable-avfilter
    --enable-swresample
    --enable-swscale

    # Protocols (file + pipe + fd for stdin concat -protocol_whitelist file,pipe,fd)
    --enable-protocol=file,pipe,fd

    # Input devices (lavfi for nullsrc health check and anullsrc)
    --enable-indev=lavfi

    # Demuxers
    # Note: mov handles mov/mp4/m4a/ipod/3gp/3g2/f4v/ismv; matroska handles mkv/webm; ogg handles ogg/opus/oga/ogv
    --enable-demuxer=mp3,ogg,flac,aac,wav,aiff,ac3,eac3,dts
    --enable-demuxer=mov,matroska,mpegts,flv,avi
    --enable-demuxer=concat,ffmetadata,data,image2,image2pipe,srt,webvtt,ass
    --enable-demuxer=h264,hevc,mjpeg,image_png_pipe,image_jpeg_pipe,image_webp_pipe

    # Muxers
    # Note: adts is raw AAC muxer; tgp/tg2 are 3gp/3g2; matroska_audio is mka
    --enable-muxer=mp3,ogg,oga,ogv,opus,flac,adts,wav,aiff,ac3,eac3
    --enable-muxer=mov,mp4,ipod,tgp,tg2,f4v,ismv,matroska,matroska_audio,webm,mpegts,flv,avi
    --enable-muxer=ffmetadata,null,data,image2,image2pipe,webp,srt,webvtt,ass
    --enable-muxer=h264,hevc,mjpeg

    # Decoders
    # Audio
    --enable-decoder=mp3,mp3float,opus,vorbis,flac,aac,aac_latm,alac,ac3,eac3,dca
    --enable-decoder=pcm_*
    --enable-decoder=adpcm_*
    # Video (wrapped_avframe & rawvideo required by lavfi nullsrc/anullsrc)
    --enable-decoder=h264,hevc,vp8,vp9,av1,mpeg4,mpeg2video,mjpeg,png,webp,prores,dnxhd,wrapped_avframe,rawvideo
    # Subtitles (movtext is FFmpeg's configure name for mov_text)
    --enable-decoder=subrip,srt,webvtt,movtext,ass,ssa,text

    # Encoders
    # Audio (flac for lossless -frame_size 4608; pcm_s16le required by -f null audio; pcm_s32le for pcm_dvd)
    --enable-encoder=flac,aac,pcm_s16le,pcm_s24le,pcm_s32le,pcm_f32le
    # Video (wrapped_avframe required by -f null video)
    --enable-encoder=mjpeg,png,mpeg4,wrapped_avframe
    # Subtitles
    --enable-encoder=srt,subrip,webvtt,movtext,ass,ssa,text

    # Parsers
    --enable-parser=aac,aac_latm,ac3,av1,dca,flac,h264,hevc,mjpeg,mpeg4video,mpegaudio,mpegvideo,opus,png,vorbis,vp8,vp9,webp

    # Bitstream filters
    # Includes h264_metadata & hevc_metadata used by lossless_engine lossless crop/SAR/AUD insert
    --enable-bsf=noise,aac_adtstoasc,h264_mp4toannexb,hevc_mp4toannexb,h264_metadata,hevc_metadata
    --enable-bsf=extract_extradata,dump_extradata,remove_extradata,setts,vp9_superframe,vp9_superframe_split,null

    # Filters
    --enable-filter=nullsrc,anullsrc,null,anull,silencedetect,blackdetect,select,metadata
    --enable-filter=scale,format,aformat,aresample,channelmap,pan,crop,setsar,transpose,hflip,vflip,fps,setpts,asetpts
    --enable-filter=copy,acopy,trim,atrim
  )

  if [ "$INCLUDE_ZLIB" = "1" ]; then
    FFMPEG_CONFIGURE_FLAGS+=(--enable-zlib)
  fi

  if [ "$INCLUDE_WEBP" = "1" ]; then
    FFMPEG_CONFIGURE_FLAGS+=(--enable-libwebp --enable-encoder=libwebp)
  fi

  if [ "$INCLUDE_X264" = "1" ] || [ "$INCLUDE_X265" = "1" ]; then
    FFMPEG_CONFIGURE_FLAGS+=(--enable-gpl)
  fi

  if [ "$INCLUDE_X264" = "1" ]; then
    FFMPEG_CONFIGURE_FLAGS+=(--enable-libx264 --enable-encoder=libx264)
  fi

  if [ "$INCLUDE_X265" = "1" ]; then
    FFMPEG_CONFIGURE_FLAGS+=(--enable-libx265 --enable-encoder=libx265)
  fi

  # Hard safety guard: strictly forbid --enable-nonfree
  for flag in "${FFMPEG_CONFIGURE_FLAGS[@]}"; do
    if [[ "$flag" == *nonfree* ]]; then
      echo "FATAL: --enable-nonfree is strictly forbidden!" >&2
      exit 1
    fi
  done
}
