#!/bin/sh
# QC for the v2 delivery MP4.
set -e
P=/data/user/0/ai.antigem/files/home/projects/copy_guru_ai/flagship-showdown-v2
M=$P/out/flagship-showdown-v2.mp4
echo "=== ffprobe ==="
ffprobe -v error -show_entries format=duration,size,bit_rate \
  -show_entries stream=codec_name,codec_type,width,height,r_frame_rate,nb_frames,bit_rate \
  -of default=nw=1 "$M"
echo "=== full decode ==="
ffmpeg -v error -xerror -i "$M" -f null -
echo "decode_exit=$?"
echo "=== loudness ==="
ffmpeg -hide_banner -nostats -i "$M" -filter_complex ebur128=peak=true -f null - 2>&1 \
  | grep -E 'Integrated loudness:|I:|LUFS|True peak|Peak:' | tail -8 || true
echo "=== frames ==="
rm -f "$P"/qc/final_*.png
for t in 1.5 6.5 11.5 18.5 24.0 29.0 42.5 46.0; do
  ffmpeg -v error -y -ss "$t" -i "$M" -frames:v 1 "$P/qc/final_$t.png"
done
python3 - "$P" <<'EOF'
import sys, glob, os
from PIL import Image, ImageDraw
p=sys.argv[1]
fs=sorted(glob.glob(p+'/qc/final_*.png'))
cw,ch=270,480; cols=4; rows=(len(fs)+cols-1)//cols
s=Image.new('RGB',(cols*cw,rows*(ch+24)),(16,16,20)); d=ImageDraw.Draw(s)
for i,f in enumerate(fs):
    im=Image.open(f).convert('RGB'); im.thumbnail((cw-8,ch-8))
    s.paste(im,(i%cols*cw+(cw-im.width)//2,(i//cols)*(ch+24)+4))
    d.text((i%cols*cw+6,(i//cols)*(ch+24)+ch+3),os.path.basename(f)[6:-4],fill=(200,210,220))
s.save(p+'/qc/final_contact.jpg',quality=90)
print('contact:',s.size,'frames:',len(fs))
EOF
