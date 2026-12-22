(() => {
  const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
  const reducedMotion = motionPreference.matches;
  const progress = document.getElementById('scroll-progress-bar');
  const menuButton = document.querySelector('.menu-toggle');
  const nav = document.getElementById('primary-nav');
  const year = document.getElementById('year');
  const hero = document.querySelector('.hero');
  const cathedral = document.querySelector('.hero-cathedral');
  const wings = document.querySelector('.hero-wings');
  const heroContent = document.querySelector('.hero-content');
  const canvas = document.getElementById('ambient-canvas');
  const pointerGlow = document.querySelector('.pointer-glow');

  if (year) year.textContent = String(new Date().getFullYear());

  if (menuButton && nav) {
    menuButton.addEventListener('click', () => {
      const open = menuButton.getAttribute('aria-expanded') !== 'true';
      menuButton.setAttribute('aria-expanded', String(open));
      menuButton.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
      nav.classList.toggle('is-open', open);
    });
    nav.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => {
        nav.classList.remove('is-open');
        menuButton.setAttribute('aria-expanded', 'false');
        menuButton.setAttribute('aria-label', 'Open navigation');
      });
    });
  }

  let scrollFrame = 0;
  const updateScrollEffects = () => {
    const doc = document.documentElement;
    const max = doc.scrollHeight - window.innerHeight;
    const ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
    if (progress) progress.style.width = (ratio * 100).toFixed(2) + '%';

    if (!reducedMotion && hero && cathedral && wings && heroContent) {
      const bounds = hero.getBoundingClientRect();
      if (bounds.bottom > 0 && bounds.top < window.innerHeight) {
        const shift = Math.min(36, Math.max(-36, -bounds.top * 0.075));
        cathedral.style.setProperty('--parallax-y', (shift * 0.35).toFixed(2) + 'px');
        wings.style.setProperty('--parallax-y', (shift * 0.72).toFixed(2) + 'px');
        heroContent.style.setProperty('--hero-shift', (shift * 0.18).toFixed(2) + 'px');
      }
    }
    scrollFrame = 0;
  };
  window.addEventListener('scroll', () => {
    if (!scrollFrame) scrollFrame = window.requestAnimationFrame(updateScrollEffects);
  }, { passive: true });
  updateScrollEffects();

  const revealItems = document.querySelectorAll('.reveal');
  if (!reducedMotion && 'IntersectionObserver' in window) {
    const revealObserver = new IntersectionObserver((entries, instance) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          instance.unobserve(entry.target);
        }
      });
    }, { threshold: 0.1, rootMargin: '0px 0px -32px 0px' });
    revealItems.forEach((item) => revealObserver.observe(item));
  } else {
    revealItems.forEach((item) => item.classList.add('is-visible'));
  }

  const sections = document.querySelectorAll('main section[id]');
  const navLinks = document.querySelectorAll('.primary-nav a[href^="#"]');
  if ('IntersectionObserver' in window && navLinks.length) {
    const activeObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        navLinks.forEach((link) => {
          const active = link.getAttribute('href') === '#' + entry.target.id;
          link.classList.toggle('active', active);
        });
      });
    }, { rootMargin: '-22% 0px -65% 0px' });
    sections.forEach((section) => activeObserver.observe(section));
  }

  const finePointer = window.matchMedia('(pointer: fine)').matches;
  if (!reducedMotion && finePointer) {
    if (pointerGlow) {
      let pointerFrame = 0;
      let pointerX = 0;
      let pointerY = 0;
      window.addEventListener('pointermove', (event) => {
        pointerX = event.clientX;
        pointerY = event.clientY;
        if (pointerFrame) return;
        pointerFrame = window.requestAnimationFrame(() => {
          document.documentElement.style.setProperty('--pointer-x', pointerX + 'px');
          document.documentElement.style.setProperty('--pointer-y', pointerY + 'px');
          pointerGlow.classList.add('is-active');
          pointerFrame = 0;
        });
      }, { passive: true });
      window.addEventListener('pointerleave', () => pointerGlow.classList.remove('is-active'));
    }

    const motionCards = document.querySelectorAll(
      '.project-card,.craft-item,.collab-card,.person-card,.identity-panel,.research-entry,.codex-promo'
    );
    motionCards.forEach((card) => {
      card.classList.add('motion-card');
      card.addEventListener('pointermove', (event) => {
        const rect = card.getBoundingClientRect();
        const px = (event.clientX - rect.left) / Math.max(1, rect.width);
        const py = (event.clientY - rect.top) / Math.max(1, rect.height);
        const rotateY = (px - 0.5) * 5.5;
        const rotateX = (0.5 - py) * 4.5;
        card.style.setProperty('--tilt-x', rotateY.toFixed(2) + 'deg');
        card.style.setProperty('--tilt-y', rotateX.toFixed(2) + 'deg');
        card.style.setProperty('--glow-x', (px * 100).toFixed(1) + '%');
        card.style.setProperty('--glow-y', (py * 100).toFixed(1) + '%');
        card.classList.add('is-tilting');
      }, { passive: true });
      card.addEventListener('pointerleave', () => {
        card.classList.remove('is-tilting');
        card.style.removeProperty('--tilt-x');
        card.style.removeProperty('--tilt-y');
      });
    });
  }

  if (!reducedMotion && canvas) {
    const context = canvas.getContext('2d', { alpha: true });
    if (context) {
      let width = 0;
      let height = 0;
      let pixelRatio = 1;
      let particles = [];
      let animationFrame = 0;
      let running = false;
      const pointer = { x: -1000, y: -1000 };
      const count = () => Math.min(76, Math.max(26, Math.round(width / 19)));

      const resize = () => {
        width = window.innerWidth;
        height = window.innerHeight;
        pixelRatio = Math.min(window.devicePixelRatio || 1, 1.5);
        canvas.width = Math.round(width * pixelRatio);
        canvas.height = Math.round(height * pixelRatio);
        canvas.style.width = width + 'px';
        canvas.style.height = height + 'px';
        context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
        const needed = count();
        particles = Array.from({ length: needed }, () => ({
          x: Math.random() * width,
          y: Math.random() * height,
          vx: (Math.random() - 0.5) * 0.11,
          vy: (Math.random() - 0.5) * 0.11,
          radius: Math.random() * 1.25 + 0.35,
          phase: Math.random() * Math.PI * 2,
          speed: Math.random() * 0.006 + 0.002
        }));
      };

      const draw = () => {
        context.clearRect(0, 0, width, height);
        for (let i = 0; i < particles.length; i += 1) {
          const p = particles[i];
          p.x += p.vx;
          p.y += p.vy;
          p.phase += p.speed;
          if (p.x < -5) p.x = width + 5;
          if (p.x > width + 5) p.x = -5;
          if (p.y < -5) p.y = height + 5;
          if (p.y > height + 5) p.y = -5;

          const alpha = 0.24 + (Math.sin(p.phase) + 1) * 0.17;
          context.beginPath();
          context.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
          context.fillStyle = 'rgba(230,230,238,' + alpha.toFixed(3) + ')';
          context.fill();

          const dxPointer = p.x - pointer.x;
          const dyPointer = p.y - pointer.y;
          const pointerDistance = Math.hypot(dxPointer, dyPointer);
          if (pointerDistance < 150) {
            context.beginPath();
            context.moveTo(p.x, p.y);
            context.lineTo(pointer.x, pointer.y);
            context.strokeStyle = 'rgba(205,205,216,' + ((1 - pointerDistance / 150) * 0.1).toFixed(3) + ')';
            context.lineWidth = 0.6;
            context.stroke();
          }

          for (let j = i + 1; j < particles.length; j += 1) {
            const q = particles[j];
            const dx = p.x - q.x;
            const dy = p.y - q.y;
            const distance = Math.sqrt(dx * dx + dy * dy);
            if (distance < 112) {
              context.beginPath();
              context.moveTo(p.x, p.y);
              context.lineTo(q.x, q.y);
              context.strokeStyle = 'rgba(190,190,202,' + ((1 - distance / 112) * 0.075).toFixed(3) + ')';
              context.lineWidth = 0.5;
              context.stroke();
            }
          }
        }
      };

      const loop = () => {
        if (!running) return;
        draw();
        animationFrame = window.requestAnimationFrame(loop);
      };
      const start = () => {
        if (running || document.hidden) return;
        running = true;
        animationFrame = window.requestAnimationFrame(loop);
      };
      const stop = () => {
        running = false;
        if (animationFrame) window.cancelAnimationFrame(animationFrame);
        animationFrame = 0;
      };

      resize();
      start();
      window.addEventListener('resize', resize, { passive: true });
      document.addEventListener('visibilitychange', () => {
        if (document.hidden) stop();
        else start();
      });
      window.addEventListener('pointermove', (event) => {
        pointer.x = event.clientX;
        pointer.y = event.clientY;
      }, { passive: true });
    }
  }
})();