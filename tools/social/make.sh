#!/bin/bash
# make.sh <name> [workdir]: one clip from jobs.json -> <workdir>/<name>.mp4 (1080x1350, H.264, LinkedIn-ready)
cd "$(dirname "$0")"; N=$1; W=${2:-/tmp/social}; mkdir -p $W
python3 -c "import json,sys; json.dump(json.load(open('jobs.json'))['$N'], open('$W/$N.json','w'), ensure_ascii=False)"
node rec.js $W/$N.json $W/$N-frames && \
ffmpeg -y -loglevel error -framerate 30 -i $W/$N-frames/f%04d.png -c:v libx264 -pix_fmt yuv420p -crf 18 -preset slow -movflags +faststart $W/$N.mp4 && echo "$W/$N.mp4"
