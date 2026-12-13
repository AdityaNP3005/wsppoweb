"""Build static WebM videos and WebP figures for the WS-PPO project page.

Run locally from the repository root:
    python3 tools/build_assets.py

Reads existing Isaac Sim rollout videos and locked paper figures
from ../UnsObsStage2/. No new simulation rollouts are executed here.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

import cv2

ROOT = Path(__file__).resolve().parents[1]
IMG = ROOT / "static/img"
VID = ROOT / "static/video"
STAGE2 = ROOT.parent / "UnsObsStage2"
PLAY = STAGE2 / "play_outputs"
FIGS_SRC = PLAY / "paper_figures"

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

PAPER = ROOT.parent / "Writing/paper-ws-ppo/figures"
PAPER_FIGS: dict[str, tuple[Path, int]] = {
    "fig_training": (PAPER / "fig_training.pdf", 1050),
    "fig_ablation": (PAPER / "fig_ablation.pdf", 1050),
    "fig_trajectory": (PAPER / "fig_trajectory.pdf", 1050),
}

# Robustness values (mean, sample std over seeds 42/44/46) copied from the paper tables IV-E.
ROBUST = [
    ("(a) Depth noise on RNM", "noise (mm)", ["0", "$\\pm$1", "$\\pm$2", "$\\pm$5", "$\\pm$10"],
     [(98.7, 1.0), (98.6, 0.8), (99.1, 0.9), (99.0, 0.8), (99.5, 0.2)]),
    ("(b) Blinded RNM points", "blinded points (%)", ["0", "5", "15", "25"],
     [(98.7, 1.0), (97.3, 1.4), (93.5, 1.6), (89.1, 2.3)]),
    ("(c) Side and rear posts", "post level", ["nom.", "T1", "T2", "T3", "T4"],
     [(98.7, 1.0), (98.7, 0.8), (98.4, 0.7), (98.8, 0.8), (98.3, 0.2)]),
    ("(d) Front-post shift", "shift toward target (cm)", ["$-3$", "$-2$", "$-1$", "0", "+1", "+2", "+3"],
     [(97.9, 2.7), (98.8, 2.0), (98.6, 1.8), (99.1, 0.6), (95.4, 1.0), (87.8, 1.8), (78.6, 2.3)]),
]


def export_robustness() -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 9.5,
                         "axes.edgecolor": "#52514e", "xtick.color": "#52514e", "ytick.color": "#52514e",
                         "axes.spines.top": False, "axes.spines.right": False})
    fig, axes = plt.subplots(1, 4, figsize=(7.16, 2.0), sharey=True)
    for ax, (title, xlabel, ticks, vals) in zip(axes, ROBUST):
        x = range(len(vals))
        ax.errorbar(x, [v[0] for v in vals], yerr=[v[1] for v in vals], color="#1b7837", marker="o",
                    markersize=3.5, linewidth=1.3, capsize=2)
        ax.set_xticks(list(x), ticks)
        ax.set_title(title, fontsize=9.5)
        ax.set_xlabel(xlabel)
        ax.set_ylim(70, 101)
        ax.grid(axis="y", color="#e6ecf2", linewidth=0.6)
    axes[0].set_ylabel("Collision-free success (%)")
    fig.tight_layout(w_pad=0.6)
    tmp = IMG / "fig_q3_robustness_tmp.png"
    fig.savefig(tmp, dpi=330, facecolor="#ffffff")
    plt.close(fig)
    img = cv2.imread(str(tmp))
    cv2.imwrite(str(IMG / "fig_q3_robustness.webp"), img, [cv2.IMWRITE_WEBP_QUALITY, 90])
    tmp.unlink()
    print(f"  figure fig_q3_robustness.webp ({img.shape[1]}x{img.shape[0]})")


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
    export_robustness()
    print("Done.")


if __name__ == "__main__":
    main()
