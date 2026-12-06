(() => {
  /* ── Synchronized Hero Rollout Theatre ── */
  const MODES = {
    bottom: {
      caption:
        "Bottom mode (Episode 3, seed 42): two tall front posts (40–45 cm) stand behind the enclosure opening. WS-PPO arches cleanly over both posts to align with the orange cylinder (0 hits). With the same RNM observation but no Lagrangian safety constraint, DivC-PPO reaches the target but clips an obstacle (1 hit).",
      left: {
        name: "WS-PPO (ours)",
        tag: "0 hits (98.7% CF)",
        tagClass: "tag-safe",
        src: "static/video/bottom_wsppo_close.webm",
        poster: "static/img/bottom_wsppo_close_poster.webp",
        foot: "Clears the front posts and holds inside the 1 mm target box.",
      },
      mid: {
        name: "DivC-PPO (no safety)",
        tag: "1 hit (89.6% CF)",
        tagClass: "tag-warn",
        src: "static/video/bottom_divcrnm_close.webm",
        poster: "static/img/bottom_divcrnm_close_poster.webp",
        foot: "Same 2×2 RNM observation and fixed contact penalty (−30), without Lagrangian control.",
      },
      wrist: {
        name: "Eye-in-hand view",
        tag: "YOLO11n",
        tagClass: "tag-neutral",
        src: "static/video/bottom_wsppo_wrist.webm",
        poster: "static/img/bottom_wsppo_wrist_poster.webp",
        foot: "640×640 RGB with depth-rendered gripper exclusion mask.",
      },
      wide: {
        name: "Full workspace view (WS-PPO, bottom mode)",
        tag: "High approach",
        tagClass: "tag-safe",
        src: "static/video/bottom_wsppo_wide.webm",
        poster: "static/img/bottom_wsppo_wide_poster.webp",
        foot: "Arm starts outside the enclosure and passes above the front posts.",
      },
    },
    top: {
      caption:
        "Top mode (Episode 2, seed 42): front posts are removed and hanging overhead posts block a high approach. Both policies share the same 2×2 RNM observation; WS-PPO enters low beneath the overhead posts (100.0% collision-free in top mode), while DivC-PPO without a safety constraint reaches 96.0% in top mode.",
      left: {
        name: "WS-PPO (ours)",
        tag: "100.0% CF (top mode)",
        tagClass: "tag-safe",
        src: "static/video/top_wsppo_close.webm",
        poster: "static/img/top_wsppo_close_poster.webp",
        foot: "Enters low beneath the overhead posts and aligns to the target.",
      },
      mid: {
        name: "DivC-PPO (no safety)",
        tag: "96.0% CF (top mode)",
        tagClass: "tag-warn",
        src: "static/video/top_divcrnm_close.webm",
        poster: "static/img/top_divcrnm_close_poster.webp",
        foot: "Same 2×2 RNM observation and fixed contact penalty (−30), without Lagrangian control.",
      },
      wrist: {
        name: "Eye-in-hand view",
        tag: "Clear front",
        tagClass: "tag-neutral",
        src: "static/video/top_wsppo_wrist.webm",
        poster: "static/img/top_wsppo_wrist_poster.webp",
        foot: "Clear lower foreground signals top mode to the policy.",
      },
      wide: {
        name: "Full workspace view (WS-PPO, top mode)",
        tag: "Low approach",
        tagClass: "tag-safe",
        src: "static/video/top_wsppo_wide.webm",
        poster: "static/img/top_wsppo_wide_poster.webp",
        foot: "Hanging overhead posts remain visible above the arm throughout entry.",
      },
    },
  };

  const vLeft = document.getElementById("vid-left");
  const vMid = document.getElementById("vid-mid");
  const vWrist = document.getElementById("vid-wrist");
  const vWide = document.getElementById("vid-wide");
  const syncVids = [vLeft, vMid, vWrist, vWide];

  const scrub = document.getElementById("timeline-scrub");
  const timeNow = document.getElementById("time-now");
  const timeMax = document.getElementById("time-max");
  const playBtn = document.getElementById("btn-play");
  const replayBtn = document.getElementById("btn-replay");
  const speedBtns = document.querySelectorAll("[data-speed]");
  const modeBtns = document.querySelectorAll("[data-mode]");

  let rate = 1.0;
  let playing = false;
  let rafId = null;

  function applyPanel(prefix, info) {
    const vid = document.getElementById(`vid-${prefix}`);
    const nameEl = document.getElementById(`name-${prefix}`);
    const tagEl = document.getElementById(`tag-${prefix}`);
    const footEl = document.getElementById(`foot-${prefix}`);
    if (nameEl) nameEl.textContent = info.name;
    if (tagEl) {
      tagEl.textContent = info.tag;
      tagEl.className = `panel-tag ${info.tagClass}`;
    }
    if (footEl) footEl.textContent = info.foot;
    if (vid) {
      vid.pause();
      vid.poster = info.poster;
      vid.src = info.src;
      vid.playbackRate = rate;
      vid.load();
    }
  }

  function updateClock() {
    const dur = Number.isFinite(vLeft.duration) && vLeft.duration > 0 ? vLeft.duration : 4.63;
    const cur = vLeft.currentTime || 0;
    timeNow.textContent = `${cur.toFixed(2)} s`;
    timeMax.textContent = `${dur.toFixed(2)} s`;
    scrub.value = String(Math.min(1000, Math.round((cur / dur) * 1000)));
  }

  function tick() {
    const t = vLeft.currentTime;
    for (let i = 1; i < syncVids.length; i++) {
      if (Math.abs(syncVids[i].currentTime - t) > 0.08) {
        syncVids[i].currentTime = t;
      }
    }
    updateClock();
    if (playing && !vLeft.paused) {
      rafId = requestAnimationFrame(tick);
    }
  }

  function playAll(reset = false) {
    playing = true;
    playBtn.textContent = "Pause";
    for (const v of syncVids) {
      if (reset) v.currentTime = 0;
      v.playbackRate = rate;
    }
    Promise.all(syncVids.map((v) => v.play().catch(() => {}))).then(() => {
      cancelAnimationFrame(rafId);
      rafId = requestAnimationFrame(tick);
    });
  }

  function pauseAll() {
    playing = false;
    playBtn.textContent = "Play";
    cancelAnimationFrame(rafId);
    syncVids.forEach((v) => v.pause());
  }

  function setMode(key) {
    const m = MODES[key];
    if (!m) return;
    modeBtns.forEach((b) => {
      const active = b.dataset.mode === key;
      b.classList.toggle("is-active", active);
      b.setAttribute("aria-pressed", String(active));
    });
    document.getElementById("theatre-caption").textContent = m.caption;
    applyPanel("left", m.left);
    applyPanel("mid", m.mid);
    applyPanel("wrist", m.wrist);
    applyPanel("wide", m.wide);
    updateClock();
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
      playAll(true);
    }
  }

  vLeft.addEventListener("loadedmetadata", updateClock);
  vLeft.addEventListener("ended", () => {
    if (!playing) return;
    setTimeout(() => {
      if (playing) playAll(true);
    }, 900);
  });

  modeBtns.forEach((b) => b.addEventListener("click", () => setMode(b.dataset.mode)));
  playBtn.addEventListener("click", () => (playing ? pauseAll() : playAll(false)));
  replayBtn.addEventListener("click", () => playAll(true));

  speedBtns.forEach((b) => {
    b.addEventListener("click", () => {
      rate = Number(b.dataset.speed);
      speedBtns.forEach((x) => x.classList.toggle("is-active", x === b));
      syncVids.forEach((v) => (v.playbackRate = rate));
    });
  });

  scrub.addEventListener("input", () => {
    const dur = Number.isFinite(vLeft.duration) && vLeft.duration > 0 ? vLeft.duration : 4.63;
    const t = (Number(scrub.value) / 1000) * dur;
    syncVids.forEach((v) => (v.currentTime = t));
    updateClock();
  });

  // Start playback when theatre enters viewport
  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduceMotion && "IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          playAll(true);
          io.disconnect();
        }
      },
      { threshold: 0.2 }
    );
    io.observe(document.getElementById("theatre"));
  }

  // Auto-play mechanism comparison videos only while visible
  const mechVids = document.querySelectorAll("video.auto-vis");
  if (!reduceMotion && "IntersectionObserver" in window) {
    const vio = new IntersectionObserver(
      (entries) => {
        entries.forEach((e) => {
          if (e.isIntersecting) e.target.play().catch(() => {});
          else e.target.pause();
        });
      },
      { threshold: 0.25 }
    );
    mechVids.forEach((v) => vio.observe(v));
  }

  /* ── Interactive 2x2 Region Nearness Map (RNM) Explorer ── */
  const dReach = 0.21; // fingertip reach from gripper base (m)
  const lScale = 0.20; // exponential decay scale (m)
  const rnmSliders = [
    document.getElementById("rnm-d0"),
    document.getElementById("rnm-d1"),
    document.getElementById("rnm-d2"),
    document.getElementById("rnm-d3"),
  ];

  function closeness(distMeters) {
    return Math.exp(-Math.max(0, distMeters - dReach) / lScale);
  }

  function updateRNM() {
    rnmSliders.forEach((slider, idx) => {
      if (!slider) return;
      const cm = Number(slider.value);
      const q = closeness(cm / 100);
      const out = document.getElementById(`rnm-out-${idx}`);
      const cell = document.getElementById(`rnm-cell-${idx}`);
      const cellVal = document.getElementById(`rnm-val-${idx}`);
      const vecVal = document.getElementById(`rnm-vec-${idx}`);
      if (out) out.textContent = `${cm} cm, q = ${q.toFixed(2)}`;
      if (cellVal) cellVal.textContent = q.toFixed(2);
      if (vecVal) vecVal.textContent = q.toFixed(2);
      if (cell) {
        // Interpolate tint: low nearness = cool cobalt translucent, high nearness = safety orange alert
        const alpha = (0.14 + 0.42 * q).toFixed(2);
        cell.style.backgroundColor =
          q >= 0.65
            ? `rgba(217, 83, 30, ${alpha})`
            : `rgba(15, 94, 156, ${alpha})`;
      }
    });
  }

  rnmSliders.forEach((s) => s && s.addEventListener("input", updateRNM));
  updateRNM();

  /* ── Copy BibTeX ── */
  const copyBtn = document.getElementById("copy-bib");
  if (copyBtn) {
    copyBtn.addEventListener("click", async () => {
      const txt = document.getElementById("bib-code").textContent;
      try {
        await navigator.clipboard.writeText(txt);
        copyBtn.textContent = "Copied";
      } catch {
        copyBtn.textContent = "Select text";
      }
      setTimeout(() => {
        copyBtn.textContent = "Copy BibTeX";
      }, 1800);
    });
  }
})();
