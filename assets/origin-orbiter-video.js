/* FLASH // ORIGIN SYSTEM — visibility-aware 4K Orbiter playback. */
(() => {
  "use strict";

  const directVideos = Array.from(document.querySelectorAll("video[data-origin-orbiter]"));
  const frames = Array.from(document.querySelectorAll("iframe.orbiter-svg-player"));
  if (!directVideos.length && !frames.length) return;

  const reducedMotion = window.matchMedia
    ? window.matchMedia("(prefers-reduced-motion: reduce)")
    : { matches: false, addEventListener: () => {} };

  const frameVideos = new Map();

  const shouldPlay = video =>
    !reducedMotion.matches &&
    !document.hidden &&
    video.dataset.originVisible === "true";

  const syncVideo = video => {
    if (!shouldPlay(video)) {
      if (!video.paused) video.pause();
      return;
    }

    if (video.paused) {
      const playback = video.play();
      if (playback && typeof playback.catch === "function") {
        playback.catch(() => {
          // Keep the high-resolution poster visible when autoplay is unavailable.
        });
      }
    }
  };

  const synchronize = () => {
    for (const video of directVideos) syncVideo(video);
    for (const [frame, video] of frameVideos) {
      video.dataset.originVisible = frame.dataset.originVisible === "true" ? "true" : "false";
      syncVideo(video);
    }
  };

  const bindFrame = frame => {
    frame.dataset.originVisible = "false";

    const connectEmbeddedVideo = () => {
      try {
        const documentInsideFrame = frame.contentDocument;
        if (!documentInsideFrame) return;

        const pictures = documentInsideFrame.getElementsByTagNameNS("http://www.w3.org/1999/xhtml", "picture");
        const picture = pictures && pictures.length ? pictures[0] : null;
        if (picture && picture.dataset.responsiveFallback !== "bound") {
          picture.dataset.responsiveFallback = "bound";
          const images = picture.getElementsByTagNameNS("http://www.w3.org/1999/xhtml", "img");
          const image = images && images.length ? images[0] : null;
          if (image) {
            const restoreOriginalPoster = () => {
              // If a responsive derivative is missing, remove candidate sources
              // and restore the original 4K WebP rather than leaving a blank hero.
              picture.querySelectorAll("source").forEach(source => source.remove());
              image.removeAttribute("srcset");
              image.removeAttribute("sizes");
              image.src = "./flash-fallen-orbiter-poster.webp";
            };
            image.addEventListener("error", restoreOriginalPoster, { once: true });
            if (image.complete && image.naturalWidth === 0) {
              restoreOriginalPoster();
            }
          }
        }

        const videos = documentInsideFrame.getElementsByTagNameNS("http://www.w3.org/1999/xhtml", "video");
        const video = videos && videos.length ? videos[0] : null;
        if (!video) return;

        // The SVG stays eager so its lightweight vector/poster frame paints quickly.
        // Its 4K MP4 is fetched only after this iframe approaches the viewport.
        video.removeAttribute("autoplay");
        video.autoplay = false;
        video.preload = "none";
        video.muted = true;
        frameVideos.set(frame, video);
        synchronize();
      } catch {
        // Cross-origin or blocked iframe documents remain on their poster fallback.
      }
    };

    frame.addEventListener("load", connectEmbeddedVideo);
    if (frame.contentDocument && frame.contentDocument.readyState === "complete") {
      connectEmbeddedVideo();
    }
  };

  directVideos.forEach(video => {
    video.dataset.originVisible = "false";
  });
  frames.forEach(bindFrame);

  const observed = [...directVideos, ...frames];
  if ("IntersectionObserver" in window) {
    const observer = new IntersectionObserver(entries => {
      for (const entry of entries) {
        entry.target.dataset.originVisible = entry.isIntersecting ? "true" : "false";
      }
      synchronize();
    }, { rootMargin: "240px 0px", threshold: 0.01 });

    observed.forEach(node => observer.observe(node));
  } else {
    observed.forEach(node => {
      node.dataset.originVisible = "true";
    });
  }

  document.addEventListener("visibilitychange", synchronize);
  if (typeof reducedMotion.addEventListener === "function") {
    reducedMotion.addEventListener("change", synchronize);
  } else if (typeof reducedMotion.addListener === "function") {
    reducedMotion.addListener(synchronize);
  }
  synchronize();
})();
