#!/bin/sh
# Post-render verification: decode integrity, stream stats, loudness, QA frames.
set -e
DIR=/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/flagship-showdown-render
MP4="$DIR/flagship-showdown-final.mp4"

echo "=== ffprobe streams ==="
ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,width,height,r_frame_rate,avg_frame_rate,nb_frames,pix_fmt -of default=noprint_wrappers=1 "$MP4"
ffprobe -v error -select_streams a:0 -show_entries stream=codec_name,sample_rate,channels,bit_rate -of default=noprint_wrappers=1 "$MP4"

echo "=== ffprobe format ==="
ffprobe -v error -show_entries format=duration,size,bit_rate,format_name -of default=noprint_wrappers=1 "$MP4"

echo "=== full decode check (silent means clean) ==="
ffmpeg -v error -xerror -i "$MP4" -f null - 2>&1 | head -20
echo "decode_exit=$?"

echo "=== loudness ==="
ffmpeg -hide_banner -nostats -i "$MP4" -filter_complex ebur128=peak=true -f null - 2>&1 | grep -E 'Integrated loudness|Loudness range|True peak' | tail -5 || true

echo "=== QA frames from the encoded MP4 ==="
for T in 0 8 20 28 38 47; do
  ffmpeg -y -v error -ss "$T" -i "$MP4" -frames:v 1 "$DIR/finalframe_$(printf '%04d' "$T").png"
  echo "extracted t=$T"
done
ls -l "$DIR"/finalframe_*.png
