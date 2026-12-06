# Zipper demo video (img/zip-demo.mp4)

The looping demo on the zipper project page: a figure with one arm closes his coat with the device. It is a three.js
scene drawn frame by frame in headless Chromium (Playwright), then encoded with ffmpeg.

- `demo.html` – the scene: the figure, the coat, the device (`dev.glb`, `dev.json`) and the timeline (`window.frame(t)`).
  The hand is solved as a simple jointed hand (kept in the scene for the contacts, not drawn); the drawn hand is the
  rigged WebXR generic hand (`../third_party/xr-hand-right.glb`, the same as the lamp page), whose bones are aimed
  at the jointed hand's joints every frame. Colours: `SKIN` (face, neck) and `GLOVE` (the hand), both the lamp glove's.
- `take.json` – the solved and smoothed pose for every frame (24 fps, 23.5 s). `take.js` makes it again (slow), only
  needed if the movement changes.
- `render.js` – draws the frames from `take.json`.
- `export_dev.py` – makes `dev.glb` / `dev.json` from `tools/build_zip.py`.

Make the video (from the repo root):

```
node tools/zip_demo/render.js /tmp/zipframes all
ffmpeg -framerate 24 -i /tmp/zipframes/%04d.png -c:v libx264 -profile:v high -pix_fmt yuv420p -crf 26 -preset slow -movflags +faststart img/zip-demo.mp4
```

The poster (`img/zip-demo-poster.jpg`) is frame 0000 as a JPEG (quality 82). Then bump the `?v=` of both in
projects/zipper.html and en/projects/zipper.html (first 8 characters of the file's sha1).
