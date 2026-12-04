/* FLASH // ORIGIN SYSTEM — adaptive ambient space and interface motion. */
(() => {
  "use strict";

  const root = document.documentElement;
  const reducedPreference = window.matchMedia
    ? window.matchMedia("(prefers-reduced-motion: reduce)")
    : { matches: false, addEventListener: () => {} };
  const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
  const threadCount = Number(navigator.hardwareConcurrency || 0);
  const memoryGb = Number(navigator.deviceMemory || 0);
  const constrainedDevice =
    (threadCount > 0 && threadCount <= 4) ||
    (memoryGb > 0 && memoryGb <= 4) ||
    Boolean(connection && connection.saveData) ||
    Boolean(connection && /^(slow-2g|2g)$/.test(connection.effectiveType || ""));

  root.classList.add("origin-motion-active");

  const stage = document.createElement("div");
  stage.className = "origin-motion-stage";
  stage.setAttribute("aria-hidden", "true");

  const canvas = document.createElement("canvas");
  canvas.className = "origin-starfield";
  canvas.setAttribute("aria-hidden", "true");
  stage.appendChild(canvas);

  const addNebula = (name) => {
    const layer = document.createElement("div");
    layer.className = "origin-nebula origin-nebula--" + name;
    stage.appendChild(layer);
  };
  addNebula("blue");
  addNebula("violet");
  addNebula("gold");
  document.body.insertBefore(stage, document.body.firstChild);

  const progress = document.createElement("div");
  progress.className = "origin-scroll-progress";
  progress.setAttribute("aria-hidden", "true");
  document.body.appendChild(progress);

  const revealSelectors = [
    "#main > section",
    ".orbiter-quicknav",
    ".principle-card",
    ".metric-card",
    ".project-card",
    ".visual-card",
    ".terminal-card",
    ".site-footer"
  ];
  const revealNodes = [];
  revealSelectors.forEach((selector) => {
    document.querySelectorAll(selector).forEach((node) => {
      if (!revealNodes.includes(node)) revealNodes.push(node);
    });
  });
  const heroIntro = document.querySelectorAll(".hero-copy, .hero-visual, .hero-bottomline");
  heroIntro.forEach((node) => {
    node.classList.add("origin-reveal", "origin-reveal--visible");
  });
  revealNodes.forEach((node) => node.classList.add("origin-reveal"));

  const revealAll = () => revealNodes.forEach((node) => node.classList.add("origin-reveal--visible"));
  let revealObserver = null;
  if (reducedPreference.matches || !("IntersectionObserver" in window)) {
    revealAll();
  } else {
    revealObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add("origin-reveal--visible");
        revealObserver.unobserve(entry.target);
      });
    }, { rootMargin: "0px 0px -8% 0px", threshold: 0.08 });
    revealNodes.forEach((node) => revealObserver.observe(node));
  }

  document.addEventListener("click", (event) => {
    const link = event.target && event.target.closest
      ? event.target.closest('a[href^="#"]')
      : null;
    if (!link) return;
    const id = (link.getAttribute("href") || "").slice(1);
    const destination = id ? document.getElementById(id) : null;
    if (!destination) return;
    destination.classList.remove("origin-arrival");
    void destination.offsetWidth;
    destination.classList.add("origin-arrival");
    window.setTimeout(() => destination.classList.remove("origin-arrival"), 1400);
  });

  const context = canvas.getContext("2d", { alpha: true, desynchronized: true });
  const state = {
    width: 0,
    height: 0,
    ratio: 1,
    stars: [],
    pointerX: 0.5,
    pointerY: 0.5,
    scrollY: 0,
    mode: "full",
    frame: 0,
    lastDraw: 0,
    nextMeteor: 0,
    meteor: null
  };

  const makeStar = () => ({
    x: Math.random(),
    y: Math.random(),
    radius: 0.35 + Math.random() * 1.25,
    alpha: 0.22 + Math.random() * 0.58,
    phase: Math.random() * Math.PI * 2,
    frequency: 0.35 + Math.random() * 1.2,
    speed: 0.08 + Math.random() * 0.32,
    depth: 0.15 + Math.random() * 0.85,
    tint: Math.random()
  });

  const starTarget = (mode) => mode === "full" ? 156 : mode === "balanced" ? 82 : 48;

  const resizeCanvas = () => {
    state.width = Math.max(1, window.innerWidth);
    state.height = Math.max(1, window.innerHeight);
    state.ratio = Math.min(window.devicePixelRatio || 1, state.mode === "full" ? 1.5 : 1);
    canvas.width = Math.round(state.width * state.ratio);
    canvas.height = Math.round(state.height * state.ratio);
    if (context) context.setTransform(state.ratio, 0, 0, state.ratio, 0, 0);
    const target = starTarget(state.mode);
    while (state.stars.length < target) state.stars.push(makeStar());
    if (state.stars.length > target) state.stars.length = target;
    if (state.mode === "reduced") drawFrame(0, true);
  };

  const drawFrame = (timestamp, staticFrame) => {
    if (!context || !state.width || !state.height) return;
    context.clearRect(0, 0, state.width, state.height);
    const time = staticFrame ? 0 : timestamp / 1000;
    const pointerX = (state.pointerX - 0.5) * 17;
    const pointerY = (state.pointerY - 0.5) * 13;
    const scrollParallax = staticFrame ? 0 : state.scrollY * 0.012;

    state.stars.forEach((star) => {
      const driftX = staticFrame ? 0 : Math.sin(time * 0.075 + star.phase) * star.depth * 8;
      const x = (star.x * state.width + driftX + pointerX * star.depth + state.width) % state.width;
      const y = (star.y * state.height + time * star.speed * 5 - scrollParallax * star.depth
        + pointerY * star.depth + state.height) % state.height;
      const shimmer = staticFrame ? 0.82 : 0.62 + Math.sin(time * star.frequency + star.phase) * 0.25;
      const alpha = Math.max(0.06, Math.min(0.9, star.alpha * shimmer));
      const color = star.tint > 0.91
        ? "213,187,122"
        : star.tint > 0.67
          ? "146,133,255"
          : "151,220,255";
      context.beginPath();
      context.fillStyle = "rgba(" + color + "," + alpha.toFixed(3) + ")";
      context.arc(x, y, star.radius, 0, Math.PI * 2);
      context.fill();
    });

    if (!staticFrame && state.mode === "full") {
      if (!state.nextMeteor || timestamp >= state.nextMeteor) {
        state.meteor = {
          x: Math.random() * state.width * 0.72,
          y: Math.random() * state.height * 0.42,
          started: timestamp,
          length: 95 + Math.random() * 125
        };
        state.nextMeteor = timestamp + 9000 + Math.random() * 11000;
      }
      if (state.meteor) {
        const elapsed = timestamp - state.meteor.started;
        if (elapsed < 850) {
          const progressRatio = elapsed / 850;
          const x = state.meteor.x + progressRatio * state.meteor.length;
          const y = state.meteor.y + progressRatio * state.meteor.length * 0.32;
          const tail = context.createLinearGradient(
            x - state.meteor.length, y - state.meteor.length * 0.32, x, y
          );
          tail.addColorStop(0, "rgba(66,207,234,0)");
          tail.addColorStop(1, "rgba(190,237,255," + (1 - progressRatio).toFixed(3) + ")");
          context.beginPath();
          context.strokeStyle = tail;
          context.lineWidth = 1.15;
          context.moveTo(x - state.meteor.length, y - state.meteor.length * 0.32);
          context.lineTo(x, y);
          context.stroke();
        } else {
          state.meteor = null;
        }
      }
    }
  };

  const stopFrames = () => {
    if (state.frame) window.cancelAnimationFrame(state.frame);
    state.frame = 0;
    state.lastDraw = 0;
  };

  const animate = (timestamp) => {
    if (state.mode !== "full" && state.mode !== "balanced") {
      state.frame = 0;
      return;
    }
    const interval = state.mode === "full" ? 1000 / 30 : 1000 / 18;
    if (!state.lastDraw || timestamp - state.lastDraw >= interval) {
      drawFrame(timestamp, false);
      state.lastDraw = timestamp;
    }
    state.frame = window.requestAnimationFrame(animate);
  };

  const getMode = () => {
    const heroMode = root.dataset.flashMotionMode || "";
    if (document.hidden || heroMode === "paused") return "paused";
    if (reducedPreference.matches || heroMode === "reduced") return "reduced";
    if (constrainedDevice || heroMode === "balanced") return "balanced";
    return "full";
  };

  const applyMode = () => {
    const next = getMode();
    if (next === state.mode) return;
    state.mode = next;
    root.dataset.originMotionMode = next;
    stage.dataset.motionMode = next;
    state.ratio = Math.min(window.devicePixelRatio || 1, next === "full" ? 1.5 : 1);
    const target = starTarget(next);
    while (state.stars.length < target) state.stars.push(makeStar());
    if (state.stars.length > target) state.stars.length = target;
    if (next === "paused") {
      stopFrames();
      return;
    }
    resizeCanvas();
    stopFrames();
    if (next === "full" || next === "balanced") {
      state.frame = window.requestAnimationFrame(animate);
    } else {
      drawFrame(0, true);
    }
  };

  window.addEventListener("resize", resizeCanvas, { passive: true });
  window.addEventListener("pointermove", (event) => {
    state.pointerX = event.clientX / Math.max(1, window.innerWidth);
    state.pointerY = event.clientY / Math.max(1, window.innerHeight);
  }, { passive: true });
  window.addEventListener("scroll", () => {
    state.scrollY = window.scrollY || window.pageYOffset || 0;
  }, { passive: true });
  document.addEventListener("visibilitychange", applyMode);
  if (reducedPreference.addEventListener) {
    reducedPreference.addEventListener("change", applyMode);
  } else if (reducedPreference.addListener) {
    reducedPreference.addListener(applyMode);
  }
  if (connection && connection.addEventListener) connection.addEventListener("change", applyMode);
  if ("MutationObserver" in window) {
    const modeObserver = new MutationObserver(applyMode);
    modeObserver.observe(root, { attributes: true, attributeFilter: ["data-flash-motion-mode"] });
  }

  applyMode();
})();
