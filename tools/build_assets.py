"""Build static WebM videos and WebP figures for the WS-PPO project page.

Run locally from the repository root:
    python3 tools/build_assets.py

Reads existing Isaac Sim rollout videos, training logs, and locked paper figures
from ../UnsObsStage2/. No new simulation rollouts are executed here.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import cv2
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "static/img"
VID = ROOT / "static/video"
STAGE2 = ROOT.parent / "UnsObsStage2"
PLAY = STAGE2 / "play_outputs"
LOGS = STAGE2 / "logs"
FIGS_SRC = PLAY / "paper_figures"
SEEDS = (42, 44, 46)

# Clip definitions: (out_name, run_dir, view_prefix, ep_index_0based, start_off, end_off, target_size, poster_off)
CLIPS = [
    # Bottom mode (Episode 3, seed 42): two tall front posts -> arm arches over them
    ("bottom_wsppo_wide",  "Q1_ws-ppo_2x2_seed42", "scene_wide",  2, 0, 115, (720, 405), 55),
    ("bottom_wsppo_close", "Q1_ws-ppo_2x2_seed42", "scene_close", 2, 0, 115, (720, 405), 55),
    ("bottom_wsppo_wrist", "Q1_ws-ppo_2x2_seed42", "camera_det",  2, 0, 115, (480, 480), 45),
    # Top mode (Episode 2, seed 42): hanging overhead posts -> arm enters low under them
    ("top_wsppo_wide",     "Q1_ws-ppo_2x2_seed42", "scene_wide",  1, 0, 115, (720, 405), 55),
    ("top_wsppo_close",    "Q1_ws-ppo_2x2_seed42", "scene_close", 1, 0, 115, (720, 405), 55),
    ("top_wsppo_wrist",    "Q1_ws-ppo_2x2_seed42", "camera_det",  1, 0, 115, (480, 480), 45),
    # Mechanism control: scalar collision cost stalls outside the enclosure (same Episode 3)
    ("q2d_scalar_wide",    "Q2d_ws-ppo_scalar_2x2_seed42", "scene_wide", 2, 0, 115, (720, 405), 60),
]

PAPER_FIGS = {
    "fig_q3_robustness": (FIGS_SRC / "fig_q3_robustness.pdf", 2400),
    "fig_q3_trajectory": (FIGS_SRC / "fig_q3_trajectory.pdf", 1800),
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
    print(f"  video {name}.webm ({len(all_frames)} frames, {out_vid.stat().st_size / 1024:.0f} KB)")


def export_rnm_sample() -> None:
    src = find_mp4("Q1_ws-ppo_2x2_seed42", "camera")
    cap = cv2.VideoCapture(str(src))
    cap.set(cv2.CAP_PROP_POS_FRAMES, 2 * 210 + 28)
    ok, fr = cap.read()
    cap.release()
    assert ok, "Failed to read RNM sample frame"
    cv2.imwrite(str(IMG / "rnm_wrist_sample.webp"), fr, [cv2.IMWRITE_WEBP_QUALITY, 90])
    print("  image rnm_wrist_sample.webp")


def parse_train_log(path: Path):
    steps, lam, cost, last = [], [], [], None
    for line in path.read_text().splitlines():
        if m := re.search(r"\|\s+total_timesteps\s+\|\s+(\d+)", line):
            last = int(m.group(1))
        elif m := re.search(r"\|\s+lagrangian\s+\|\s+([-\d.e+]+)", line):
            steps.append(last)
            lam.append(float(m.group(1)))
        elif m := re.search(r"\|\s+ep_cost\s+\|\s+([-\d.e+]+)", line):
            cost.append(float(m.group(1)))
    assert len(steps) == len(lam) == len(cost) > 100, path
    return np.array(steps) / 1e6, np.array(lam), np.array(cost)


def export_lambda_comparison() -> None:
    """Direct 3-seed comparison of WS-PPO (clipped SGD) vs. SafePO default Adam."""
    plt.rcParams.update({
        "font.size": 10,
        "axes.labelsize": 10,
        "xtick.labelsize": 9,
        "ytick.labelsize": 9,
        "legend.fontsize": 9.5,
        "axes.edgecolor": "#566373",
        "axes.labelcolor": "#161c24",
        "xtick.color": "#566373",
        "ytick.color": "#566373",
        "axes.spines.top": False,
        "axes.spines.right": False,
        "lines.linewidth": 2.0,
    })

    series = [
        ("WS-PPO (clipped SGD)", "#0f5e9c", "Q1_ws-ppo_2x2_seed{s}.log"),
        ("SafePO default Adam", "#d9531e", "Q2a_ws-ppo_adam_2x2_seed{s}.log"),
    ]

    fig, (ax_lam, ax_cost) = plt.subplots(2, 1, figsize=(5.2, 4.7), sharex=True)
    win = 10
    kernel = np.ones(win) / win

    for label, color, pat in series:
        xs, lams, costs_s = [], [], []
        for s in SEEDS:
            x, lam, cost = parse_train_log(LOGS / pat.format(s=s))
            xs.append(x)
            lams.append(lam)
            costs_s.append(np.maximum(np.convolve(cost, kernel, mode="valid"), 1e-2))
        x_ref = xs[0]
        lam_arr = np.vstack(lams)
        cost_arr = np.vstack(costs_s)

        ax_lam.plot(x_ref, lam_arr.mean(0), color=color, label=label)
        ax_lam.fill_between(x_ref, lam_arr.min(0), lam_arr.max(0), color=color, alpha=0.16, linewidth=0)

        ax_cost.plot(x_ref[win - 1:], cost_arr.mean(0), color=color)
        ax_cost.fill_between(x_ref[win - 1:], cost_arr.min(0), cost_arr.max(0), color=color, alpha=0.16, linewidth=0)

    # End value annotations (well clear of curves)
    ax_lam.text(5.05, 3.91, "3.91", color="#0f5e9c", fontsize=9, fontweight="bold", va="center", ha="left")
    ax_lam.text(5.05, 1.41, "1.41", color="#d9531e", fontsize=9, fontweight="bold", va="center", ha="left")

    ax_lam.set_ylabel("Lagrange multiplier λ")
    ax_lam.set_ylim(0, 4.35)
    ax_lam.set_xlim(0, 5.45)
    ax_lam.grid(axis="y", color="#e6ecf2", linewidth=0.8)

    ax_cost.axhline(0.1, color="#566373", linestyle="--", linewidth=1.1)
    ax_cost.text(0.12, 0.125, "cost limit d = 0.1", color="#566373", fontsize=8.8, va="bottom", ha="left")
    ax_cost.set_ylabel("Episode collision cost")
    ax_cost.set_yscale("log")
    ax_cost.set_ylim(0.07, 110)
    ax_cost.set_xlabel("Environment steps (M)")
    ax_cost.grid(axis="y", color="#e6ecf2", linewidth=0.8)

    handles, labels = ax_lam.get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.995))
    fig.tight_layout(rect=(0, 0, 1, 0.92))

    tmp_png = IMG / "fig_lambda_compare_tmp.png"
    fig.savefig(tmp_png, dpi=300, facecolor="#ffffff")
    plt.close(fig)
    img = cv2.imread(str(tmp_png))
    cv2.imwrite(str(IMG / "fig_lambda_compare.webp"), img, [cv2.IMWRITE_WEBP_QUALITY, 92])
    tmp_png.unlink()
    h, w = img.shape[:2]
    print(f"  figure fig_lambda_compare.webp ({w}x{h})")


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
    export_lambda_comparison()
    export_figures()
    print("Done.")


if __name__ == "__main__":
    main()
