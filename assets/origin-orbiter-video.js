/* FLASH // ORIGIN SYSTEM — accessible playback controller for the 4K Orbiter loop. */
(() => {
  "use strict";

  const videos = Array.from(document.querySelectorAll("video[data-origin-orbiter]"));
  if (!videos.length) return;

  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");

  const shouldPlay = video =>
    !reducedMotion.matches &&
    !document.hidden &&
    video.dataset.originVisible !== "false";

  const synchronize = () => {
    for (const video of videos) {
      if (!shouldPlay(video)) {
        video.pause();
        continue;
      }

      if (video.paused) {
        const playback = video.play();
        if (playback && typeof playback.catch === "function") {
          playback.catch(() => {
            // Keep the high-resolution poster visible when autoplay is unavailable.
          });
        }
      }
    }
  };

  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        entry.target.dataset.originVisible = entry.isIntersecting ? "true" : "false";
      }
      synchronize();
    }, { rootMargin: "120px 0px", threshold: 0.01 });

    for (const video of videos) {
      video.dataset.originVisible = "false";
      observer.observe(video);
    }
  } else {
    for (const video of videos) video.dataset.originVisible = "true";
  }

  document.addEventListener("visibilitychange", synchronize);
  if (typeof reducedMotion.addEventListener === "function") {
    reducedMotion.addEventListener("change", synchronize);
  } else if (typeof reducedMotion.addListener === "function") {
    reducedMotion.addListener(synchronize);
  }
  synchronize();
})();
