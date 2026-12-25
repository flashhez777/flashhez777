(() => {
  "use strict";
  const byId=id=>document.getElementById(id);
  const win=byId("portfolio-window"), appsButton=byId("win-start-button"), appsMenu=byId("win-start-menu");
  const panelButton=byId("win-action-button"), quickPanel=byId("win-action-center"), titlebar=byId("window-titlebar");
  const clock=byId("taskbar-clock"), date=byId("taskbar-date"), boot=byId("win-boot-screen");
  const launcher=byId("win-window-launcher"), search=byId("win-start-search");
  const reducedMotion=window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const oledToggle=document.querySelector('[data-ui-toggle="oled"]');
  const themeMeta=document.querySelector('meta[name="theme-color"]');
  const applyOled=enabled=>{document.documentElement.classList.toggle("oled-dark",enabled);oledToggle?.setAttribute("aria-pressed",String(enabled));themeMeta?.setAttribute("content",enabled?"#000000":"#1797d2");try{localStorage.setItem("flash-oled-mode",enabled?"on":"off");}catch(_){}};
  applyOled(document.documentElement.classList.contains("oled-dark"));
  const setExpanded=(button,open)=>button?.setAttribute("aria-expanded",String(open));
  const closePanels=()=>{if(appsMenu)appsMenu.hidden=true;if(quickPanel)quickPanel.hidden=true;setExpanded(appsButton,false);setExpanded(panelButton,false);};
  const showWindow=()=>{win?.classList.remove("is-hidden");launcher?.setAttribute("aria-pressed","true");};
  const openTarget=id=>{const target=document.getElementById(id);if(!target)return;showWindow();closePanels();target.scrollIntoView({behavior:reducedMotion?"auto":"smooth",block:"start"});};
  if(boot){window.setTimeout(()=>boot.classList.add("is-ready"),reducedMotion?0:360);window.setTimeout(()=>boot.remove(),reducedMotion?30:850);}
  appsButton?.addEventListener("click",()=>{const open=!!appsMenu?.hidden;closePanels();if(appsMenu)appsMenu.hidden=!open;setExpanded(appsButton,open);if(open)search?.focus();});
  panelButton?.addEventListener("click",()=>{const open=!!quickPanel?.hidden;closePanels();if(quickPanel)quickPanel.hidden=!open;setExpanded(panelButton,open);});
  document.querySelectorAll("[data-window-target]").forEach(control=>control.addEventListener("click",()=>{const target=control.getAttribute("data-window-target");if(target)openTarget(target);}));
  document.querySelectorAll("[data-window-control]").forEach(control=>control.addEventListener("click",()=>{
    if(!win)return;const action=control.getAttribute("data-window-control");
    if(action==="minimize"||action==="close"){win.classList.add("is-hidden");launcher?.setAttribute("aria-pressed","false");closePanels();}
    else if(action==="maximize"){win.classList.toggle("is-maximized");control.setAttribute("aria-pressed",String(win.classList.contains("is-maximized")));if(win.classList.contains("is-maximized")){win.style.left="";win.style.top="";win.style.right="";}}
  }));
  launcher?.addEventListener("click",()=>{showWindow();closePanels();});
  document.addEventListener("pointerdown",event=>{
    if(appsMenu&&!appsMenu.hidden&&!appsMenu.contains(event.target)&&!appsButton?.contains(event.target)){appsMenu.hidden=true;setExpanded(appsButton,false);}
    if(quickPanel&&!quickPanel.hidden&&!quickPanel.contains(event.target)&&!panelButton?.contains(event.target)){quickPanel.hidden=true;setExpanded(panelButton,false);}
  });
  search?.addEventListener("input",()=>{
    const query=search.value.trim().toLocaleLowerCase();
    document.querySelectorAll(".start-menu-item,.start-tile").forEach(item=>{item.hidden=query.length>0&&!item.textContent.toLocaleLowerCase().includes(query);});
  });
  document.querySelectorAll("[data-ui-toggle]").forEach(control=>control.addEventListener("click",()=>{
    const kind=control.getAttribute("data-ui-toggle");
    if(kind==="motion")document.body.classList.toggle("linux-reduce-motion");
    else if(kind==="contrast")document.body.classList.toggle("linux-high-contrast");
    else if(kind==="oled"){applyOled(!document.documentElement.classList.contains("oled-dark"));return;}
    control.setAttribute("aria-pressed",String(control.getAttribute("aria-pressed")!=="true"));
  }));
  document.addEventListener("keydown",event=>{
    if(event.key==="Escape"){closePanels();const nav=document.querySelector(".primary-nav");if(nav?.classList.contains("is-open")){nav.classList.remove("is-open");document.querySelector(".menu-toggle")?.setAttribute("aria-expanded","false");}}
    if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==="k"&&appsMenu){event.preventDefault();closePanels();appsMenu.hidden=false;setExpanded(appsButton,true);search?.focus();}
  });
  if(titlebar&&win&&window.matchMedia("(pointer:fine)").matches){
    let drag=null;
    titlebar.addEventListener("pointerdown",event=>{if(event.button!==0||event.target.closest("button")||win.classList.contains("is-maximized"))return;const rect=win.getBoundingClientRect();drag={startX:event.clientX,startY:event.clientY,left:rect.left,top:rect.top};titlebar.setPointerCapture(event.pointerId);});
    titlebar.addEventListener("pointermove",event=>{if(!drag)return;const left=Math.max(6,Math.min(window.innerWidth-180,drag.left+event.clientX-drag.startX));const top=Math.max(48,Math.min(window.innerHeight-130,drag.top+event.clientY-drag.startY));win.style.left=left+"px";win.style.top=top+"px";win.style.right="auto";});
    const finishDrag=()=>{drag=null;};titlebar.addEventListener("pointerup",finishDrag);titlebar.addEventListener("pointercancel",finishDrag);titlebar.addEventListener("lostpointercapture",finishDrag);
  }
  const updateClock=()=>{const now=new Date();if(clock)clock.textContent=new Intl.DateTimeFormat(undefined,{hour:"2-digit",minute:"2-digit"}).format(now);if(date)date.textContent=new Intl.DateTimeFormat(undefined,{day:"2-digit",month:"2-digit",year:"numeric"}).format(now);};
  updateClock();window.setInterval(()=>{if(!document.hidden)updateClock();},15000);
})();
