(() => {
  /* ── Synchronized 3-View Hero Rollout Theatre (Wide | Close-up | Eye-in-hand) ── */
  const MODES = {
    bottom: {
      caption:
        "Bottom mode (Episode 3, seed 42): two tall front posts (40–45 cm) stand behind the enclosure opening. All three synchronized views show WS-PPO clearing both posts with 0 hits and holding inside the 1 mm target box.",
      title: "WS-PPO (ours)",
      sub: "Clears the tall front posts and holds inside the 1 mm target box.",
      tag: "0 hits (98.7% CF overall)",
      wide: "bottom_wsppo_wide",
      close: "bottom_wsppo_close",
      wrist: "bottom_wsppo_wrist",
    },
    top: {
      caption:
        "Top mode (Episode 2, seed 42): front posts are removed and hanging overhead posts block a high approach. All three synchronized views show WS-PPO entering low beneath the overhead posts and aligning to the target with 0 hits.",
      title: "WS-PPO (ours)",
      sub: "Enters low beneath the hanging overhead posts and aligns to the target.",
      tag: "100.0% CF (top mode)",
      wide: "top_wsppo_wide",
      close: "top_wsppo_close",
      wrist: "top_wsppo_wrist",
    },
  };

  const vids = {
    wsWide: document.getElementById("vid-ws-wide"),
    wsClose: document.getElementById("vid-ws-close"),
    wsWrist: document.getElementById("vid-ws-wrist"),
  };
  const syncVids = Object.values(vids);
  const lead = vids.wsClose;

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

  function loadClip(vid, stem) {
    vid.pause();
    vid.poster = `static/img/${stem}_poster.webp`;
    vid.src = `static/video/${stem}.webm`;
    vid.playbackRate = rate;
    vid.load();
  }

  function updateClock() {
    const dur = Number.isFinite(lead.duration) && lead.duration > 0 ? lead.duration : 4.63;
    const cur = lead.currentTime || 0;
    timeNow.textContent = `${cur.toFixed(2)} s`;
    timeMax.textContent = `${dur.toFixed(2)} s`;
    scrub.value = String(Math.min(1000, Math.round((cur / dur) * 1000)));
  }

  function tick() {
    const t = lead.currentTime;
    for (const v of syncVids) {
      if (v !== lead && Math.abs(v.currentTime - t) > 0.08) {
        v.currentTime = t;
      }
    }
    updateClock();
    if (playing && !lead.paused) {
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
    document.getElementById("top-title").textContent = m.title;
    document.getElementById("top-sub").textContent = m.sub;
    document.getElementById("top-tag").textContent = m.tag;

    loadClip(vids.wsWide, m.wide);
    loadClip(vids.wsClose, m.close);
    loadClip(vids.wsWrist, m.wrist);
    updateClock();
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
      playAll(true);
    }
  }

  lead.addEventListener("loadedmetadata", updateClock);
  lead.addEventListener("ended", () => {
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
    const dur = Number.isFinite(lead.duration) && lead.duration > 0 ? lead.duration : 4.63;
    const t = (Number(scrub.value) / 1000) * dur;
    syncVids.forEach((v) => (v.currentTime = t));
    updateClock();
  });

  const reduceMotion = matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!reduceMotion && "IntersectionObserver" in window) {
    const io = new IntersectionObserver(
      (entries) => {
        if (entries[0].isIntersecting) {
          playAll(true);
          io.disconnect();
        }
      },
      { threshold: 0.15 }
    );
    io.observe(document.getElementById("theatre"));
  }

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
  const dReach = 0.21;
  const lScale = 0.20;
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
