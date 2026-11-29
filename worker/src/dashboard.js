const escapeHTML = (value) => String(value ?? "").replace(/[&<>"']/g, (char) => ({
  "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"
}[char]));

export function dashboardHTML(username = "flashhez777") {
  const safeUsername = escapeHTML(String(username ?? "").toUpperCase());
  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#090909">
  <meta name="description" content="FLASH public GitHub telemetry command environment">
  <title>FLASH / Obsidian Command Environment</title>
  <style>
    :root{color-scheme:dark;--bg:#070707;--panel:#111110;--panel2:#171716;--silver:#e8e5de;--muted:#96938b;--dim:#625f58;--line:#4c4942;--gold:#b39a70;--ok:#d6d3c9;--bad:#b18a72;font-family:Inter,Segoe UI,Arial,sans-serif;background:var(--bg);color:var(--silver);font-synthesis:none;text-rendering:optimizeLegibility}
    *{box-sizing:border-box}
    html{scroll-behavior:smooth}
    body{margin:0;min-height:100vh;overflow-x:hidden;background:radial-gradient(ellipse at 50% -18%,#34322e 0,#171715 27%,#090909 64%,#050505 100%);color:var(--silver)}
    body:before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background:linear-gradient(90deg,transparent 0%,#d9d4c30a 50%,transparent 100%),radial-gradient(ellipse at 50% 34%,#b5a17a0b,transparent 58%)}
    a{color:inherit;text-decoration:none}
    button{font:inherit}
    .atmosphere{position:fixed;inset:0;width:100%;height:100%;z-index:0;pointer-events:none;opacity:.72}
    .grain{position:fixed;inset:0;z-index:10;pointer-events:none;opacity:.12;background-image:url("data:image/svg+xml,%3Csvg viewBox='0 0 180 180' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='.82' numOctaves='3' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='.16'/%3E%3C/svg%3E")}
    .shell{width:min(1460px,calc(100% - 48px));margin:0 auto;position:relative;z-index:1}
    .topbar{height:74px;display:flex;align-items:center;justify-content:space-between;border-bottom:1px solid #ffffff19;gap:20px}
    .brand{display:flex;align-items:center;gap:13px;font-size:11px;letter-spacing:.24em;font-weight:700}
    .brand-mark{width:30px;height:30px;display:grid;place-items:center;border:1px solid #d5d0c466;transform:rotate(45deg);box-shadow:0 0 22px #d5d0c414}
    .brand-mark span{transform:rotate(-45deg);font:17px Georgia,serif;color:#f0ede6}
    .topnav{display:flex;align-items:center;gap:24px;color:var(--muted);font-size:9px;letter-spacing:.18em}
    .topnav a{transition:color .2s ease}
    .topnav a:hover{color:#fff}
    .top-actions{display:flex;align-items:center;gap:12px}
    .chip{display:inline-flex;align-items:center;gap:8px;padding:8px 11px;border:1px solid #6f6b624f;border-radius:999px;background:#ffffff06;color:#c9c5bb;font-size:9px;letter-spacing:.15em;white-space:nowrap}
    .led{width:6px;height:6px;border-radius:50%;background:var(--gold);box-shadow:0 0 12px currentColor;animation:ledPulse 2.4s ease-in-out infinite}
    @keyframes ledPulse{50%{opacity:.35;box-shadow:0 0 2px currentColor}}
    .refresh{border:1px solid #a9a39766;border-radius:999px;padding:9px 13px;background:linear-gradient(135deg,#ffffff14,#ffffff03);color:#e4e1d9;font-size:9px;letter-spacing:.14em;cursor:pointer;transition:background .2s,border-color .2s,transform .2s}
    .refresh:hover{background:#ffffff18;border-color:#e4e0d5;transform:translateY(-1px)}
    .hero{min-height:340px;display:grid;grid-template-columns:1.04fr .96fr;align-items:center;position:relative;border-bottom:1px solid #ffffff18;isolation:isolate;perspective:1200px}
    .hero:after{content:"";position:absolute;left:0;right:0;bottom:-1px;height:1px;background:linear-gradient(90deg,transparent,#d8d2c288 50%,transparent);opacity:.7}
    .hero-copy{padding:42px 0 45px;position:relative;z-index:2;transform:translate3d(var(--px,0),var(--py,0),0);transition:transform .35s ease-out}
    .kicker{display:flex;align-items:center;gap:12px;color:#b1aca1;font-size:9px;letter-spacing:.34em}
    .kicker:before{content:"";width:34px;height:1px;background:linear-gradient(90deg,var(--gold),transparent)}
    h1{font:clamp(54px,8.5vw,116px)/.86 Georgia,'Times New Roman',serif;letter-spacing:.075em;font-weight:400;margin:26px 0 17px;color:#f1eee8;text-shadow:0 9px 44px #e6dfcc20}
    .hero-sub{font-size:clamp(12px,1.3vw,16px);letter-spacing:.34em;color:#aaa69d;text-transform:uppercase}
    .hero-description{max-width:530px;margin:21px 0 0;color:#88857d;font-size:12px;line-height:1.9;letter-spacing:.035em}
    .hero-meta{display:flex;gap:24px;margin-top:27px;color:#aaa69e;font-size:9px;letter-spacing:.17em;flex-wrap:wrap}
    .hero-meta span{display:flex;gap:8px;align-items:center}
    .hero-meta b{color:#e5e1d8;font-weight:500}
    .relic-stage{height:315px;position:relative;display:grid;place-items:center;transform-style:preserve-3d;transform:translate3d(var(--mx,0),var(--my,0),0) rotateY(var(--ry,0)) rotateX(var(--rx,0));transition:transform .45s cubic-bezier(.2,.7,.2,1)}
    .relic-glow{position:absolute;width:min(34vw,390px);aspect-ratio:1;border-radius:50%;background:radial-gradient(circle,#d2c7af1a 0,#a79a7b0b 36%,transparent 70%);filter:blur(10px)}
    .relic{width:min(31vw,330px);aspect-ratio:1;position:relative;transform:translateZ(42px);filter:drop-shadow(0 26px 35px #000b)}
    .relic svg{width:100%;height:100%;overflow:visible}
    .relic-ring{fill:none;stroke:#d9d4c7;stroke-opacity:.56;stroke-width:1}
    .relic-ring.soft{stroke:#b3a17e;stroke-opacity:.35;stroke-dasharray:3 10}
    .relic-core{fill:url(#coreFill);stroke:#f0e9d8;stroke-opacity:.8;stroke-width:1}
    .relic-beam{stroke:#eee7d9;stroke-opacity:.65;stroke-width:1}
    .relic-label{position:absolute;right:0;bottom:22px;color:#827e73;font-size:8px;letter-spacing:.22em;text-align:right}
    .hero-coordinates{position:absolute;left:0;right:0;bottom:14px;display:flex;justify-content:space-between;color:#5f5c55;font:8px Consolas,monospace;letter-spacing:.14em}
    .metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;padding:21px 0}
    .metric{position:relative;min-height:118px;padding:18px 19px;border:1px solid #77716648;border-radius:3px;background:linear-gradient(135deg,#ffffff0d,#ffffff02 65%),linear-gradient(150deg,#1d1c19,#0c0c0b 75%);box-shadow:0 18px 40px #0007,inset 0 1px #ffffff12;overflow:hidden;transform-style:preserve-3d;transition:border-color .28s,box-shadow .28s,transform .28s}
    .metric:before{content:"";position:absolute;inset:0;background:linear-gradient(115deg,transparent 15%,#f2eadc12 47%,transparent 78%);transform:translateX(-130%);transition:transform .8s ease}
    .metric:hover:before{transform:translateX(130%)}
    .metric:hover{border-color:#b9b1a0a8;box-shadow:0 22px 50px #000a,inset 0 1px #ffffff28}
    .metric-head{display:flex;justify-content:space-between;align-items:center;color:#8f8b81;font-size:8px;letter-spacing:.19em}
    .metric-icon{color:#c3b9a2;font-size:13px}
    .metric-value{font:37px/1 Georgia,serif;color:#eeeae2;margin:16px 0 8px;letter-spacing:.02em;text-shadow:0 0 22px #e4dcc522}
    .metric-foot{font-size:8px;color:#716e66;letter-spacing:.16em}
    .section-head{display:flex;justify-content:space-between;align-items:center;gap:15px;margin-bottom:16px}
    .section-title{font:19px Georgia,serif;color:#e5e0d6;letter-spacing:.07em;margin:0}
    .section-code{color:#77736a;font:8px Consolas,monospace;letter-spacing:.15em}
    .workspace{display:grid;grid-template-columns:minmax(0,1.42fr) minmax(320px,.78fr);gap:13px}
    .surface{position:relative;overflow:hidden;border:1px solid #6d685d52;border-radius:4px;background:linear-gradient(145deg,#191916ed,#0d0d0cf5 70%);box-shadow:0 22px 58px #0009,inset 0 1px #ffffff11}
    .surface:before{content:"";position:absolute;left:18px;right:18px;top:0;height:1px;background:linear-gradient(90deg,transparent,#d9d1c17d,transparent)}
    .surface-pad{padding:19px}
    .map-head{display:flex;align-items:center;justify-content:space-between;gap:12px;margin-bottom:4px}
    .map-state{color:#a7a196;font:8px Consolas,monospace;letter-spacing:.13em}
    .map-wrap{position:relative;min-height:295px;background:radial-gradient(ellipse at 50% 48%,#b5a17a12,transparent 54%),linear-gradient(180deg,#ffffff02,transparent);overflow:hidden}
    .map-wrap:after{content:"";position:absolute;inset:0;pointer-events:none;background:linear-gradient(transparent 49.8%,#ffffff0b 50%,transparent 50.2%),linear-gradient(90deg,transparent 49.8%,#ffffff08 50%,transparent 50.2%);opacity:.32}
    #topology{display:block;width:100%;height:295px;position:relative;z-index:1}
    .topo-grid{stroke:#c8c0ae;stroke-opacity:.08;stroke-width:1;stroke-dasharray:2 9}
    .topo-link{stroke:#a99b7d;stroke-opacity:.48;stroke-width:1.25;fill:none}
    .topo-link.active{stroke:#e3ddcf;stroke-opacity:.8;stroke-dasharray:4 8;animation:flow 8s linear infinite}
    @keyframes flow{to{stroke-dashoffset:-96}}
    .topo-node{fill:#151512;stroke:#c7bca4;stroke-width:1.2}
    .topo-node.primary{fill:#d7cfbd;stroke:#f2ecdf;stroke-width:1.5}
    .topo-node.remote{stroke:#a99a78}
    .topo-caption{fill:#dad5ca;font:10px Consolas,monospace;letter-spacing:1.3px}
    .topo-sub{fill:#77736a;font:8px Consolas,monospace;letter-spacing:1px}
    .map-legend{display:flex;gap:18px;flex-wrap:wrap;padding-top:13px;border-top:1px solid #ffffff12;color:#77736b;font-size:8px;letter-spacing:.15em}
    .legend-item{display:flex;align-items:center;gap:7px}.legend-dot{width:6px;height:6px;border-radius:50%;background:#c9c2b2;box-shadow:0 0 9px #c9c2b288}.legend-dot.remote{background:#a28b66}
    .side-stack{display:grid;grid-template-rows:auto 1fr;gap:13px}
    .health-grid{display:grid;grid-template-columns:1fr 1fr;gap:9px}
    .health-cell{padding:13px;border:1px solid #ffffff15;background:#ffffff04;min-height:73px}
    .health-label{color:#827e75;font-size:8px;letter-spacing:.15em}
    .health-value{margin-top:11px;color:#e5e0d6;font:15px Georgia,serif}
    .health-value.small{font:10px Consolas,monospace;letter-spacing:.04em}
    .chart-panel{margin-top:13px}
    .chart-wrap{height:210px;position:relative}
    #history-chart{width:100%;height:100%;display:block}
    .chart-legend{display:flex;gap:18px;color:#8e897f;font-size:8px;letter-spacing:.13em}
    .chart-legend span{display:flex;align-items:center;gap:7px}.chart-line{width:18px;height:2px;background:#d9d4c9}.chart-line.secondary{background:#a38b67}
    .event-list{display:grid;gap:8px;max-height:286px;overflow:auto;padding-right:4px}
    .event-row{display:grid;grid-template-columns:26px 1fr;gap:10px;padding:10px;border:1px solid #ffffff12;background:linear-gradient(90deg,#ffffff08,#ffffff02);transition:border-color .2s,transform .2s}
    .event-row:hover{border-color:#a9a08c88;transform:translateX(2px)}
    .event-index{font:9px Consolas,monospace;color:#a38e6b;padding-top:2px}
    .event-main strong{display:block;color:#ddd8ce;font-size:10px;font-weight:500;line-height:1.5}
    .event-main small{display:block;color:#77736a;font:8px Consolas,monospace;margin-top:6px;letter-spacing:.04em}
    .event-link{display:inline-block;margin-top:5px;color:#bdb5a5;font-size:8px;letter-spacing:.12em;border-bottom:1px solid #a99a7866}
    .empty{color:#77736a;font-size:10px;line-height:1.8;padding:18px 4px}
    .footer{display:flex;justify-content:space-between;gap:14px;flex-wrap:wrap;border-top:1px solid #ffffff1a;padding:17px 0 25px;margin-top:16px;color:#68655d;font:8px Consolas,monospace;letter-spacing:.12em}
    .footer b{color:#aaa497;font-weight:400}
    .scanline{position:fixed;left:0;right:0;top:-2px;height:1px;z-index:9;pointer-events:none;background:linear-gradient(90deg,transparent,#d9d1c277,transparent);box-shadow:0 0 14px #cfc5ac77;animation:scan 13s linear infinite}
    @keyframes scan{to{top:100vh}}
    @media(max-width:980px){.hero{grid-template-columns:1.1fr .9fr}.workspace{grid-template-columns:1fr}.side-stack{grid-template-columns:1fr 1fr;grid-template-rows:auto}.metrics{gap:9px}.metric{padding:15px}}
    @media(max-width:680px){.shell{width:min(100% - 28px,560px)}.topbar{height:62px}.topnav{display:none}.brand{font-size:9px}.chip{padding:7px 9px}.refresh{padding:8px 10px}.hero{grid-template-columns:1fr;min-height:0}.hero-copy{padding:36px 0 12px}.hero-description{max-width:450px}.relic-stage{height:205px;margin-top:-3px}.relic{width:190px}.relic-label{right:12px;bottom:15px}.hero-coordinates{bottom:8px}.metrics{grid-template-columns:repeat(2,minmax(0,1fr));padding:15px 0}.metric{min-height:108px;padding:14px}.metric-value{font-size:32px}.side-stack{grid-template-columns:1fr}.map-wrap{min-height:240px}#topology{height:240px}.surface-pad{padding:15px}.section-title{font-size:17px}.footer{font-size:7px}}
    @media(max-width:390px){.brand{letter-spacing:.12em}.top-actions{gap:6px}.chip{font-size:7px}.refresh{font-size:7px}.metric-value{font-size:28px}.hero-meta{gap:12px}}
    @media(prefers-reduced-motion:reduce){*,*:before,*:after{animation-duration:.01ms!important;animation-iteration-count:1!important;transition-duration:.01ms!important;scroll-behavior:auto!important}}
  </style>
</head>
<body>
  <canvas class="atmosphere" id="atmosphere" aria-hidden="true"></canvas>
  <div class="grain" aria-hidden="true"></div><div class="scanline" aria-hidden="true"></div>
  <div class="shell">
    <header class="topbar">
      <a class="brand" href="/" aria-label="FLASH command environment home"><span class="brand-mark"><span>F</span></span><span>FLASH / SYSTEMS</span></a>
      <nav class="topnav" aria-label="Telemetry navigation">
        <a href="#overview">OVERVIEW</a><a href="#network">NETWORK</a><a href="#activity">ACTIVITY</a>
        <a href="/api/v1/telemetry">API</a><a href="/health">HEALTH</a>
      </nav>
      <div class="top-actions">
        <span class="chip"><i class="led" id="status-led"></i><span id="status">INITIALIZING</span></span>
        <button class="refresh" id="refresh-now" type="button">REFRESH VIEW ↗</button>
      </div>
    </header>

    <main>
      <section class="hero" id="overview">
        <div class="hero-copy">
          <div class="kicker">OBSIDIAN COMMAND ENVIRONMENT / 001</div>
          <h1>FLASH</h1>
          <div class="hero-sub">Observe. Engineer. Evolve.</div>
          <p class="hero-description">A cinematic telemetry environment for public GitHub signals, repository activity, and distributed node health. Built for clarity under motion.</p>
          <div class="hero-meta">
            <span>OPERATOR <b>@@USERNAME@@</b></span>
            <span>COLLECTION <b>60 SEC TARGET</b></span>
            <span>VIEWPORT <b>LIVE</b></span>
          </div>
        </div>
        <div class="relic-stage" id="relic-stage" aria-hidden="true">
          <div class="relic-glow"></div>
          <div class="relic">
            <svg viewBox="0 0 420 420" role="presentation">
              <defs>
                <radialGradient id="coreFill"><stop stop-color="#f0eadc" stop-opacity=".85"/><stop offset=".18" stop-color="#b9a98a" stop-opacity=".27"/><stop offset="1" stop-color="#0b0b0a" stop-opacity="0"/></radialGradient>
                <linearGradient id="ringLine" x1="0" x2="1" y1="0" y2="1"><stop stop-color="#eee8d8" stop-opacity=".85"/><stop offset=".5" stop-color="#8e8067" stop-opacity=".2"/><stop offset="1" stop-color="#e6dfcf" stop-opacity=".7"/></linearGradient>
                <filter id="orbBlur"><feGaussianBlur stdDeviation="9"/></filter>
              </defs>
              <circle cx="210" cy="210" r="151" class="relic-ring soft"><animateTransform attributeName="transform" type="rotate" from="0 210 210" to="360 210 210" dur="70s" repeatCount="indefinite"/></circle>
              <ellipse cx="210" cy="210" rx="176" ry="76" class="relic-ring" transform="rotate(-34 210 210)"><animateTransform attributeName="transform" additive="sum" type="rotate" from="0 210 210" to="-360 210 210" dur="48s" repeatCount="indefinite"/></ellipse>
              <ellipse cx="210" cy="210" rx="176" ry="76" class="relic-ring soft" transform="rotate(42 210 210)"/>
              <circle cx="210" cy="210" r="83" fill="#d7c6a0" opacity=".11" filter="url(#orbBlur)"/>
              <circle cx="210" cy="210" r="65" class="relic-core"/>
              <circle cx="210" cy="210" r="31" fill="none" stroke="url(#ringLine)" stroke-width="1.2"/>
              <path d="M210 108V175 M210 245V312 M108 210H175 M245 210H312 M138 138L180 180 M240 240L282 282 M282 138L240 180 M180 240L138 282" class="relic-beam"/>
              <path d="M210 153L224 196L267 210L224 224L210 267L196 224L153 210L196 196Z" fill="#ded5c0" fill-opacity=".09" stroke="#e2d9c8" stroke-opacity=".62"/>
              <circle cx="210" cy="210" r="5" fill="#f3eddf"><animate attributeName="opacity" values=".4;1;.4" dur="3.5s" repeatCount="indefinite"/></circle>
              <circle cx="210" cy="59" r="3" fill="#e1d5bb"/><circle cx="362" cy="210" r="2.5" fill="#b9a47e"/><circle cx="58" cy="210" r="2" fill="#d9d1bf"/>
            </svg>
          </div>
          <div class="relic-label">CORE REACTOR<br>TELEMETRY / ONLINE</div>
        </div>
        <div class="hero-coordinates"><span>FIG. 01 — SIGNAL SPACE</span><span>UTC / AUTO-REFRESH</span><span>GITHUB PUBLIC DATA</span></div>
      </section>

      <section class="metrics" aria-label="GitHub profile metrics">
        <article class="metric"><div class="metric-head"><span>FOLLOWERS</span><span class="metric-icon">◇</span></div><div class="metric-value" id="followers">—</div><div class="metric-foot">PUBLIC PROFILE</div></article>
        <article class="metric"><div class="metric-head"><span>REPOSITORIES</span><span class="metric-icon">⌘</span></div><div class="metric-value" id="repos">—</div><div class="metric-foot">PUBLIC PROFILE TOTAL</div></article>
        <article class="metric"><div class="metric-head"><span>STARS</span><span class="metric-icon">✧</span></div><div class="metric-value" id="stars">—</div><div class="metric-foot">OWNED PUBLIC REPOSITORIES</div></article>
        <article class="metric"><div class="metric-head"><span>FORKS</span><span class="metric-icon">⟡</span></div><div class="metric-value" id="forks">—</div><div class="metric-foot">OWNED PUBLIC REPOSITORIES</div></article>
      </section>

      <section class="workspace" id="network">
        <article class="surface">
          <div class="surface-pad">
            <div class="map-head">
              <div><div class="section-title">Network / System Topology</div><div class="section-code" style="margin-top:7px">EDGE ROUTES · LOGICAL ARCHITECTURE + FEDERATED PEERS</div></div>
              <span class="map-state" id="map-state">MESH INITIALIZING</span>
            </div>
          </div>
          <div class="map-wrap">
            <svg id="topology" viewBox="0 0 960 340" role="img" aria-label="Live telemetry architecture and authenticated federation peers">
              <defs>
                <radialGradient id="nodeGlow"><stop stop-color="#e4d7b8" stop-opacity=".28"/><stop offset="1" stop-color="#e4d7b8" stop-opacity="0"/></radialGradient>
                <filter id="nodeShadow"><feGaussianBlur stdDeviation="4"/></filter>
              </defs>
              <g class="topo-grid"><path d="M0 85H960M0 170H960M0 255H960M160 0V340M320 0V340M480 0V340M640 0V340M800 0V340"/></g>
              <g id="topology-links"></g><g id="topology-nodes"></g>
            </svg>
          </div>
          <div class="surface-pad"><div class="map-legend"><span class="legend-item"><i class="legend-dot"></i>LOCAL SERVICE ROUTE</span><span class="legend-item"><i class="legend-dot remote"></i>AUTHENTICATED PEER</span><span class="legend-item">LINES = LOGICAL DATA PATH</span></div></div>
        </article>

        <div class="side-stack">
          <article class="surface surface-pad">
            <div class="section-head"><h2 class="section-title">System Integrity</h2><span class="section-code">HEALTH / 02</span></div>
            <div class="health-grid">
              <div class="health-cell"><div class="health-label">SERVICE STATE</div><div class="health-value" id="service-state">WAITING</div></div>
              <div class="health-cell"><div class="health-label">LAST SUCCESS</div><div class="health-value small" id="last-success">—</div></div>
              <div class="health-cell"><div class="health-label">FEDERATED NODES</div><div class="health-value" id="node-count">0</div></div>
              <div class="health-cell"><div class="health-label">PENDING EVENTS</div><div class="health-value" id="pending-count">0</div></div>
            </div>
          </article>
          <article class="surface surface-pad">
            <div class="section-head"><h2 class="section-title">Activity Pulse</h2><span class="section-code">ROLLING 7D</span></div>
            <div class="health-grid">
              <div class="health-cell"><div class="health-label">PUSH EVENTS</div><div class="health-value" id="push-count">—</div></div>
              <div class="health-cell"><div class="health-label">TOTAL EVENTS</div><div class="health-value" id="event-count">—</div></div>
              <div class="health-cell"><div class="health-label">LAST EVENT</div><div class="health-value small" id="last-event">NO SIGNAL</div></div>
              <div class="health-cell"><div class="health-label">VIEW REFRESH</div><div class="health-value small" id="view-refresh">CONNECTING</div></div>
            </div>
          </article>
        </div>
      </section>

      <section class="workspace chart-panel" id="activity">
        <article class="surface surface-pad">
          <div class="section-head"><div><h2 class="section-title">Signal History</h2><div class="section-code" style="margin-top:7px">RECORDED SNAPSHOTS · LAST 36 COLLECTIONS</div></div><div class="chart-legend"><span><i class="chart-line"></i>EVENTS / 7D</span><span><i class="chart-line secondary"></i>PUSHES / 7D</span></div></div>
          <div class="chart-wrap"><canvas id="history-chart" role="img" aria-label="Historical GitHub activity trend chart"></canvas></div>
        </article>
        <article class="surface surface-pad">
          <div class="section-head"><h2 class="section-title">Event Stream</h2><span class="section-code">LATEST SIGNALS</span></div>
          <div class="event-list" id="feed" aria-live="polite"><div class="empty">Awaiting first authenticated telemetry response…</div></div>
        </article>
      </section>
    </main>

    <footer class="footer">
      <span>OPERATOR <b>@@USERNAME@@</b></span><span>WORKER POLL TARGET <b>60 SEC</b></span><span>VIEW REFRESH <b>5 SEC</b></span><span>SQLITE-COMPATIBLE D1 · PUBLIC DATA ONLY</span>
    </footer>
  </div>

  <script>
    (() => {
      "use strict";
      const $ = (id) => document.getElementById(id);
      const number = (value) => Number(value || 0).toLocaleString();
      const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      let busy = false;
      let lastHistory = 0;
      let latestSnapshot = null;

      function setText(id, value) { const node = $(id); if (node) node.textContent = value == null ? "—" : String(value); }
      function safeDate(value) {
        const date = new Date(value);
        return Number.isNaN(date.getTime()) ? "TIME UNKNOWN" : date.toLocaleString();
      }
      function create(tag, className, value) {
        const node = document.createElement(tag);
        if (className) node.className = className;
        if (value !== undefined) node.textContent = value;
        return node;
      }

      function renderMetrics(data) {
        const snapshot = data.snapshot || {};
        const profile = snapshot.profile || {};
        const repos = snapshot.repositories || {};
        const activity = snapshot.activity || {};
        const service = data.service || {};
        const federation = service.federation || {};
        setText("followers", number(profile.followers));
        setText("repos", number(profile.public_repositories));
        setText("stars", number(repos.stars));
        setText("forks", number(repos.forks));
        setText("push-count", number(activity.pushes_7d));
        setText("event-count", number(activity.events_7d));
        setText("node-count", number(federation.known_nodes));
        setText("pending-count", number(federation.pending_events));
        setText("service-state", String(service.status || "WAITING").toUpperCase());
        setText("last-success", service.last_successful_sync ? safeDate(service.last_successful_sync) : "NOT YET");
        setText("last-event", activity.latest ? safeDate(activity.latest.created_at) : "NO SIGNAL");
        setText("view-refresh", new Date().toLocaleTimeString());
        const state = String(service.status || "waiting").toUpperCase();
        setText("status", state);
        $("status-led").style.background = service.status === "healthy" ? "#d6d3c9" : "#b18a72";
        $("status-led").style.color = service.status === "healthy" ? "#d6d3c9" : "#b18a72";
        setText("map-state", number(federation.known_nodes) + " PEER NODES / " + String(federation.status || "DISABLED").toUpperCase());
        latestSnapshot = snapshot;
        renderEvents(data.events || []);
        renderTopology(federation);
      }

      function renderEvents(events) {
        const feed = $("feed");
        feed.replaceChildren();
        const rows = events.slice(0, 9);
        if (!rows.length) {
          feed.append(create("div", "empty", "No public events have been recorded yet."));
          return;
        }
        rows.forEach((event, index) => {
          const row = create("article", "event-row");
          row.append(create("span", "event-index", String(index + 1).padStart(2, "0")));
          const main = create("div", "event-main");
          main.append(create("strong", "", event.summary || event.event_type || "Repository event"));
          main.append(create("small", "", (event.repository || "UNKNOWN REPOSITORY") + "  /  " + (event.actor ? "@" + event.actor : "SYSTEM") + "  /  " + safeDate(event.created_at)));
          if (typeof event.url === "string" && event.url.startsWith("https://")) {
            try {
              const parsed = new URL(event.url);
              if (parsed.protocol === "https:") {
                const link = create("a", "event-link", "INSPECT SOURCE ↗");
                link.href = parsed.href;
                link.target = "_blank";
                link.rel = "noopener noreferrer";
                main.append(link);
              }
            } catch (_) {}
          }
          row.append(main);
          feed.append(row);
        });
      }

      function svgElement(tag, attributes, parent) {
        const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
        Object.entries(attributes || {}).forEach(([key, value]) => node.setAttribute(key, String(value)));
        if (parent) parent.append(node);
        return node;
      }

      function renderTopology(federation) {
        const links = $("topology-links");
        const nodes = $("topology-nodes");
        links.replaceChildren();
        nodes.replaceChildren();
        const center = { x: 480, y: 170 };
        const left = { x: 205, y: 170, label: "GITHUB API", sub: "PUBLIC SIGNAL" };
        const right = { x: 755, y: 170, label: "D1 / SQLITE", sub: "DURABLE STORE" };
        const peerRows = (federation.nodes || []).slice(0, 6);
        const points = peerRows.map((peer, index) => {
          const count = Math.max(1, peerRows.length);
          const x = 340 + (count === 1 ? 0 : index * (280 / (count - 1)));
          return { x, y: 260, label: String(peer.node_id || "REMOTE NODE").slice(0, 20), sub: String(peer.status || "unknown").toUpperCase() + " / " + number(peer.events_received) + " EVENTS", remote: true };
        });
        [[left.x, left.y, center.x, center.y], [center.x, center.y, right.x, right.y]].forEach((coords) => {
          svgElement("path", { d: "M " + coords[0] + " " + coords[1] + " Q " + ((coords[0] + coords[2]) / 2) + " " + (Math.min(coords[1], coords[3]) - 58) + " " + coords[2] + " " + coords[3], class: "topo-link active" }, links);
        });
        points.forEach((point) => {
          svgElement("path", { d: "M " + center.x + " " + (center.y + 32) + " Q " + point.x + " 240 " + point.x + " " + (point.y - 20), class: "topo-link active" }, links);
        });

        function node(point, primary) {
          const group = svgElement("g", { transform: "translate(" + point.x + " " + point.y + ")" }, nodes);
          svgElement("circle", { r: primary ? 40 : 29, fill: "url(#nodeGlow)" }, group);
          svgElement("circle", { r: primary ? 18 : 12, class: "topo-node" + (primary ? " primary" : point.remote ? " remote" : "") }, group);
          if (primary) {
            svgElement("circle", { r: 27, fill: "none", stroke: "#d8ceb9", "stroke-opacity": ".42", "stroke-dasharray": "2 6" }, group);
          }
          svgElement("text", { x: 0, y: primary ? 59 : 48, "text-anchor": "middle", class: "topo-caption" }, group).textContent = point.label;
          svgElement("text", { x: 0, y: primary ? 73 : 61, "text-anchor": "middle", class: "topo-sub" }, group).textContent = point.sub;
        }
        node({ ...left }, false);
        node({ x: center.x, y: center.y, label: "EDGE CORE", sub: "FLASH / PRIMARY" }, true);
        node({ ...right }, false);
        if (points.length) points.forEach((point) => node(point, false));
        else {
          const empty = svgElement("g", { transform: "translate(480 292)" }, nodes);
          svgElement("circle", { r: 18, fill: "none", stroke: "#918875", "stroke-opacity": ".4", "stroke-dasharray": "3 5" }, empty);
          svgElement("text", { x: 0, y: 35, "text-anchor": "middle", class: "topo-sub" }, empty).textContent = "NO REMOTE PEERS CONFIGURED";
        }
      }

      function drawHistory(rows) {
        const canvas = $("history-chart");
        const rect = canvas.getBoundingClientRect();
        const ratio = Math.min(window.devicePixelRatio || 1, 2);
        const width = Math.max(300, rect.width);
        const height = Math.max(150, rect.height);
        canvas.width = Math.round(width * ratio);
        canvas.height = Math.round(height * ratio);
        const context = canvas.getContext("2d");
        if (!context) return;
        context.scale(ratio, ratio);
        context.clearRect(0, 0, width, height);
        const pad = { left: 34, right: 12, top: 16, bottom: 25 };
        const plotW = width - pad.left - pad.right;
        const plotH = height - pad.top - pad.bottom;
        for (let i = 0; i <= 4; i++) {
          const y = pad.top + (plotH * i / 4);
          context.strokeStyle = "rgba(225,219,207,.10)";
          context.lineWidth = 1;
          context.beginPath(); context.moveTo(pad.left, y); context.lineTo(width - pad.right, y); context.stroke();
        }
        if (!rows.length) {
          context.fillStyle = "#77736a";
          context.font = "10px Consolas,monospace";
          context.fillText("NO HISTORICAL SNAPSHOTS", pad.left, height / 2);
          return;
        }
        const events = rows.map((row) => Number(row.events_7d || 0));
        const pushes = rows.map((row) => Number(row.pushes_7d || 0));
        const max = Math.max(1, ...events, ...pushes) * 1.15;
        const point = (index, value) => ({ x: pad.left + (rows.length === 1 ? plotW / 2 : plotW * index / (rows.length - 1)), y: pad.top + plotH - (value / max) * plotH });
        function line(values, stroke, fill) {
          const points = values.map((value, index) => point(index, value));
          context.beginPath();
          points.forEach((p, index) => index ? context.lineTo(p.x, p.y) : context.moveTo(p.x, p.y));
          context.strokeStyle = stroke; context.lineWidth = 1.8; context.shadowColor = stroke; context.shadowBlur = 9; context.stroke(); context.shadowBlur = 0;
          if (fill) {
            context.lineTo(points[points.length - 1].x, pad.top + plotH);
            context.lineTo(points[0].x, pad.top + plotH);
            context.closePath();
            const gradient = context.createLinearGradient(0, pad.top, 0, pad.top + plotH);
            gradient.addColorStop(0, fill); gradient.addColorStop(1, "rgba(190,180,158,0)");
            context.fillStyle = gradient; context.fill();
          }
        }
        line(events, "#d5d0c4", "rgba(213,208,196,.14)");
        line(pushes, "#a38b67", null);
        context.fillStyle = "#77736a"; context.font = "8px Consolas,monospace";
        context.fillText("OLDER", pad.left, height - 7);
        context.textAlign = "right"; context.fillText("LATEST", width - pad.right, height - 7);
      }

      async function refreshHistory() {
        try {
          const response = await fetch("/api/v1/history?limit=36", { cache: "no-store" });
          if (!response.ok) throw new Error("History endpoint unavailable");
          const payload = await response.json();
          drawHistory(payload.history || []);
          lastHistory = Date.now();
        } catch (_) {
          drawHistory([]);
          lastHistory = Date.now();
        }
      }

      async function refresh() {
        if (busy || document.visibilityState === "hidden") return;
        busy = true;
        try {
          const response = await fetch("/api/v1/telemetry", { cache: "no-store" });
          if (!response.ok) throw new Error("Telemetry endpoint returned " + response.status);
          const payload = await response.json();
          renderMetrics(payload);
          if (!lastHistory || Date.now() - lastHistory > 30000) await refreshHistory();
        } catch (_) {
          setText("status", "DEGRADED / RETRYING");
          setText("service-state", "RETRYING");
          $("status-led").style.background = "#b18a72";
        } finally {
          busy = false;
        }
      }

      function initAtmosphere() {
        const canvas = $("atmosphere");
        const context = canvas.getContext("2d");
        if (!context) return;
        let width = 0, height = 0, frame = 0;
        const particles = Array.from({ length: 92 }, () => ({ x: Math.random(), y: Math.random(), z: .2 + Math.random() * .8, speed: .00008 + Math.random() * .0002, size: .4 + Math.random() * 1.1 }));
        function resize() {
          const ratio = Math.min(window.devicePixelRatio || 1, 1.5);
          width = window.innerWidth; height = window.innerHeight;
          canvas.width = Math.round(width * ratio); canvas.height = Math.round(height * ratio);
          context.setTransform(ratio, 0, 0, ratio, 0, 0);
          paint(false);
        }
        function paint(animate) {
          context.clearRect(0, 0, width, height);
          const glow = context.createRadialGradient(width * .53, height * .32, 0, width * .53, height * .32, Math.max(width, height) * .68);
          glow.addColorStop(0, "rgba(183,164,128,.095)"); glow.addColorStop(1, "rgba(0,0,0,0)");
          context.fillStyle = glow; context.fillRect(0, 0, width, height);
          const points = particles.map((p) => {
            if (animate) p.y -= p.speed * 13;
            if (p.y < -.02) p.y = 1.02;
            return { x: p.x * width, y: p.y * height, z: p.z, size: p.size };
          });
          points.forEach((p, i) => {
            for (let j = i + 1; j < points.length; j++) {
              const q = points[j], dx = p.x - q.x, dy = p.y - q.y, distance = Math.sqrt(dx * dx + dy * dy);
              if (distance < 112 && p.z > .48 && q.z > .48) {
                context.strokeStyle = "rgba(207,195,169," + ((1 - distance / 112) * .09) + ")";
                context.lineWidth = .55; context.beginPath(); context.moveTo(p.x, p.y); context.lineTo(q.x, q.y); context.stroke();
              }
            }
            context.fillStyle = "rgba(224,217,201," + (.12 + p.z * .37) + ")";
            context.beginPath(); context.arc(p.x, p.y, p.size * p.z, 0, Math.PI * 2); context.fill();
          });
        }
        function animate() {
          paint(true);
          frame = window.requestAnimationFrame(animate);
        }
        resize();
        window.addEventListener("resize", resize, { passive: true });
        document.addEventListener("visibilitychange", () => {
          if (document.visibilityState === "hidden" && frame) window.cancelAnimationFrame(frame);
          else if (document.visibilityState === "visible" && !reducedMotion) animate();
        });
        if (!reducedMotion) animate();
      }

      function initParallax() {
        if (reducedMotion || !window.matchMedia("(pointer:fine)").matches) return;
        const stage = $("relic-stage");
        document.addEventListener("pointermove", (event) => {
          const x = (event.clientX / window.innerWidth - .5);
          const y = (event.clientY / window.innerHeight - .5);
          document.documentElement.style.setProperty("--px", (x * -4).toFixed(2) + "px");
          document.documentElement.style.setProperty("--py", (y * -3).toFixed(2) + "px");
          stage.style.setProperty("--ry", (x * 7).toFixed(2) + "deg");
          stage.style.setProperty("--rx", (y * -6).toFixed(2) + "deg");
          stage.style.setProperty("--mx", (x * -3).toFixed(2) + "px");
          stage.style.setProperty("--my", (y * -3).toFixed(2) + "px");
        }, { passive: true });
      }

      $("refresh-now").addEventListener("click", () => { lastHistory = 0; refresh(); });
      if (reducedMotion) document.querySelectorAll("animate, animateTransform").forEach((node) => node.remove());
      initAtmosphere();
      initParallax();
      refresh();
      window.setInterval(refresh, 5000);
      window.addEventListener("resize", () => { if (latestSnapshot) refreshHistory(); }, { passive: true });
    })();
  </script>
</body>
</html>`.replaceAll("@@USERNAME@@", safeUsername);
}
