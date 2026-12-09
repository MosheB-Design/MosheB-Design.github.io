#!/bin/bash
# zipdemo.sh [workdir]: the zipper clip from the site's demo video (img/zip-demo.mp4, the one with the person) instead of
# the 3D loop: same 1080x1350 frame (title above, name below), the 16:9 video whole in the middle.
cd "$(dirname "$0")"; W=${1:-/tmp/social}; mkdir -p $W
python3 -c "
import json; j=json.load(open('jobs.json'))['zipper']; j.update(seconds=0.04, hide=j['hide']+', .m3d')
json.dump(j, open('$W/zipbg.json','w'), ensure_ascii=False)"
node rec.js $W/zipbg.json $W/zipbg-frames >/dev/null && \
ffmpeg -y -loglevel error -loop 1 -i $W/zipbg-frames/f0000.png -i ../../img/zip-demo.mp4 \
  -filter_complex "[1:v]scale=1080:608:flags=lanczos,fps=30[v];[0:v][v]overlay=0:414:shortest=1,format=yuv420p" \
  -c:v libx264 -crf 18 -preset slow -movflags +faststart $W/zipper.mp4 && echo $W/zipper.mp4
