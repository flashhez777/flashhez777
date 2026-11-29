const COPYGUARD_FIRST_TAB = '<button class="copyguard-tab active" type="button" data-copyguard-tab="forks">FORKS<span id="copyguard-forks-tab">—</span></button>';
const COPYGUARD_CODE_TAB = '<button class="copyguard-tab" type="button" data-copyguard-tab="potential_copies">CODE MATCHES<span id="copyguard-matches-tab">—</span></button>';

const COPYGUARD_STYLES = `
.copyguard-tabs{grid-template-columns:repeat(4,minmax(0,1fr));gap:7px}
.copyguard-tab{position:relative;min-height:39px;border-color:#c7b99530;background:linear-gradient(130deg,#ffffff08,#ffffff02);transition:transform .22s,border-color .22s,background .22s,color .22s;isolation:isolate}
.copyguard-tab:before{content:"";position:absolute;inset:0;z-index:-1;background:linear-gradient(110deg,transparent 15%,#e9d8b526 50%,transparent 85%);transform:translateX(-120%);transition:transform .55s}
.copyguard-tab:hover:before{transform:translateX(120%)}
.copyguard-tab:hover{transform:translateY(-1px);border-color:#d6c6a566;color:#eee8dd}
.copyguard-tab.active{border-color:color-mix(in srgb,var(--accent,#d8d1c2) 48%,transparent);background:linear-gradient(140deg,color-mix(in srgb,var(--accent,#d8d1c2) 12%,transparent),#ffffff08);color:#f1e9db;box-shadow:inset 0 1px #ffffff18,0 5px 16px #0004}
.copyguard-tab:focus-visible{outline:2px solid var(--accent,#d8d1c2);outline-offset:2px}
.copyguard-tab.active:after{content:"";position:absolute;left:8px;right:8px;bottom:3px;height:1px;background:linear-gradient(90deg,transparent,var(--accent,#d8d1c2),transparent);animation:cgaTabGlow 2.6s ease-in-out infinite}
.copyguard-workspace{display:grid;gap:10px;animation:cgaPanelEnter .3s ease both}
.copyguard-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px}
.copyguard-stat{min-width:0;padding:11px 12px;border:1px solid #ffffff16;border-radius:4px;background:linear-gradient(145deg,#ffffff0d,#ffffff03);box-shadow:inset 0 1px #ffffff0c}
.copyguard-stat span{display:block;color:#9b9487;font:8px Consolas,monospace;letter-spacing:.13em}
.copyguard-stat strong{display:block;margin-top:8px;color:#f0eade;font:22px Georgia,serif;overflow-wrap:anywhere}
.copyguard-stat small{display:block;margin-top:4px;color:#777165;font:7px Consolas,monospace}
.copyguard-surface{padding:12px;border:1px solid #ffffff16;border-radius:5px;background:linear-gradient(145deg,#ffffff08,#ffffff02);min-width:0}
.copyguard-surface-title{display:flex;justify-content:space-between;align-items:center;gap:10px;margin-bottom:9px;color:#e5dfd3;font:14px Georgia,serif}
.copyguard-kv{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px}
.copyguard-kv div{min-width:0;padding:8px;border:1px solid #ffffff10;background:#0000001c}
.copyguard-kv span{display:block;color:#898274;font:7px Consolas,monospace;letter-spacing:.1em}
.copyguard-kv b{display:block;margin-top:5px;color:#d9d2c5;font:9px/1.5 Consolas,monospace;font-weight:400;overflow-wrap:anywhere}
.copyguard-card{position:relative;padding:11px 12px;margin:0 0 8px;border:1px solid #ffffff16;border-left:2px solid var(--accent2,#a48f6d);border-radius:4px;background:linear-gradient(120deg,#ffffff09,#ffffff02);animation:cgaCardEnter .28s ease both;animation-delay:calc(var(--cga-index,0)*18ms);min-width:0}
.copyguard-card[data-severity="blocked_identity"]{border-left-color:#c17969}
.copyguard-card[data-severity="review"]{border-left-color:#c49a76}
.copyguard-card-head{display:flex;align-items:flex-start;justify-content:space-between;gap:10px}
.copyguard-card-title{color:#e8e2d7;font-size:10px;font-weight:600;line-height:1.55;overflow-wrap:anywhere}
.copyguard-card-copy{margin:7px 0;color:#b8b1a4;font-size:9px;line-height:1.65;overflow-wrap:anywhere}
.copyguard-badge{display:inline-block;padding:4px 6px;border:1px solid #ffffff20;border-radius:3px;color:#bdb5a8;font:7px Consolas,monospace;letter-spacing:.1em;white-space:nowrap}
.copyguard-badge.review{border-color:#c49a7655;color:#e0b995}
.copyguard-badge.blocked{border-color:#c1796966;color:#e1a79a}
.copyguard-links{display:flex;flex-wrap:wrap;gap:12px;margin-top:9px}
.copyguard-links a{color:var(--accent,#d0c0a0);font-size:8px;border-bottom:1px solid #c6b28a55}
.copyguard-timeline{display:flex;align-items:flex-end;gap:4px;min-height:178px;padding:12px 8px 26px;border:1px solid #ffffff13;background:linear-gradient(180deg,#ffffff05,#00000022);overflow-x:auto}
.copyguard-tick{position:relative;flex:1 0 16px;min-width:16px;height:138px;display:flex;align-items:flex-end;justify-content:center;gap:2px}
.copyguard-bar{width:42%;min-height:2px;border-radius:3px 3px 0 0;background:linear-gradient(180deg,var(--accent,#e1d3b5),var(--accent2,#8c7958));box-shadow:0 0 9px #bda98226;transition:height .3s ease}
.copyguard-bar.secondary{background:linear-gradient(180deg,#b99f9a,#7f5550)}
.copyguard-tick small{position:absolute;top:145px;left:50%;transform:translateX(-50%);color:#817a6e;font:7px Consolas,monospace;white-space:nowrap}
.copyguard-legend{display:flex;flex-wrap:wrap;gap:14px;margin-top:9px;color:#938b7f;font:8px Consolas,monospace}
.copyguard-legend i{display:inline-block;width:7px;height:7px;margin-right:5px;border-radius:2px;background:#cdbb98}
.copyguard-legend i.secondary{background:#a77b76}
.copyguard-compare-controls{display:grid;grid-template-columns:1fr 1fr auto;align-items:end;gap:8px;margin-bottom:10px}
.copyguard-select{width:100%;min-width:0;padding:8px;border:1px solid #b5aa914d;border-radius:4px;background:#161613;color:#e3ddcf;font:9px Consolas,monospace}
.copyguard-compare-controls label{display:grid;gap:5px;color:#918a7f;font:7px Consolas,monospace;letter-spacing:.1em}
.copyguard-action{padding:8px 11px;border:1px solid #c5b99c55;border-radius:4px;background:#ffffff0a;color:#e6dfd1;font:8px Consolas,monospace;cursor:pointer;white-space:nowrap;transition:background .2s,border-color .2s}
.copyguard-action:hover{background:#ffffff16;border-color:#dfc99e}
.copyguard-delta{display:grid;grid-template-columns:1fr 1fr 1fr;gap:7px}
.copyguard-delta article{padding:9px;border:1px solid #ffffff14;background:#0000001b}
.copyguard-delta span{display:block;color:#918a7e;font:7px Consolas,monospace}
.copyguard-delta b{display:block;margin-top:6px;color:#e8e1d5;font:16px Georgia,serif}
.copyguard-delta small{display:block;margin-top:4px;color:#a89c83;font:8px Consolas,monospace}
.copyguard-note{padding:10px 11px;border:1px solid #ffffff15;background:#00000022;color:#969083;font:8px/1.7 Consolas,monospace}
.copyguard-note strong{color:#d7c9ae;font-weight:500}
.copyguard-empty{padding:18px 10px;text-align:center;color:#8e887c;font-size:9px;line-height:1.7}
@keyframes cgaTabGlow{0%,100%{opacity:.35}50%{opacity:1}}
@keyframes cgaPanelEnter{from{opacity:0;transform:translateY(5px)}to{opacity:1;transform:translateY(0)}}
@keyframes cgaCardEnter{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:translateY(0)}}
@media(max-width:680px){.copyguard-tabs{grid-template-columns:repeat(2,minmax(0,1fr))}.copyguard-grid{grid-template-columns:repeat(2,minmax(0,1fr))}.copyguard-compare-controls{grid-template-columns:1fr 1fr}.copyguard-compare-controls button{grid-column:1/-1}.copyguard-delta{grid-template-columns:1fr 1fr}}
@media(prefers-reduced-motion:reduce){.copyguard-tab,.copyguard-card,.copyguard-workspace{animation:none;transition:none}.copyguard-tab:before,.copyguard-tab.active:after{animation:none}}
`;

const COPYGUARD_SCRIPT = `(()=>{"use strict";
const REPORT_URL="https://support.github.com/contact/report-abuse?category=report-abuse&report=other&report_type=unspecified";
const SAFE_GITHUB_HOSTS=new Set(["github.com","support.github.com"]);
let activeTab="overview",tracker=null,loading=false,compareResult=null,compareLoading=false,rendering=false;
window.__FLASH_COPYGUARD_EXTERNAL_TABS=true;
const byId=id=>document.getElementById(id);
const make=(tag,cls,text)=>{const element=document.createElement(tag);if(cls)element.className=cls;if(text!==undefined&&text!==null)element.textContent=String(text);return element};
const safeUrl=value=>{try{const url=new URL(String(value||""));return url.protocol==="https:"&&SAFE_GITHUB_HOSTS.has(url.hostname)?url.href:""}catch(_){return""}};
const dateValue=value=>{const time=Date.parse(value||"");return Number.isFinite(time)?new Date(time).toLocaleString():"Unavailable"};
const fmt=value=>Number(value||0).toLocaleString();
const textValue=(value,fallback="Unavailable")=>value===undefined||value===null||value===""?fallback:String(value);
function setActive(tab){
 activeTab=tab;
 document.querySelectorAll("[data-copyguard-tab]").forEach(button=>{
  const selected=button.dataset.copyguardTab===tab;
  button.classList.toggle("active",selected);
  button.setAttribute("role","tab");
  button.setAttribute("aria-selected",String(selected));
  button.setAttribute("aria-controls","copyguard-list");
  button.tabIndex=selected?0:-1;
 });
}
function currentList(){return byId("copyguard-list")}
function addLink(parent,label,url){const href=safeUrl(url);if(!href)return;const link=make("a","",label+" ↗");link.href=href;link.target="_blank";link.rel="noopener noreferrer";parent.append(link)}
function addKV(grid,label,value){const cell=make("div");cell.append(make("span","",label),make("b","",textValue(value)));grid.append(cell)}
function badge(parent,label,kind=""){parent.append(make("span","copyguard-badge"+(kind?" "+kind:""),label))}
function card(parent,title,summary,meta=[],options={}){
 const row=make("article","copyguard-card");row.style.setProperty("--cga-index",String(options.index||0));row.dataset.severity=options.severity||"info";
 const head=make("div","copyguard-card-head"),heading=make("div","copyguard-card-title",title);head.append(heading);if(options.badge)badge(head,options.badge,options.badgeKind||"");row.append(head);
 if(summary)row.append(make("p","copyguard-card-copy",summary));
 if(meta.length){const grid=make("div","copyguard-kv");meta.forEach(item=>addKV(grid,item[0],item[1]));row.append(grid)}
 const links=make("div","copyguard-links");(options.links||[]).forEach(item=>addLink(links,item[0],item[1]));if(links.childElementCount)row.append(links);
 parent.append(row);return row;
}
function stat(label,value,note){const box=make("article","copyguard-stat");box.append(make("span","",label),make("strong","",fmt(value)),make("small","",note||"CURRENT SNAPSHOT"));return box}
function panel(parent,title,code){const section=make("section","copyguard-surface");const heading=make("div","copyguard-surface-title");heading.append(make("span","",title),make("small","panel-code",code||""));section.append(heading);parent.append(section);return section}
function empty(parent,message){parent.append(make("div","copyguard-empty",message))}
function getTimeline(){return tracker&&Array.isArray(tracker.timeline)?tracker.timeline:[]}
function renderOverview(list,data){
 const c=data.counts||{},ai=data.ai_activity||{},sync=data.sync_status||{},storage=sync.storage||{},grid=make("div","copyguard-grid");
 grid.append(stat("TOTAL FORKS",c.forks_total,"GITHUB REPOSITORY TOTAL"));
 grid.append(stat("PULL REQUESTS",c.pull_requests_total,"ALL STATES / SEARCH COUNT"));
 grid.append(stat("SOURCE MATCHES",c.potential_copy_matches,"UNVERIFIED CANDIDATES"));
 grid.append(stat("CLAUDE BOT COMMITS",ai.counts&&ai.counts.bot_commits,"EXACT BOT IDENTITY"));
 grid.append(stat("REVIEW SIGNALS",c.unusual_activity,"HEURISTIC TRIAGE"));
 grid.append(stat("ACTIVITY EVENTS",c.activity_log_events,"RETAINED AUDIT TRAIL"));
 grid.append(stat("CLAUDE BOT PRS",ai.counts&&ai.counts.bot_pull_requests,"EXACT BOT IDENTITY"));
 grid.append(stat("CLAUDE WORKFLOWS",ai.counts&&ai.counts.claude_workflow_runs,"NAME / PATH / ACTOR MATCH"));
 grid.append(stat("D1 SCAN ROWS",storage.copyguard_scans,"DURABLE SQL HISTORY"));
 grid.append(stat("D1 ACTIVITY ROWS",storage.copyguard_activity_events,"DURABLE SQL EVENTS"));
 list.append(grid);
 const summary=panel(list,"CopyGuard control plane","SCAN / "+textValue(data.status,"WAITING").toUpperCase());
 const values=make("div","copyguard-kv");
 addKV(values,"TARGET REPOSITORY",data.repository);addKV(values,"LAST TRACKER SCAN",dateValue(data.last_checked));
 addKV(values,"CACHE AGE",data.cache_age_seconds==null?"Awaiting first scan":fmt(data.cache_age_seconds)+" seconds");
 addKV(values,"NEXT TRACKER WINDOW","15-minute cache");
 addKV(values,"AI MONITOR STATUS",textValue(ai.status,"Waiting").toUpperCase());
 addKV(values,"TIMELINE POINTS",getTimeline().length);
 summary.append(values);
 const syncPanel=panel(list,"FLASH Sync / SQL durability","D1 / "+textValue(sync.status,"UNAVAILABLE").toUpperCase());
 const syncValues=make("div","copyguard-kv");
 addKV(syncValues,"FLASH SYNC STATUS",textValue(sync.status,"Unavailable").toUpperCase());
 addKV(syncValues,"COPYGUARD PERSISTENCE",textValue(sync.copyguard&&sync.copyguard.status,"Unavailable").toUpperCase());
 addKV(syncValues,"LAST ORCHESTRATION RUN",dateValue(sync.latest_run&&sync.latest_run.finished_at));
 addKV(syncValues,"LAST STATUS REFRESH",dateValue(sync.generated_at));
 syncPanel.append(syncValues);
 const plot=panel(list,"Recent scan timeline","FORKS / CLAUDE");
 drawTimeline(plot,getTimeline());
 const note=make("div","copyguard-note");note.append(make("strong","","Signal interpretation  "),document.createTextNode("A review flag is a lead for human inspection, not proof of misconduct. Claude attribution is limited to the exact official bot account and Claude-related workflow metadata."));list.append(note);
}
function renderForks(list,data){
 const forks=Array.isArray(data.forks)?data.forks:[];
 const grid=make("div","copyguard-grid");grid.append(stat("OBSERVED FORKS",forks.length,"CURRENT API PAGE"),stat("NEWLY SEEN",forks.filter(x=>x.newly_seen).length,"THIS BASELINE"),stat("REVIEW FLAGS",forks.filter(x=>x.risk_level==="review").length,"RECENT ACCOUNT AGE"),stat("PROFILE DATA",forks.filter(x=>x.owner_profile).length,"PUBLIC PROFILES LOADED"));list.append(grid);
 if(!forks.length){empty(list,"No forks are currently present in the returned GitHub API page.");return}
 forks.forEach((fork,index)=>{
  const profile=fork.owner_profile||{};
  const meta=[
   ["GITHUB USER ID",profile.id||fork.owner_id],["USERNAME",fork.owner],
   ["PUBLIC DISPLAY NAME",profile.name],["ACCOUNT TYPE",profile.type||fork.owner_type],
   ["PUBLIC EMAIL",profile.public_email||"Not publicly disclosed"],
   ["ACCOUNT CREATED",dateValue(profile.created_at)],
   ["ACCOUNT AGE AT FORK",fork.account_age_at_fork_days==null?"Unavailable":fork.account_age_at_fork_days+" days"],
   ["PUBLIC REPOSITORIES",profile.public_repos],["PUBLIC FOLLOWERS",profile.followers],
   ["FORK CREATED",dateValue(fork.created_at)],["FORK UPDATED",dateValue(fork.updated_at)],
   ["DEFAULT BRANCH",fork.default_branch],["PROFILE LOOKUP",fork.owner_profile_status||"pending"],
   ["REVIEW REASON",(fork.risk_reasons||[]).join(" ")||"No rule-based flag"]
  ];
  card(list,fork.full_name,fork.description,meta,{index,severity:fork.risk_level==="review"?"review":"info",badge:fork.risk_level==="review"?"REVIEW SIGNAL":fork.newly_seen?"NEWLY OBSERVED":"OBSERVED",badgeKind:fork.risk_level==="review"?"review":"",links:[["OPEN FORK",fork.html_url],["OPEN PUBLIC PROFILE",profile.html_url||fork.owner_profile_url]]});
 });
 const note=make("div","copyguard-note");note.append(make("strong","","Privacy limits  "),document.createTextNode("GitHub fork metadata does not disclose IP addresses, MAC addresses, device fingerprints or private email addresses."));list.append(note);
}
function renderPullRequests(list,data){
 const prs=Array.isArray(data.pull_requests)?data.pull_requests:[];
 const ai=data.ai_activity||{},claudePRs=new Set((ai.pull_requests||[]).map(x=>Number(x.number)));
 if(!prs.length){empty(list,"No pull requests are present in the current GitHub result window.");return}
 prs.forEach((pr,index)=>{
  const blocked=String(pr.user||"").toLowerCase()==="claude[bot]"||claudePRs.has(Number(pr.number));
  card(list,"#"+pr.number+" · "+pr.title,(pr.state||"unknown").toUpperCase()+(pr.merged?" / MERGED":"")+(pr.draft?" / DRAFT":""),
   [["AUTHOR",pr.user],["HEAD",pr.head],["BASE",pr.base],["CREATED",dateValue(pr.created_at)],["UPDATED",dateValue(pr.updated_at)],["MERGED",dateValue(pr.merged_at)],["CLAUDE BOT ATTRIBUTION",blocked?"MATCHED":"NOT OBSERVED"]],
   {index,severity:blocked?"blocked_identity":"info",badge:blocked?"CLAUDE BOT MATCH":String(pr.state||"unknown").toUpperCase(),badgeKind:blocked?"blocked":"",links:[["OPEN PULL REQUEST",pr.html_url]]});
 });
}
function renderMatches(list,data){
 const matches=Array.isArray(data.potential_copies)?data.potential_copies:[];
 if(!matches.length){empty(list,"No external repository currently matches the unique source marker. This does not prove that no copies exist.");return}
 matches.forEach((match,index)=>card(list,match.full_name||"Potential source match","Exact source marker found at "+textValue(match.path)+". This is a lead for manual verification, not proof of unauthorized copying.",
 [["REPOSITORY",match.full_name],["PATH",match.path],["MARKER",match.matched_marker],["FIRST OBSERVED",dateValue(match.first_seen_at)]],
 {index,severity:"review",badge:"UNVERIFIED MATCH",badgeKind:"review",links:[["OPEN MATCH",match.html_url||match.repository_url]]}));
}
function renderActivity(list,data){
 const events=Array.isArray(data.activity_log)?data.activity_log:[];
 const hero=panel(list,"Unified repository activity","FORKS / PRS / SOURCE / AI");const grid=make("div","copyguard-kv");
 addKV(grid,"RETAINED EVENTS",events.length);addKV(grid,"LAST SCAN",dateValue(data.last_checked));hero.append(grid);
 if(!events.length)empty(list,"No post-baseline events have been observed yet. The initial scan is a baseline.");
 events.forEach((item,index)=>card(list,String(item.type||"activity").replace(/_/g," ").toUpperCase()+" · "+textValue(item.actor,"unknown"),
  item.summary||"Repository activity observed.",
  [["REPOSITORY",item.repository],["EVENT TIME",dateValue(item.created_at)],["FIRST DETECTED",dateValue(item.detected_at)],["MATCH METHOD",item.matching_method||"GitHub repository metadata"],["SEVERITY",item.severity||"info"]],
  {index,severity:item.severity,badge:item.severity==="blocked_identity"?"CLAUDE BOT":item.severity==="review"?"REVIEW":"LOGGED",badgeKind:item.severity==="blocked_identity"?"blocked":item.severity==="review"?"review":"",links:[["OPEN SOURCE",item.url]]}));
 const support=make("div","copyguard-note");support.append(make("strong","","Reporting route  "),document.createTextNode("Review evidence before submitting a report. A normal repository fork or an AI workflow name alone is not proof of abuse."));const actions=make("div","copyguard-links");addLink(actions,"OPEN GITHUB REPORT FORM",REPORT_URL);support.append(actions);list.append(support);
}
function drawTimeline(parent,points){
 const plot=make("div","copyguard-timeline");const samples=points.slice(-36);
 if(!samples.length){empty(parent,"Timeline collection starts with the first successful CopyGuard scan.");return}
 const max=Math.max(1,...samples.flatMap(point=>[Number(point.forks_total||0),Number(point.claude_bot_commits||0)]));
 samples.forEach(point=>{
  const tick=make("div","copyguard-tick");tick.title=dateValue(point.checked_at)+" · forks "+fmt(point.forks_total)+" · Claude commits "+fmt(point.claude_bot_commits);
  const forks=make("div","copyguard-bar"),claude=make("div","copyguard-bar secondary");
  forks.style.height=Math.max(2,Number(point.forks_total||0)/max*132)+"px";
  claude.style.height=Math.max(2,Number(point.claude_bot_commits||0)/max*132)+"px";
  tick.append(forks,claude,make("small","",new Date(point.checked_at).toLocaleTimeString([],{hour:"2-digit",minute:"2-digit"})));
  plot.append(tick);
 });
 parent.append(plot);
 const legend=make("div","copyguard-legend");legend.append(make("span","","◼ Fork count"),make("span","","◼ Claude bot commits"));legend.children[1].firstChild.className="secondary";parent.append(legend);
}
function renderTimeline(list,data){
 const points=getTimeline();const head=panel(list,"Scan history / time series","UP TO 200 POINTS");
 const k=make("div","copyguard-kv");addKV(k,"FIRST SCAN",dateValue(points[0]&&points[0].checked_at));addKV(k,"LATEST SCAN",dateValue(points[points.length-1]&&points[points.length-1].checked_at));addKV(k,"POINTS RETAINED",points.length);addKV(k,"RETENTION","Last 200 scans");head.append(k);drawTimeline(head,points);
 const rows=panel(list,"Timeline samples","OLDEST → NEWEST");points.slice(-12).reverse().forEach((point,index)=>card(rows,dateValue(point.checked_at),
  "Forks "+fmt(point.forks_total)+" · PRs "+fmt(point.pull_requests_total)+" · Claude commits "+fmt(point.claude_bot_commits)+" · review flags "+fmt(point.review_flags),
  [["SOURCE MATCHES",point.source_matches],["OBSERVED FORKS",point.forks_observed],["CLAUDE BOT PRS",point.claude_bot_pull_requests],["CLAUDE WORKFLOWS",point.claude_workflow_runs]],
  {index,badge:"SCAN POINT"}));
}
function addOptions(select,points,defaultIndex){
 points.forEach((point,index)=>{const option=make("option","",dateValue(point.checked_at));option.value=String(index);if(index===defaultIndex)option.selected=true;select.append(option)});
}
async function renderComparison(list,data){
 const points=getTimeline();
 if(points.length<2){empty(list,"At least two successful tracker scans are needed for a meaningful timeline comparison.");return}
 const controls=make("div","copyguard-compare-controls"),fromLabel=make("label","","BASELINE SCAN"),toLabel=make("label","","COMPARISON SCAN");
 const from=make("select","copyguard-select"),to=make("select","copyguard-select");
 addOptions(from,points,0);addOptions(to,points,points.length-1);
 fromLabel.append(from);toLabel.append(to);
 const button=make("button","copyguard-action","COMPARE TIMELINES");button.type="button";
 controls.append(fromLabel,toLabel,button);list.append(controls);
 const output=make("div","copyguard-workspace");list.append(output);
 async function compare(){
  if(compareLoading)return;compareLoading=true;button.disabled=true;button.textContent="COMPARING…";
  try{
   const url="/api/v1/copyguard/compare?from_index="+encodeURIComponent(from.value)+"&to_index="+encodeURIComponent(to.value);
   const response=await fetch(url,{cache:"no-store"});if(!response.ok)throw new Error("Comparison API HTTP "+response.status);
   compareResult=(await response.json()).comparison;
   output.replaceChildren();
   const summary=panel(output,"Selected scan interval","DELTA ANALYSIS");
   const kv=make("div","copyguard-kv");addKV(kv,"FROM",dateValue(compareResult.from&&compareResult.from.checked_at));addKV(kv,"TO",dateValue(compareResult.to&&compareResult.to.checked_at));addKV(kv,"DIRECTION",compareResult.direction);summary.append(kv);
   const deltas=make("div","copyguard-delta");
   (compareResult.metrics||[]).forEach(metric=>{const box=make("article");box.append(make("span","",metric.label),make("b","",(metric.delta>0?"+":"")+fmt(metric.delta)),make("small","",fmt(metric.from)+" → "+fmt(metric.to)+(metric.percent_change===null?" · baseline 0":" · "+metric.percent_change+"%")));deltas.append(box)});
   output.append(deltas);
  }catch(error){output.replaceChildren(make("div","copyguard-empty","Timeline comparison unavailable: "+String(error&&error.message||error)))}
  finally{compareLoading=false;button.disabled=false;button.textContent="COMPARE TIMELINES"}
 }
 button.addEventListener("click",compare);compare();
}
function renderClaude(list,data){
 const ai=data.ai_activity||{},counts=ai.counts||{},identity=ai.bot_identity||{},sync=data.sync_status||{},storage=sync.storage||{};
 const grid=make("div","copyguard-grid");grid.append(stat("BOT COMMITS",counts.bot_commits,"EXACT GITHUB ATTRIBUTION"),stat("BOT PULL REQUESTS",counts.bot_pull_requests,"AUTHORED OR COMMITTED"),stat("WORKFLOW RUNS",counts.claude_workflow_runs,"CLAUDE METADATA MATCH"),stat("WEBHOOK EVENTS",counts.webhook_events,"EVENT-DRIVEN SIGNALS"));list.append(grid);
 const status=panel(list,"Claude identity monitor","FLASH AI GUARD / "+textValue(ai.status,"WAITING").toUpperCase());
 const kv=make("div","copyguard-kv");addKV(kv,"BOT LOGIN",identity.login||"claude[bot]");addKV(kv,"GITHUB USER ID",identity.id||41898282);addKV(kv,"LAST INSPECTION",dateValue(ai.last_checked));addKV(kv,"PR COMMIT COVERAGE",ai.coverage&&ai.coverage.pull_request_commits||"Awaiting scan");
 addKV(kv,"FLASH SYNC STATUS",textValue(sync.status,"Unavailable").toUpperCase());
 addKV(kv,"D1 SCAN ROWS",storage.copyguard_scans);
 addKV(kv,"D1 ACTIVITY ROWS",storage.copyguard_activity_events);
 status.append(kv);
 const enforcement=make("div","copyguard-note");enforcement.append(make("strong","","ENFORCEMENT  "),document.createTextNode("The GitHub Actions guard closes PRs authored by or containing commits attributed to the exact official Claude bot identity. Branch-level push restrictions still require an active main-branch ruleset."));list.append(enforcement);
 const prs=ai.pull_requests||[],commits=ai.commits||[],runs=ai.workflow_runs||[],webhooks=ai.webhook_events||[];
 if(!commits.length&&!runs.length&&!webhooks.length&&!prs.length)empty(list,"No exact Claude bot commits, webhook events or Claude-related workflow runs were returned by the latest scan.");
 prs.forEach((pr,index)=>card(list,"Claude-attributed PR #"+pr.number+" · "+pr.title,
  "At least one commit in this PR is attributed to the official Claude bot.",
  [["PR NUMBER",pr.number],["AUTHOR",pr.author],["URL",pr.url]],{index,severity:"blocked_identity",badge:"BOT CONTRIBUTION",badgeKind:"blocked",links:[["OPEN PULL REQUEST",pr.url]]}));
 commits.forEach((commit,index)=>card(list,"Claude bot commit · "+String(commit.sha||"").slice(0,12),
  String(commit.message||"Commit attributed to Claude bot.")+" · "+commit.matching_method+" · "+dateValue(commit.committed_at),
  [["AUTHOR",commit.author&&commit.author.login],["COMMITTER",commit.committer&&commit.committer.login],["PULL REQUEST","#"+(commit.pull_request&&commit.pull_request.number)]],
  {index,severity:"blocked_identity",badge:"EXACT BOT ID",badgeKind:"blocked",links:[["OPEN COMMIT",commit.url],["OPEN PULL REQUEST",commit.pull_request&&commit.pull_request.url]]}));
 runs.forEach((run,index)=>card(list,run.name||"Claude-related workflow",run.conclusion||run.status,
  [["EVIDENCE", "Workflow metadata match only; not proof of Claude authorship."],["ACTOR",run.actor],["EVENT",run.event],["BRANCH",run.head_branch],["PATH",run.path],["UPDATED",dateValue(run.updated_at)]],
  {index,severity:run.actor===identity.login?"blocked_identity":"review",badge:run.actor===identity.login?"BOT ACTOR":"METADATA MATCH",badgeKind:run.actor===identity.login?"blocked":"review",links:[["OPEN WORKFLOW RUN",run.html_url]]}));
 webhooks.forEach((event,index)=>card(list,"Verified webhook · "+String(event.event_type||"event").replace(/Event$/,""),
  event.summary||"GitHub webhook actor matched the Claude bot identity.",
  [["ACTOR",event.actor],["ACTION",event.action],["EVENT TIME",dateValue(event.created_at)],["DELIVERED",dateValue(event.detected_at)],["MATCH",event.matching_method]],
  {index,severity:"blocked_identity",badge:"REAL-TIME WEBHOOK",badgeKind:"blocked",links:[["OPEN SOURCE",event.url]]}));
 (ai.errors||[]).forEach(error=>list.append(make("div","copyguard-note","Inspection warning: "+error)));
 (ai.limitations||[]).forEach(note=>list.append(make("div","copyguard-note",note)));
}
function renderActive(){
 const list=currentList();if(!list||!tracker)return;
 setActive(activeTab);
 rendering=true;list.replaceChildren();
 const data=tracker;
 if(activeTab==="overview")renderOverview(list,data);
 else if(activeTab==="forks")renderForks(list,data);
 else if(activeTab==="pull_requests")renderPullRequests(list,data);
 else if(activeTab==="potential_copies")renderMatches(list,data);
 else if(activeTab==="activity_log")renderActivity(list,data);
 else if(activeTab==="timeline")renderTimeline(list,data);
 else if(activeTab==="compare")renderComparison(list,data);
 else if(activeTab==="claude_ai")renderClaude(list,data);
 rendering=false;
 const status=byId("copyguard-status");if(status)status.textContent=String(data.status||"UNKNOWN").replace(/_/g," ").toUpperCase();
 const freshness=byId("copyguard-freshness");if(freshness)freshness.textContent=data.cache_age_seconds==null?"WAITING":fmt(data.cache_age_seconds)+"s";
}
async function loadTracker(){
 if(loading)return;loading=true;
 const status=byId("copyguard-status");if(status)status.textContent="SYNCING TRACKER";
 try{
  const [trackerResult,aiResult,syncResult]=await Promise.allSettled([
   fetch("/api/v1/copyguard/tracker",{cache:"no-store"}),
   fetch("/api/v1/copyguard/ai-activity",{cache:"no-store"}),
   fetch("/api/v1/sync/status",{cache:"no-store"})
  ]);
  if(trackerResult.status!=="fulfilled"||!trackerResult.value.ok)throw new Error("CopyGuard tracker API unavailable");
  tracker=await trackerResult.value.json();
  if(aiResult.status==="fulfilled"&&aiResult.value.ok){
   const aiPayload=await aiResult.value.json();
   if(aiPayload.ai_activity){
    tracker.ai_activity={...aiPayload.ai_activity,last_webhook_event:aiPayload.last_webhook_event};
    const merged=[...(tracker.activity_log||[]),...(aiPayload.ai_activity.activity_log||[])]
     .reduce((items,item)=>{if(!items.some(existing=>existing.id===item.id))items.push(item);return items;},[])
     .sort((a,b)=>(Date.parse(b.detected_at||b.created_at||"")||0)-(Date.parse(a.detected_at||a.created_at||"")||0))
     .slice(0,200);
    tracker.activity_log=merged;
   }
  }
  tracker.sync_status={status:"unavailable",storage:{}};
  if(syncResult.status==="fulfilled"&&syncResult.value.ok){
   try{tracker.sync_status=await syncResult.value.json()}catch(_){}
  }
  renderActive();
 }catch(error){const list=currentList();if(list)list.replaceChildren(make("div","copyguard-empty","CopyGuard API unavailable: "+String(error&&error.message||error)))}
 finally{loading=false}
}
document.addEventListener("keydown",event=>{
 const current=event.target&&event.target.closest?event.target.closest("[data-copyguard-tab]"):null;
 if(!current)return;
 const tabs=Array.from(document.querySelectorAll("[data-copyguard-tab]"));
 const index=tabs.indexOf(current);
 let next=index;
 if(event.key==="ArrowRight")next=(index+1)%tabs.length;
 else if(event.key==="ArrowLeft")next=(index-1+tabs.length)%tabs.length;
 else if(event.key==="Home")next=0;
 else if(event.key==="End")next=tabs.length-1;
 else return;
 event.preventDefault();
 tabs[next].focus();
 tabs[next].click();
});
document.addEventListener("click",event=>{
 const tab=event.target&&event.target.closest?event.target.closest("[data-copyguard-tab]"):null;
 if(tab){event.preventDefault();event.stopImmediatePropagation();setActive(tab.dataset.copyguardTab);if(tracker)renderActive();else loadTracker();return}
 const refresh=event.target&&event.target.closest?event.target.closest("#copyguard-refresh"):null;
 if(refresh){event.preventDefault();event.stopImmediatePropagation();loadTracker();return}
 const launcher=event.target&&event.target.closest?event.target.closest('[data-app="copyguard"]'):null;
 if(launcher){setTimeout(()=>{if(document.querySelector('.mini-window[data-name="copyguard"]'))loadTracker()},40)}
},true);
setInterval(()=>{if(document.visibilityState==="visible"&&document.querySelector('.mini-window[data-name="copyguard"]'))loadTracker()},60000);
})();`;

export function enhanceDashboardHTML(html) {
  const overview = '<button class="copyguard-tab active" type="button" data-copyguard-tab="overview">OVERVIEW<span>LIVE</span></button>';
  const activity = '<button class="copyguard-tab" type="button" data-copyguard-tab="activity_log">ACTIVITY LOG<span id="copyguard-log-count">—</span></button>';
  const timeline = '<button class="copyguard-tab" type="button" data-copyguard-tab="timeline">TIMELINE<span>200</span></button>';
  const compare = '<button class="copyguard-tab" type="button" data-copyguard-tab="compare">COMPARE<span>Δ</span></button>';
  const claude = '<button class="copyguard-tab" type="button" data-copyguard-tab="claude_ai">CLAUDE / AI<span>GUARD</span></button>';
  if (!html.includes(COPYGUARD_FIRST_TAB) || !html.includes(COPYGUARD_CODE_TAB)) {
    throw new Error("CopyGuard tab anchors were not found in the desktop template.");
  }
  let output = html.replace(COPYGUARD_FIRST_TAB, overview + COPYGUARD_FIRST_TAB);
  output = output.replace(COPYGUARD_CODE_TAB, COPYGUARD_CODE_TAB + activity + timeline + compare + claude);
  output = output.replace("</style>", COPYGUARD_STYLES + "</style>");
  output = output.replace("</body>", "<script>" + COPYGUARD_SCRIPT + "</script></body>");
  return output;
}
