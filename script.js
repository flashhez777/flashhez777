(() => {
  "use strict";

  const one = (selector, root = document) => root.querySelector(selector);
  const all = (selector, root = document) => Array.from(root.querySelectorAll(selector));

  const menuButton = one(".menu-toggle");
  const navigation = one("#primary-navigation");

  if (menuButton && navigation) {
    const closeMenu = () => {
      menuButton.setAttribute("aria-expanded", "false");
      menuButton.setAttribute("aria-label", "Open navigation");
      navigation.classList.remove("is-open");
    };

    menuButton.addEventListener("click", () => {
      const isOpen = menuButton.getAttribute("aria-expanded") === "true";
      menuButton.setAttribute("aria-expanded", String(!isOpen));
      menuButton.setAttribute("aria-label", isOpen ? "Open navigation" : "Close navigation");
      navigation.classList.toggle("is-open", !isOpen);
    });

    all("a", navigation).forEach((link) => link.addEventListener("click", closeMenu));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closeMenu();
    });
    document.addEventListener("click", (event) => {
      if (!navigation.contains(event.target) && !menuButton.contains(event.target)) closeMenu();
    });
  }


  // FLASH adaptive space-motion controller.
  // Inline the same-origin SVG so this page can manage its individual animation layers.
  const initAdaptiveHeroMotion = () => {
    const hero = one(".hero-visual");
    const image = hero && one("img", hero);
    if (!hero || !image) return;

    const motionPreference = window.matchMedia
      ? window.matchMedia("(prefers-reduced-motion: reduce)")
      : { matches: false, addEventListener: () => {} };
    const connection = navigator.connection || navigator.mozConnection || navigator.webkitConnection;
    const threads = Number(navigator.hardwareConcurrency || 0);
    const memory = Number(navigator.deviceMemory || 0);
    const lowPowerHardware = (threads > 0 && threads <= 4)
      || (memory > 0 && memory <= 4)
      || Boolean(connection && connection.saveData)
      || Boolean(connection && /^(slow-2g|2g)$/.test(connection.effectiveType || ""));

    const phases = [
      { name: "blood", label: "VEIL / BLOOD" },
      { name: "crimson", label: "VEIL / CRIMSON" },
      { name: "scarlet", label: "VEIL / SCARLET" }
    ];
    let activeMode = "";
    let frameDegraded = false;
    let healthyWindows = 0;
    let rafId = 0;
    let phaseTimer = 0;
    let lastFrame = 0;
    let windowStarted = 0;
    let frames = 0;
    let slowFrames = 0;

    const setPhase = () => {
      const now = new Date();
      const phase = phases[now.getSeconds() % 3];
      document.documentElement.dataset.flashTimePhase = phase.name;
      hero.dataset.timePhase = phase.name;
      const readout = one("#flash-phase-readout");
      if (readout) readout.textContent = phase.label + " / " + now.toLocaleTimeString();
    };

    const schedulePhase = () => {
      if (phaseTimer) window.clearTimeout(phaseTimer);
      setPhase();
      if (!document.hidden) {
        phaseTimer = window.setTimeout(schedulePhase, 1000 - (Date.now() % 1000) + 4);
      }
    };

    const applyMode = () => {
      const next = document.hidden
        ? "paused"
        : motionPreference.matches
          ? "reduced"
          : (lowPowerHardware || frameDegraded)
            ? "balanced"
            : "full";
      if (next === activeMode) return;
      activeMode = next;
      hero.dataset.motionMode = next;
      document.documentElement.dataset.flashMotionMode = next;
    };

    const installInlineSvg = async () => {
      try {
        const url = new URL(image.getAttribute("src"), document.baseURI);
        if (url.origin !== window.location.origin) return;
        const response = await fetch(url.href, {
          cache: "force-cache",
          credentials: "same-origin",
          headers: { Accept: "image/svg+xml" }
        });
        if (!response.ok) throw new Error("Hero SVG request failed: " + response.status);
        const markup = await response.text();
        if (markup.length > 2_000_000) throw new Error("Hero SVG exceeds the inline asset budget.");
        const parsed = new DOMParser().parseFromString(markup, "image/svg+xml");
        if (parsed.querySelector("parsererror") || parsed.documentElement.localName !== "svg") {
          throw new Error("Hero SVG could not be parsed.");
        }
        // External stylesheet provides SVG styles under the site's strict style-src 'self' policy.
        parsed.querySelectorAll("style").forEach((node) => node.remove());
        const imported = document.importNode(parsed.documentElement, true);
        imported.classList.add("hero-inline-art");
        imported.setAttribute("role", "img");
        imported.setAttribute("aria-labelledby", "title desc");
        imported.setAttribute("focusable", "false");
        image.replaceWith(imported);
        applyMode();
      } catch (error) {
        // The original SVG image remains a fully animated, self-contained fallback.
        console.warn("FLASH hero remains in standalone SVG image mode.", error);
      }
    };

    const monitorFrames = (timestamp) => {
      if (document.hidden || motionPreference.matches) return;
      if (!windowStarted) windowStarted = timestamp;
      if (lastFrame && timestamp - lastFrame > 34) slowFrames += 1;
      lastFrame = timestamp;
      frames += 1;
      if (timestamp - windowStarted >= 5000) {
        const fps = frames / ((timestamp - windowStarted) / 1000);
        if (fps < 42 || slowFrames > 18) {
          frameDegraded = true;
          healthyWindows = 0;
        } else if (fps > 52) {
          healthyWindows += 1;
          if (healthyWindows >= 3 && !lowPowerHardware) frameDegraded = false;
        } else {
          healthyWindows = 0;
        }
        windowStarted = timestamp;
        frames = 0;
        slowFrames = 0;
        applyMode();
      }
      rafId = window.requestAnimationFrame(monitorFrames);
    };

    const startFrameMonitor = () => {
      if (rafId) window.cancelAnimationFrame(rafId);
      rafId = 0;
      lastFrame = 0;
      windowStarted = 0;
      frames = 0;
      slowFrames = 0;
      if (!document.hidden && !motionPreference.matches) {
        rafId = window.requestAnimationFrame(monitorFrames);
      }
    };

    const onVisibilityChange = () => {
      applyMode();
      if (document.hidden) {
        if (phaseTimer) window.clearTimeout(phaseTimer);
        phaseTimer = 0;
        if (rafId) window.cancelAnimationFrame(rafId);
        rafId = 0;
      } else {
        schedulePhase();
        startFrameMonitor();
      }
    };

    const onPreferenceChange = () => {
      applyMode();
      startFrameMonitor();
    };

    if (motionPreference.addEventListener) {
      motionPreference.addEventListener("change", onPreferenceChange);
    } else if (motionPreference.addListener) {
      motionPreference.addListener(onPreferenceChange);
    }
    document.addEventListener("visibilitychange", onVisibilityChange);
    if (connection && connection.addEventListener) connection.addEventListener("change", applyMode);

    applyMode();
    schedulePhase();
    installInlineSvg();
    startFrameMonitor();
  };

  initAdaptiveHeroMotion();

  // Orbiter HUD clock: aligned to local wall-clock second boundaries.
  const initOrbiterHUD = () => {
    const clock = one("#flash-local-clock");
    const formatTime = new Intl.DateTimeFormat(undefined, {
      hour: "2-digit", minute: "2-digit", second: "2-digit", hour12: false
    });
    let clockTimer = 0;
    const updateClock = () => {
      if (clock) {
        const now = new Date();
        clock.dateTime = now.toISOString();
        clock.textContent = formatTime.format(now);
      }
      window.clearTimeout(clockTimer);
      if (!document.hidden) {
        clockTimer = window.setTimeout(updateClock, 1000 - (Date.now() % 1000) + 5);
      }
    };
    updateClock();
    document.addEventListener("visibilitychange", () => {
      window.clearTimeout(clockTimer);
      if (!document.hidden) updateClock();
    });

    const navLinks = all(".primary-navigation a[href^='#']");
    const targets = navLinks
      .map((link) => one(link.getAttribute("href")))
      .filter(Boolean);
    const setActiveScreen = (id) => {
      navLinks.forEach((link) => {
        if (link.getAttribute("href") === "#" + id) {
          link.setAttribute("aria-current", "location");
        } else {
          link.removeAttribute("aria-current");
        }
      });
      document.documentElement.dataset.orbiterScreen = id;
    };
    if (navLinks.length && targets.length) {
      setActiveScreen(targets[0].id);
      if ("IntersectionObserver" in window) {
        const observer = new IntersectionObserver((entries) => {
          const visible = entries
            .filter((entry) => entry.isIntersecting)
            .sort((a, b) => b.intersectionRatio - a.intersectionRatio);
          if (visible[0]) setActiveScreen(visible[0].target.id);
        }, { rootMargin: "-25% 0px -62% 0px", threshold: [0, .15, .35, .6] });
        targets.forEach((target) => observer.observe(target));
      }
    }
  };

  initOrbiterHUD();

  const year = one("#current-year");
  if (year) year.textContent = String(new Date().getFullYear());

  const navLinks = all(".primary-navigation a");
  const observedSections = navLinks
    .map((link) => one(link.getAttribute("href")))
    .filter(Boolean);

  if ("IntersectionObserver" in window && observedSections.length) {
    const observer = new IntersectionObserver((entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];
      if (!visible) return;

      navLinks.forEach((link) => {
        if (link.getAttribute("href") === "#" + visible.target.id) {
          link.setAttribute("aria-current", "location");
        } else {
          link.removeAttribute("aria-current");
        }
      });
    }, { rootMargin: "-25% 0px -60% 0px", threshold: [0, 0.1, 0.35] });

    observedSections.forEach((section) => observer.observe(section));
  }

  const numberFormat = new Intl.NumberFormat("en-US");
  const setMetric = (name, value) => {
    const element = one('[data-metric="' + name + '"]');
    if (!element) return;
    if (value === null || value === undefined || !Number.isFinite(Number(value))) {
      element.textContent = "—";
      return;
    }
    element.textContent = numberFormat.format(Number(value));
  };

  const relativeTime = (value) => {
    if (!value) return "TIME UNAVAILABLE";
    const timestamp = Date.parse(value);
    if (!Number.isFinite(timestamp)) return "TIME UNAVAILABLE";
    const seconds = Math.max(0, Math.floor((Date.now() - timestamp) / 1000));
    if (seconds < 60) return seconds + "s AGO";
    if (seconds < 3600) return Math.floor(seconds / 60) + "m AGO";
    if (seconds < 86400) return Math.floor(seconds / 3600) + "h AGO";
    return Math.floor(seconds / 86400) + "d AGO";
  };

  const renderChart = (items) => {
    const chart = one("#activity-chart");
    if (!chart) return;
    chart.replaceChildren();

    const safeItems = Array.isArray(items) ? items.slice(-7) : [];
    const max = Math.max(1, ...safeItems.map((item) => {
      const value = Number(item && item.pushes);
      return Number.isFinite(value) && value > 0 ? value : 0;
    }));

    safeItems.forEach((item) => {
      const raw = Number(item && item.pushes);
      const value = Number.isFinite(raw) && raw > 0 ? Math.floor(raw) : 0;
      const label = String(item && item.day ? item.day : "—").slice(0, 3).toUpperCase();
      const percent = value === 0 ? 3 : Math.max(5, Math.round((value / max) * 100));

      const day = document.createElement("div");
      day.className = "chart-day";
      day.setAttribute("aria-label", label + ": " + value + " push events");

      const valueLabel = document.createElement("span");
      valueLabel.className = "chart-value";
      valueLabel.textContent = numberFormat.format(value);

      const barSpace = document.createElement("div");
      barSpace.className = "chart-bar-space";

      const bar = document.createElement("div");
      bar.className = "chart-bar";
      const heightLevel = Math.min(10, Math.max(0, Math.round(percent / 10)));
      bar.classList.add("chart-bar-level-" + heightLevel);
      bar.setAttribute("aria-hidden", "true");
      barSpace.appendChild(bar);

      const dayLabel = document.createElement("span");
      dayLabel.className = "chart-label";
      dayLabel.textContent = label;

      day.append(valueLabel, barSpace, dayLabel);
      chart.appendChild(day);
    });

    if (safeItems.length === 0) {
      const empty = document.createElement("p");
      empty.className = "chart-loading";
      empty.textContent = "No daily activity data in this snapshot.";
      chart.appendChild(empty);
    }
  };

  const showSnapshotError = () => {
    const updated = one("#telemetry-updated");
    if (updated) updated.textContent = "Snapshot unavailable";
    const chart = one("#activity-chart");
    if (chart) chart.textContent = "Unable to load the committed public-data snapshot.";
    const latest = one("#latest-label");
    if (latest) latest.textContent = "Snapshot unavailable";
  };

  const loadTelemetry = async () => {
    try {
      const response = await fetch("./data/live-telemetry.json", {
        cache: "no-store",
        headers: { Accept: "application/json" }
      });
      if (!response.ok) throw new Error("Snapshot request failed: " + response.status);
      const data = await response.json();

      const profile = data.profile || {};
      const repositories = data.owned_public_repository_totals || {};
      const activity = data.public_activity || {};
      const latest = activity.latest || {};

      setMetric("followers", profile.followers);
      setMetric("repositories", profile.public_repositories);
      setMetric("stars", repositories.stars);
      setMetric("forks", repositories.forks);
      setMetric("pushes", activity.pushes_observed_7d);
      setMetric("events7", activity.events_observed_7d);

      const label = one("#latest-label");
      if (label) label.textContent = String(latest.label || "No recent public event");

      const latestLink = one("#latest-repository");
      if (latestLink) {
        const repository = String(latest.repository || "");
        const safeRepository = /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repository);
        latestLink.textContent = safeRepository ? repository + " ↗" : "GitHub profile ↗";
        latestLink.href = safeRepository
          ? "https://github.com/" + repository
          : "https://github.com/flashhez777";
      }

      const latestRelative = one("#latest-relative");
      if (latestRelative) latestRelative.textContent = relativeTime(latest.created_at);

      const updated = one("#telemetry-updated");
      if (updated) {
        const timestamp = data.generated_at ? new Date(data.generated_at) : null;
        updated.textContent = timestamp && Number.isFinite(timestamp.getTime())
          ? "LAST SYNC " + timestamp.toISOString().replace("T", " ").slice(0, 16) + " UTC"
          : "SYNC TIME UNAVAILABLE";
      }

      renderChart(activity.pushes_by_day_7d);
    } catch (error) {
      console.warn("FLASH telemetry snapshot could not be loaded.", error);
      showSnapshotError();
    }
  };

  loadTelemetry();
})();
