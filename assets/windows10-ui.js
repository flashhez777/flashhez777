(() => {
  const byId = (id) => document.getElementById(id);
  const win = byId('portfolio-window');
  const startButton = byId('win-start-button');
  const startMenu = byId('win-start-menu');
  const actionButton = byId('win-action-button');
  const actionCenter = byId('win-action-center');
  const titlebar = byId('window-titlebar');
  const clock = byId('taskbar-clock');
  const date = byId('taskbar-date');
  const boot = byId('win-boot-screen');
  const launchButton = byId('win-window-launcher');
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const closePanels = () => {
    if (startMenu) startMenu.hidden = true;
    if (actionCenter) actionCenter.hidden = true;
    startButton?.setAttribute('aria-expanded', 'false');
    actionButton?.setAttribute('aria-expanded', 'false');
  };
  const showWindow = () => {
    win?.classList.remove('is-hidden');
    launchButton?.setAttribute('aria-pressed', 'true');
  };
  const openTarget = (id) => {
    const target = document.getElementById(id);
    if (!target || !win) return;
    showWindow();
    closePanels();
    target.scrollIntoView({ behavior: reducedMotion ? 'auto' : 'smooth', block: 'start' });
  };
  if (boot) {
    window.setTimeout(() => boot.classList.add('is-ready'), reducedMotion ? 0 : 520);
    window.setTimeout(() => boot.remove(), reducedMotion ? 30 : 1050);
  }
  startButton?.addEventListener('click', () => {
    const open = !!startMenu?.hidden;
    closePanels();
    if (startMenu) startMenu.hidden = !open;
    startButton.setAttribute('aria-expanded', String(open));
    if (open) byId('win-start-search')?.focus();
  });
  actionButton?.addEventListener('click', () => {
    const open = !!actionCenter?.hidden;
    closePanels();
    if (actionCenter) actionCenter.hidden = !open;
    actionButton.setAttribute('aria-expanded', String(open));
  });
  document.querySelectorAll('[data-window-target]').forEach((button) => {
    button.addEventListener('click', () => openTarget(button.getAttribute('data-window-target')));
  });
  document.querySelectorAll('[data-window-control]').forEach((button) => {
    button.addEventListener('click', () => {
      if (!win) return;
      const action = button.getAttribute('data-window-control');
      if (action === 'minimize' || action === 'close') {
        win.classList.add('is-hidden');
        launchButton?.setAttribute('aria-pressed', 'false');
        closePanels();
      } else if (action === 'maximize') {
        win.classList.toggle('is-maximized');
        button.setAttribute('aria-pressed', String(win.classList.contains('is-maximized')));
        if (win.classList.contains('is-maximized')) { win.style.left = ''; win.style.top = ''; win.style.right = ''; }
      }
    });
  });
  launchButton?.addEventListener('click', () => { showWindow(); closePanels(); });
  document.addEventListener('click', (event) => {
    if (startMenu && !startMenu.hidden && !startMenu.contains(event.target) && !startButton?.contains(event.target)) {
      startMenu.hidden = true; startButton?.setAttribute('aria-expanded', 'false');
    }
    if (actionCenter && !actionCenter.hidden && !actionCenter.contains(event.target) && !actionButton?.contains(event.target)) {
      actionCenter.hidden = true; actionButton?.setAttribute('aria-expanded', 'false');
    }
  });
  const search = byId('win-start-search');
  search?.addEventListener('input', () => {
    const query = search.value.trim().toLowerCase();
    document.querySelectorAll('.start-menu-item').forEach((item) => { item.hidden = query.length > 0 && !item.textContent.toLowerCase().includes(query); });
  });
  document.querySelectorAll('[data-ui-toggle]').forEach((button) => {
    button.addEventListener('click', () => {
      const kind = button.getAttribute('data-ui-toggle');
      if (kind === 'motion') document.body.classList.toggle('win-reduce-motion');
      else if (kind === 'contrast') document.body.classList.toggle('win-high-contrast');
      button.setAttribute('aria-pressed', String(button.getAttribute('aria-pressed') !== 'true'));
    });
  });
  if (titlebar && win && window.matchMedia('(pointer:fine)').matches) {
    let drag = null;
    titlebar.addEventListener('pointerdown', (event) => {
      if (event.button !== 0 || event.target.closest('button') || win.classList.contains('is-maximized')) return;
      const rect = win.getBoundingClientRect();
      drag = { startX: event.clientX, startY: event.clientY, left: rect.left, top: rect.top };
      titlebar.setPointerCapture(event.pointerId);
    });
    titlebar.addEventListener('pointermove', (event) => {
      if (!drag) return;
      const left = Math.max(6, Math.min(window.innerWidth - 180, drag.left + event.clientX - drag.startX));
      const top = Math.max(5, Math.min(window.innerHeight - 130, drag.top + event.clientY - drag.startY));
      win.style.left = left + 'px'; win.style.top = top + 'px'; win.style.right = 'auto';
    });
    const finishDrag = () => { drag = null; };
    titlebar.addEventListener('pointerup', finishDrag);
    titlebar.addEventListener('pointercancel', finishDrag);
    titlebar.addEventListener('lostpointercapture', finishDrag);
  }
  const updateClock = () => {
    const now = new Date();
    if (clock) clock.textContent = new Intl.DateTimeFormat(undefined, { hour: '2-digit', minute: '2-digit' }).format(now);
    if (date) date.textContent = new Intl.DateTimeFormat(undefined, { day: '2-digit', month: '2-digit', year: 'numeric' }).format(now);
  };
  updateClock();
  window.setInterval(() => { if (!document.hidden) updateClock(); }, 15000);
})();