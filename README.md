# WS-PPO project page

Static project page for the paper:

> **WS-PPO: Safe RL for Millimeter Arm Positioning with an Eye-in-Hand Depth Camera**
> Aditya Nugraha Putra, Van-Linh Nguyen. National Chung Cheng University.

The site is plain HTML, CSS, and vanilla JavaScript with no build step and no bundler.

## Layout

```text
index.html               page markup, interactive RNM visualizer, SVG pipeline & tables
style.css                responsive layout and visual system
app.js                   synchronized video theatre, mode switcher, RNM slider, BibTeX copy
vercel.json              static deployment config and asset cache headers
static/img/              paper figures, video posters, and eye-in-hand frame (WebP)
static/video/            synchronized Isaac Sim rollout clips (VP9 WebM)
tools/build_assets.py    regenerates static/ from local UnsObsStage2 outputs
tools/verify_visual.mjs  headless Chrome visual and overflow check (no local server port)
```

## Vercel deployment

Deploy directly from this repository on Vercel:

| Setting | Value |
|---|---|
| Framework preset | Other |
| Build command | *(none)* |
| Output directory | `.` |

## Rebuilding assets locally

```bash
python3 tools/build_assets.py
```

Requires `pdftocairo` and Python with OpenCV (`cv2`) supporting VP9 WebM encoding. Reads the Isaac Sim rollout videos from `../UnsObsStage2/play_outputs/` and the training, ablation, and trajectory figures from `../Writing/paper-ws-ppo/figures/`.
