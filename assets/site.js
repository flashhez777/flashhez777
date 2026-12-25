(() => {
  const motionPreference = window.matchMedia('(prefers-reduced-motion: reduce)');
  const reducedMotion = motionPreference.matches;
  const progress = document.getElementById('scroll-progress-bar');
  const menuButton = document.querySelector('.menu-toggle');
  const nav = document.getElementById('primary-nav');
  const year = document.getElementById('year');
  const hero = document.querySelector('.hero');
  const ambientRegion = hero || document.querySelector('.codex-hero');
  const cathedral = document.querySelector('.hero-cathedral');
  const wings = document.querySelector('.hero-wings');
  const heroContent = document.querySelector('.hero-content');
  const canvas = document.getElementById('ambient-canvas');
  const pointerGlow = document.querySelector('.pointer-glow');
  const terminalForm = document.getElementById('portfolio-terminal-form');
  const terminalInput = document.getElementById('portfolio-terminal-input');
  const terminalOutput = document.getElementById('terminal-output');
  const quoteText = document.getElementById('mr-quote-text');
  const quoteCredit = document.getElementById('mr-quote-credit');
  const desktopClock = document.getElementById('desktop-clock');
  const loginDate = document.getElementById('terminal-login-date');

  if (year) year.textContent = String(new Date().getFullYear());

  // A deliberately limited browser terminal: safe commands, no shell execution.
  if (terminalForm && terminalInput && terminalOutput) {
    const commands = {
      help: 'Available: help, whoami, neofetch, uname, pwd, ls, date, arch, kali, mint, pacman, apt, ip, cat, about, projects, research, book, community, codex, activity, quotes, clear. Browser-only commands; no host shell.',
      whoami: 'flash / independent developer / simulated Linux desktop session',
      uname: 'Linux-style terminal facade · browser runtime · no host operating-system access',
      pwd: '/home/flash',
      ls: 'Desktop  Documents  Downloads  Projects  Tools  Research',
      neofetch: 'OS: FLASH Linux desktop (Arch × Kali × Mint visual profile) · Kernel: browser sandbox · Shell: safe command router · DE: custom Linux-inspired workspace · Host access: none',
      arch: 'Arch Linux visual reference: minimal structure, clear hierarchy and keyboard-oriented workflow.',
      kali: 'Kali Linux visual reference: blue/cyan technical palette and research-workstation presentation.',
      mint: 'Linux Mint visual reference: readable layouts, restrained green accents and approachable navigation.',
      pacman: 'Simulated package manager · no packages are installed or modified by this website.',
      apt: 'Simulated APT command · no packages are installed or modified by this website.',
      ip: 'Network information is not read from the visitor device in this browser demo.',
      cat: 'FLASH Linux-inspired portfolio shell · browser-only simulation · no host filesystem access.',
      'get-computerinfo': 'FLASH Linux portfolio workspace / browser-only presentation shell',
      hostname: 'FLASH-WORKSPACE',
      ver: 'Linux-inspired portfolio interface · not a host OS query',
      date: () => new Date().toString(),
      about: () => { window.location.hash = 'about'; return 'Opening /about'; },
      projects: () => { window.location.hash = 'work'; return 'Opening /work'; },
      research: () => { window.location.hash = 'research'; return 'Opening /research'; },
      book: () => { window.location.hash = 'book'; return 'Opening /book'; },
      community: () => { window.location.hash = 'community'; return 'Opening /community'; },
      activity: () => { window.location.hash = 'activity'; return 'Opening /activity'; },
      quotes: () => { window.location.hash = 'quotes'; return 'Opening /quotes'; },
      codex: () => { window.location.href = 'dossier/'; return 'Opening /dossier/'; },
      clear: null
    };
    const appendTerminalLine = (text, kind) => {
      const line = document.createElement('p');
      line.className = kind || 'mr-terminal-output';
      line.textContent = text;
      terminalOutput.appendChild(line);
      while (terminalOutput.children.length > 64) terminalOutput.removeChild(terminalOutput.firstElementChild);
      terminalOutput.scrollTop = terminalOutput.scrollHeight;
    };
    terminalForm.addEventListener('submit', (event) => {
      event.preventDefault();
      const raw = terminalInput.value.trim();
      if (!raw) return;
      appendTerminalLine('flash@arch:~$ ' + raw, 'mr-terminal-command-line');
      const command = raw.toLowerCase().split(/\s+/)[0];
      if (command === 'clear') {
        terminalOutput.replaceChildren();
      } else if (Object.prototype.hasOwnProperty.call(commands, command)) {
        const response = typeof commands[command] === 'function' ? commands[command]() : commands[command];
        if (response) appendTerminalLine(response, 'mr-terminal-output');
      } else {
        appendTerminalLine('command not found: ' + command + ' · type help', 'mr-terminal-error');
      }
      terminalInput.value = '';
      terminalInput.focus();
    });
  }

  // Compact local clock in the desktop panel.
  const updateDesktopClock = () => {
    const now = new Date();
    if (desktopClock) desktopClock.textContent = new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit', hour12: false }).format(now);
    if (loginDate) loginDate.textContent = new Intl.DateTimeFormat(undefined, { year: 'numeric', month: 'short', day: '2-digit' }).format(now);
  };
  if (desktopClock || loginDate) {
    updateDesktopClock();
    window.setInterval(() => { if (!document.hidden) updateDesktopClock(); }, 30000);
  }

  // Original engineering notes rotate; reduced-motion mode disables the motion.
  if (quoteText && quoteCredit) {
    const quotes = [
      { text: 'Understand the system before changing it.', credit: 'FLASH / ENGINEERING PRINCIPLE' },
      { text: 'A successful patch is not the same as a verified result.', credit: 'FLASH / ENGINEERING METHOD' },
      { text: 'Make the smallest change that proves the hypothesis.', credit: 'FLASH / DEVELOPMENT NOTE' }
    ];
    const quoteButtons = Array.from(document.querySelectorAll('[data-quote-index]'));
    let activeQuote = 0;
    const showQuote = (index) => {
      activeQuote = (index + quotes.length) % quotes.length;
      quoteText.textContent = quotes[activeQuote].text;
      quoteCredit.textContent = quotes[activeQuote].credit;
      const block = quoteText.closest('.mr-quote');
      if (block) {
        block.classList.remove('is-changing');
        void block.offsetWidth;
        block.classList.add('is-changing');
      }
      quoteButtons.forEach((button, buttonIndex) => button.setAttribute('aria-pressed', String(buttonIndex === activeQuote)));
    };
    quoteButtons.forEach((button) => button.addEventListener('click', () => showQuote(Number(button.dataset.quoteIndex) || 0)));
    if (!reducedMotion && quotes.length > 1) {
      window.setInterval(() => {
        if (!document.hidden) showQuote(activeQuote + 1);
      }, 9000);
    }
  }

  const introTypewriter = document.querySelector('[data-typewriter]');
  if (!reducedMotion && introTypewriter) {
    const text = introTypewriter.dataset.typewriter || introTypewriter.textContent;
    introTypewriter.textContent = '';
    let index = 0;
    const typeNext = () => {
      if (document.hidden) { window.setTimeout(typeNext, 250); return; }
      introTypewriter.textContent = text.slice(0, index + 1);
      index += 1;
      if (index < text.length) window.setTimeout(typeNext, 42);
    };
    window.setTimeout(typeNext, 750);
  }

  if (menuButton && nav) {
    const setMenuOpen = (open, returnFocus) => {
      menuButton.setAttribute('aria-expanded', String(open));
      menuButton.setAttribute('aria-label', open ? 'Close navigation' : 'Open navigation');
      nav.classList.toggle('is-open', open);
      if (!open && returnFocus) menuButton.focus();
    };

    menuButton.addEventListener('click', () => {
      setMenuOpen(menuButton.getAttribute('aria-expanded') !== 'true', false);
    });

    nav.querySelectorAll('a').forEach((link) => {
      link.addEventListener('click', () => setMenuOpen(false, false));
    });

    document.addEventListener('keydown', (event) => {
      if (event.key === 'Escape' && menuButton.getAttribute('aria-expanded') === 'true') {
        setMenuOpen(false, true);
      }
    });

    document.addEventListener('pointerdown', (event) => {
      if (menuButton.getAttribute('aria-expanded') !== 'true') return;
      if (nav.contains(event.target) || menuButton.contains(event.target)) return;
      setMenuOpen(false, false);
    });

    window.addEventListener('resize', () => {
      if (window.matchMedia('(min-width: 921px)').matches) setMenuOpen(false, false);
    }, { passive: true });
  }

  const scrollContainer = document.getElementById('main') || document.getElementById('codex-content');
  let scrollFrame = 0;
  const updateScrollEffects = () => {
    const doc = document.documentElement;
    const max = scrollContainer ? scrollContainer.scrollHeight - scrollContainer.clientHeight : doc.scrollHeight - window.innerHeight;
    const position = scrollContainer ? scrollContainer.scrollTop : window.scrollY;
    const ratio = max > 0 ? Math.min(1, Math.max(0, position / max)) : 0;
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
  const scrollTarget = scrollContainer || window;
  scrollTarget.addEventListener('scroll', () => {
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
    }, { root: scrollContainer || null, threshold: 0.1, rootMargin: '0px 0px -32px 0px' });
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
    }, { root: scrollContainer || null, rootMargin: '-22% 0px -65% 0px' });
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
      let heroVisible = !ambientRegion;
      let lastFrameTime = 0;
      const frameInterval = 1000 / 30;
      const pointer = { x: -1000, y: -1000 };
      const count = () => Math.min(64, Math.max(22, Math.round(width / 24)));

      const resize = () => {
        width = window.innerWidth;
        height = window.innerHeight;
        pixelRatio = Math.min(window.devicePixelRatio || 1, 1.35);
        canvas.width = Math.round(width * pixelRatio);
        canvas.height = Math.round(height * pixelRatio);
        canvas.style.width = width + 'px';
        canvas.style.height = height + 'px';
        context.setTransform(pixelRatio, 0, 0, pixelRatio, 0, 0);
        const needed = count();
        particles = Array.from({ length: needed }, () => ({
          x: Math.random() * width,
          y: Math.random() * height,
          vx: (Math.random() - 0.5) * 0.095,
          vy: (Math.random() - 0.5) * 0.095,
          radius: Math.random() * 1.15 + 0.3,
          phase: Math.random() * Math.PI * 2,
          speed: Math.random() * 0.005 + 0.0015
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

          const alpha = 0.2 + (Math.sin(p.phase) + 1) * 0.13;
          context.beginPath();
          context.arc(p.x, p.y, p.radius, 0, Math.PI * 2);
          context.fillStyle = 'rgba(76,84,96,' + alpha.toFixed(3) + ')';
          context.fill();

          const dxPointer = p.x - pointer.x;
          const dyPointer = p.y - pointer.y;
          const pointerDistance = Math.hypot(dxPointer, dyPointer);
          if (pointerDistance < 142) {
            context.beginPath();
            context.moveTo(p.x, p.y);
            context.lineTo(pointer.x, pointer.y);
            context.strokeStyle = 'rgba(92,101,112,' + ((1 - pointerDistance / 142) * 0.075).toFixed(3) + ')';
            context.lineWidth = 0.55;
            context.stroke();
          }

          for (let j = i + 1; j < particles.length; j += 1) {
            const q = particles[j];
            const dx = p.x - q.x;
            const dy = p.y - q.y;
            const distance = Math.sqrt(dx * dx + dy * dy);
            if (distance < 106) {
              context.beginPath();
              context.moveTo(p.x, p.y);
              context.lineTo(q.x, q.y);
              context.strokeStyle = 'rgba(112,121,132,' + ((1 - distance / 106) * 0.058).toFixed(3) + ')';
              context.lineWidth = 0.45;
              context.stroke();
            }
          }
        }
      };

      const canRun = () => !document.hidden && heroVisible;
      const loop = (timestamp) => {
        if (!running) return;
        if (timestamp - lastFrameTime >= frameInterval) {
          lastFrameTime = timestamp;
          draw();
        }
        animationFrame = window.requestAnimationFrame(loop);
      };
      const start = () => {
        if (running || !canRun()) return;
        running = true;
        lastFrameTime = 0;
        animationFrame = window.requestAnimationFrame(loop);
      };
      const stop = () => {
        running = false;
        if (animationFrame) window.cancelAnimationFrame(animationFrame);
        animationFrame = 0;
      };

      resize();
      if (ambientRegion && 'IntersectionObserver' in window) {
        const ambientObserver = new IntersectionObserver((entries) => {
          heroVisible = entries.some((entry) => entry.isIntersecting);
          if (heroVisible) start();
          else stop();
        }, { threshold: 0.02 });
        ambientObserver.observe(ambientRegion);
      } else {
        heroVisible = true;
        start();
      }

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

  // No terminal command is passed to the operating system. This UI is a fixed local demo.

  // ── Public GitHub activity dashboard ──────────────────────────────────
  const activityRoot = document.getElementById('activity');
  if (activityRoot) {
    const activityStatus = document.getElementById('activity-status');
    const activityUpdated = document.getElementById('activity-updated');
    const activityRefresh = document.getElementById('activity-refresh');
    const activityFeed = document.getElementById('activity-feed');
    const activityChart = document.getElementById('activity-chart');
    const activityChartLabels = document.getElementById('activity-chart-labels');
    const activityLanguages = document.getElementById('activity-languages');
    const activityRepositories = document.getElementById('activity-repositories');
    const metricNodes = Array.from(activityRoot.querySelectorAll('[data-activity-value]'));
    const snapshotUrl = new URL('data/activity.json', document.baseURI).toString();
    const refreshDelay = 90000;
    let loadingActivity = false;
    let activityTimer = 0;
    let hasActivitySnapshot = false;

    const setActivityStatus = (message, state) => {
      if (!activityStatus) return;
      activityStatus.textContent = message;
      activityStatus.dataset.state = state || 'neutral';
    };

    const formatNumber = (value) => new Intl.NumberFormat().format(Number(value) || 0);
    const formatDate = (value, options) => {
      const date = new Date(value);
      if (Number.isNaN(date.getTime())) return 'DATE UNAVAILABLE';
      return new Intl.DateTimeFormat(undefined, options || {
        year: 'numeric', month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit'
      }).format(date);
    };

    const animateMetric = (node, target) => {
      const end = Math.max(0, Number(target) || 0);
      const start = Number(node.dataset.lastValue || 0);
      node.dataset.lastValue = String(end);
      if (reducedMotion) {
        node.textContent = formatNumber(end);
        return;
      }
      const duration = 720;
      const started = performance.now();
      const frame = (now) => {
        const progressValue = Math.min(1, (now - started) / duration);
        const eased = 1 - Math.pow(1 - progressValue, 3);
        node.textContent = formatNumber(Math.round(start + (end - start) * eased));
        if (progressValue < 1) window.requestAnimationFrame(frame);
      };
      window.requestAnimationFrame(frame);
    };

    const appendSvgNode = (parent, tag, attributes) => {
      const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
      Object.entries(attributes || {}).forEach(([key, value]) => element.setAttribute(key, String(value)));
      parent.appendChild(element);
      return element;
    };

    const renderActivityChart = (days) => {
      if (!activityChart) return;
      activityChart.replaceChildren();
      const values = Array.isArray(days) ? days.slice(-14) : [];
      if (!values.length) {
        appendSvgNode(activityChart, 'text', {
          x: 360, y: 120, 'text-anchor': 'middle', class: 'activity-chart-empty'
        }).textContent = 'NO PUBLIC EVENTS IN THIS WINDOW';
        return;
      }

      const width = 720;
      const left = 34;
      const right = 690;
      const top = 30;
      const bottom = 194;
      const maximum = Math.max(1, ...values.map((item) => Number(item.events) || 0));
      const points = values.map((item, index) => {
        const x = left + (values.length === 1 ? 0 : (right - left) * index / (values.length - 1));
        const count = Number(item.events) || 0;
        const y = bottom - (count / maximum) * (bottom - top);
        return { x, y, count, date: item.date };
      });

      [0, 0.5, 1].forEach((ratio) => {
        const y = bottom - ratio * (bottom - top);
        appendSvgNode(activityChart, 'line', {
          x1: left, y1: y, x2: right, y2: y, class: 'activity-chart-gridline'
        });
      });

      const defs = appendSvgNode(activityChart, 'defs', {});
      const gradient = appendSvgNode(defs, 'linearGradient', {
        id: 'activity-area-gradient', x1: '0', y1: '0', x2: '0', y2: '1'
      });
      appendSvgNode(gradient, 'stop', { offset: '0%', 'stop-color': '#8d969f', 'stop-opacity': '.24' });
      appendSvgNode(gradient, 'stop', { offset: '100%', 'stop-color': '#8d969f', 'stop-opacity': '0' });

      const linePath = points.map((point, index) => (index ? 'L' : 'M') + point.x.toFixed(2) + ' ' + point.y.toFixed(2)).join(' ');
      const areaPath = linePath + ' L ' + points[points.length - 1].x.toFixed(2) + ' ' + bottom + ' L ' + points[0].x.toFixed(2) + ' ' + bottom + ' Z';
      appendSvgNode(activityChart, 'path', { d: areaPath, class: 'activity-chart-area' });
      appendSvgNode(activityChart, 'path', { d: linePath, class: 'activity-chart-line' });

      points.forEach((point, index) => {
        const circle = appendSvgNode(activityChart, 'circle', {
          cx: point.x, cy: point.y, r: index === points.length - 1 ? 5 : 2.8,
          class: index === points.length - 1 ? 'activity-chart-point is-latest' : 'activity-chart-point'
        });
        const title = appendSvgNode(circle, 'title', {});
        title.textContent = formatDate(point.date, { month: 'short', day: 'numeric' }) + ': ' + point.count + ' public events';
      });

      if (activityChartLabels) {
        activityChartLabels.replaceChildren();
        [0, 3, 6, 9, values.length - 1].forEach((index) => {
          const item = values[Math.min(index, values.length - 1)];
          const label = document.createElement('span');
          label.textContent = formatDate(item.date, { month: 'short', day: 'numeric' }).toUpperCase();
          activityChartLabels.appendChild(label);
        });
      }
      activityChart.setAttribute('aria-label', 'Public GitHub events over fourteen days. ' +
        values.map((item) => item.date + ': ' + (Number(item.events) || 0)).join('; '));
    };

    const safeGithubLink = (candidate, fallback) => {
      try {
        const url = new URL(candidate || fallback);
        if (url.protocol === 'https:' && url.hostname === 'github.com') return url.href;
      } catch (_) {
        // Use the repository URL when a malformed or untrusted link is supplied.
      }
      return fallback;
    };

    const renderActivityFeed = (events) => {
      if (!activityFeed) return;
      activityFeed.replaceChildren();
      const list = Array.isArray(events) ? events.slice(0, 16) : [];
      if (!list.length) {
        const empty = document.createElement('li');
        empty.className = 'activity-empty';
        empty.textContent = 'No public events were returned in the current window.';
        activityFeed.appendChild(empty);
        return;
      }
      list.forEach((event) => {
        const item = document.createElement('li');
        item.className = 'activity-feed-item';
        const marker = document.createElement('span');
        marker.className = 'activity-feed-marker';
        marker.setAttribute('aria-hidden', 'true');
        const body = document.createElement('div');
        body.className = 'activity-feed-body';
        const summary = document.createElement('p');
        summary.className = 'activity-feed-summary';
        summary.textContent = String(event.summary || event.kind || 'Public activity');
        const meta = document.createElement('div');
        meta.className = 'activity-feed-meta';
        const repo = document.createElement('span');
        repo.textContent = String(event.repository || 'GitHub');
        const time = document.createElement('time');
        time.dateTime = String(event.created_at || '');
        time.textContent = formatDate(event.created_at, { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
        meta.append(repo, time);
        const fallback = 'https://github.com/' + String(event.repository || 'flashhez777');
        const link = document.createElement('a');
        link.className = 'activity-feed-link';
        link.href = safeGithubLink(event.url, fallback);
        link.target = '_blank';
        link.rel = 'noreferrer';
        link.setAttribute('aria-label', 'Open ' + String(event.repository || 'GitHub') + ' on GitHub');
        link.textContent = '↗';
        body.append(summary, meta);
        item.append(marker, body, link);
        activityFeed.appendChild(item);
      });
    };

    const renderLanguages = (languages) => {
      if (!activityLanguages) return;
      activityLanguages.replaceChildren();
      const entries = Array.isArray(languages) ? languages.slice(0, 8) : [];
      const maximum = Math.max(1, ...entries.map((item) => Number(item.repositories) || 0));
      if (!entries.length) {
        const empty = document.createElement('p');
        empty.className = 'activity-empty';
        empty.textContent = 'No language metadata is available yet.';
        activityLanguages.appendChild(empty);
        return;
      }
      entries.forEach((entry) => {
        const row = document.createElement('div');
        row.className = 'activity-language-row';
        const label = document.createElement('div');
        label.className = 'activity-language-label';
        const name = document.createElement('span');
        name.textContent = String(entry.name || 'Unknown');
        const count = document.createElement('b');
        count.textContent = formatNumber(entry.repositories);
        label.append(name, count);
        const track = document.createElement('div');
        track.className = 'activity-language-track';
        const bar = document.createElement('span');
        bar.style.width = Math.max(3, (Number(entry.repositories) || 0) / maximum * 100) + '%';
        track.appendChild(bar);
        row.append(label, track);
        activityLanguages.appendChild(row);
      });
    };

    const renderRepositories = (repositories) => {
      if (!activityRepositories) return;
      activityRepositories.replaceChildren();
      const entries = Array.isArray(repositories) ? repositories.slice(0, 8) : [];
      if (!entries.length) {
        const empty = document.createElement('p');
        empty.className = 'activity-empty';
        empty.textContent = 'No public repository metadata is available yet.';
        activityRepositories.appendChild(empty);
        return;
      }
      entries.forEach((repo) => {
        const row = document.createElement('article');
        row.className = 'activity-repository-row';
        const main = document.createElement('div');
        main.className = 'activity-repository-main';
        const link = document.createElement('a');
        link.href = safeGithubLink(repo.url, 'https://github.com/flashhez777');
        link.target = '_blank';
        link.rel = 'noreferrer';
        link.textContent = String(repo.name || repo.full_name || 'Repository');
        const description = document.createElement('p');
        description.textContent = String(repo.description || repo.language || 'Public repository');
        main.append(link, description);
        const stats = document.createElement('span');
        stats.className = 'activity-repository-stars';
        stats.textContent = '★ ' + formatNumber(repo.stars);
        row.append(main, stats);
        activityRepositories.appendChild(row);
      });
    };

    const renderActivity = (snapshot) => {
      if (!snapshot || snapshot.schema_version !== 1 || snapshot.visibility !== 'public_only') {
        throw new Error('The activity snapshot has an unsupported schema or visibility scope.');
      }
      const metrics = snapshot.metrics || {};
      metricNodes.forEach((node) => animateMetric(node, metrics[node.dataset.activityValue]));
      renderActivityChart(snapshot.daily_activity);
      renderActivityFeed(snapshot.recent_events);
      renderLanguages(snapshot.language_repositories);
      renderRepositories(snapshot.top_repositories);

      const generated = new Date(snapshot.generated_at);
      const age = Number.isNaN(generated.getTime()) ? Infinity : Math.max(0, Date.now() - generated.getTime());
      const stale = age > 10 * 60 * 1000;
      const generatedText = Number.isFinite(age) ? formatDate(snapshot.generated_at) : 'TIME UNAVAILABLE';
      if (activityUpdated) activityUpdated.textContent = 'SNAPSHOT / ' + generatedText.toUpperCase();
      setActivityStatus(stale ? 'SNAPSHOT DELAYED / LAST PUBLISHED DATA' : 'PUBLIC TELEMETRY SYNCED', stale ? 'stale' : 'live');
      hasActivitySnapshot = true;
    };

    const loadActivity = async (manual) => {
      if (loadingActivity) return;
      loadingActivity = true;
      if (activityRefresh) activityRefresh.disabled = true;
      try {
        const response = await fetch(snapshotUrl + (snapshotUrl.includes('?') ? '&' : '?') + 'v=' + Date.now(), {
          cache: 'no-store',
          headers: { Accept: 'application/json' }
        });
        if (!response.ok) throw new Error('Snapshot request returned HTTP ' + response.status);
        const snapshot = await response.json();
        renderActivity(snapshot);
      } catch (error) {
        setActivityStatus(hasActivitySnapshot ? 'SYNC UNAVAILABLE / SHOWING LAST SNAPSHOT' : 'PUBLIC TELEMETRY UNAVAILABLE', 'error');
        if (!hasActivitySnapshot && activityFeed) {
          const empty = document.createElement('li');
          empty.className = 'activity-empty';
          empty.textContent = 'The public activity snapshot is not available yet. The dashboard will retry automatically.';
          activityFeed.replaceChildren(empty);
        }
        if (manual) console.warn('FLASH activity refresh failed:', error);
      } finally {
        loadingActivity = false;
        if (activityRefresh) activityRefresh.disabled = false;
      }
    };

    const scheduleActivityRefresh = () => {
      window.clearTimeout(activityTimer);
      if (document.hidden) return;
      activityTimer = window.setTimeout(async () => {
        await loadActivity(false);
        scheduleActivityRefresh();
      }, refreshDelay);
    };

    if (activityRefresh) {
      activityRefresh.addEventListener('click', async () => {
        await loadActivity(true);
        scheduleActivityRefresh();
      });
    }
    document.addEventListener('visibilitychange', () => {
      if (document.hidden) {
        window.clearTimeout(activityTimer);
      } else {
        loadActivity(false);
        scheduleActivityRefresh();
      }
    });
    window.addEventListener('online', () => loadActivity(false), { passive: true });
    loadActivity(false);
    scheduleActivityRefresh();
  }

})();