"""Build static WebM videos and WebP figures for the WS-PPO project page.

Run locally from the repository root:
    python3 tools/build_assets.py

Reads existing Isaac Sim rollout videos and locked paper figures from
UnsObsStage2/play_outputs/. No new simulation rollouts are executed here.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "static/img"
VID = ROOT / "static/video"
PLAY = ROOT.parent / "UnsObsStage2/play_outputs"
FIGS_SRC = PLAY / "paper_figures"

# Clip definitions: (out_name, run_dir, view_prefix, ep_index_0based, start_off, end_off, target_size, poster_off)
CLIPS = [
    # Bottom mode (Episode 3, seed 42): two tall front posts -> arm arches over them
    ("bottom_wsppo_wide",    "Q1_ws-ppo_2x2_seed42",       "scene_wide",  2, 0, 115, (720, 405), 55),
    ("bottom_wsppo_close",   "Q1_ws-ppo_2x2_seed42",       "scene_close", 2, 0, 115, (720, 405), 55),
    ("bottom_wsppo_wrist",   "Q1_ws-ppo_2x2_seed42",       "camera_det",  2, 0, 115, (480, 480), 45),
    ("bottom_divcrnm_wide",  "Q1_divc-rnm_2x2_seed42",     "scene_wide",  2, 0, 115, (720, 405), 55),
    ("bottom_divcrnm_close", "Q1_divc-rnm_2x2_seed42",     "scene_close", 2, 0, 115, (720, 405), 55),
    ("bottom_divcrnm_wrist", "Q1_divc-rnm_2x2_seed42",     "camera_det",  2, 0, 115, (480, 480), 45),
    # Top mode (Episode 2, seed 42): hanging overhead posts -> arm enters low under them
    ("top_wsppo_wide",       "Q1_ws-ppo_2x2_seed42",       "scene_wide",  1, 0, 115, (720, 405), 55),
    ("top_wsppo_close",      "Q1_ws-ppo_2x2_seed42",       "scene_close", 1, 0, 115, (720, 405), 55),
    ("top_wsppo_wrist",      "Q1_ws-ppo_2x2_seed42",       "camera_det",  1, 0, 115, (480, 480), 45),
    ("top_divcrnm_wide",     "Q1_divc-rnm_2x2_seed42",     "scene_wide",  1, 0, 115, (720, 405), 55),
    ("top_divcrnm_close",    "Q1_divc-rnm_2x2_seed42",     "scene_close", 1, 0, 115, (720, 405), 55),
    ("top_divcrnm_wrist",    "Q1_divc-rnm_2x2_seed42",     "camera_det",  1, 0, 115, (480, 480), 45),
    # Mechanism control: Q2d scalar cost freezes outside the enclosure (same Episode 3)
    ("q2d_scalar_wide",      "Q2d_ws-ppo_scalar_2x2_seed42", "scene_wide", 2, 0, 115, (720, 405), 60),
]

PAPER_FIGS = {
    "fig_q2b_lambda_cost": (FIGS_SRC / "fig_q2b_lambda_cost.pdf", 1800),
    "fig_q3_robustness":   (FIGS_SRC / "fig_q3_robustness.pdf",   2400),
    "fig_q3_trajectory":   (FIGS_SRC / "fig_q3_trajectory.pdf",   1800),
}


def find_mp4(run_dir: str, prefix: str) -> Path:
    matches = sorted((PLAY / run_dir / "play").glob(f"{prefix}_*.mp4"))
    if not matches:
        raise FileNotFoundError(f"No {prefix}_*.mp4 in {PLAY / run_dir / 'play'}")
    return matches[0]


def export_clip(name: str, run_dir: str, prefix: str, ep: int, s0: int, s1: int, size: tuple[int, int], poster_idx: int) -> None:
    src = find_mp4(run_dir, prefix)
    cap = cv2.VideoCapture(str(src))
    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    base = ep * 210
    frames = []
    cap.set(cv2.CAP_PROP_POS_FRAMES, base + s0)
    for _ in range(s1 - s0):
        ok, fr = cap.read()
        if not ok:
            break
        frames.append(cv2.resize(fr, size, interpolation=cv2.INTER_AREA))
    cap.release()
    assert frames, f"No frames read for {name}"
    # Hold the final frame briefly (0.8 s) so viewers can inspect the final alignment
    hold = [frames[-1]] * int(round(0.8 * fps))
    all_frames = frames + hold
    out_vid = VID / f"{name}.webm"
    writer = cv2.VideoWriter(str(out_vid), cv2.VideoWriter_fourcc(*"VP90"), fps, size)
    assert writer.isOpened(), f"Could not open VP9 writer for {out_vid}"
    for fr in all_frames:
        writer.write(fr)
    writer.release()
    poster = frames[min(poster_idx, len(frames) - 1)]
    cv2.imwrite(str(IMG / f"{name}_poster.webp"), poster, [cv2.IMWRITE_WEBP_QUALITY, 84])
    kb = out_vid.stat().st_size / 1024
    print(f"  video {name}.webm ({len(all_frames)} frames, {kb:.0f} KB)")


def export_rnm_sample() -> None:
    """Clean raw eye-in-hand camera frame (Episode 3, t=28) showing front posts + target cylinder."""
    src = find_mp4("Q1_ws-ppo_2x2_seed42", "camera")
    cap = cv2.VideoCapture(str(src))
    cap.set(cv2.CAP_PROP_POS_FRAMES, 2 * 210 + 28)
    ok, fr = cap.read()
    cap.release()
    assert ok, "Failed to read RNM sample frame"
    cv2.imwrite(str(IMG / "rnm_wrist_sample.webp"), fr, [cv2.IMWRITE_WEBP_QUALITY, 90])
    print("  image rnm_wrist_sample.webp")


def export_figures() -> None:
    for name, (pdf_path, width) in PAPER_FIGS.items():
        tmp_png = IMG / f"{name}_tmp.png"
        subprocess.run(
            ["pdftocairo", "-png", "-singlefile", "-scale-to-x", str(width), "-scale-to-y", "-1",
             str(pdf_path), str(tmp_png.with_suffix(""))],
            check=True,
        )
        img = cv2.imread(str(tmp_png))
        assert img is not None, tmp_png
        cv2.imwrite(str(IMG / f"{name}.webp"), img, [cv2.IMWRITE_WEBP_QUALITY, 90])
        tmp_png.unlink()
        h, w = img.shape[:2]
        print(f"  figure {name}.webp ({w}x{h})")


def main() -> None:
    IMG.mkdir(parents=True, exist_ok=True)
    VID.mkdir(parents=True, exist_ok=True)
    for clip in CLIPS:
        export_clip(*clip)
    export_rnm_sample()
    export_figures()
    print("Done.")


if __name__ == "__main__":
    main()
