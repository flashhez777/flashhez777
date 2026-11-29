const COPYGUARD_TAB_ANCHOR = '<button class="copyguard-tab" type="button" data-copyguard-tab="potential_copies">CODE MATCHES<span id="copyguard-matches-tab">—</span></button>';

const COPYGUARD_LOG_STYLES = `
.copyguard-tabs{grid-template-columns:repeat(4,minmax(0,1fr))}
.copyguard-log-hero{display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;padding:11px 12px;margin:0 0 10px;border:1px solid #c5b48a36;border-radius:5px;background:linear-gradient(120deg,#d7c49b12,#ffffff04)}
.copyguard-log-hero strong{display:block;color:#e5dfd3;font:14px Georgia,serif}
.copyguard-log-hero small{display:block;margin-top:5px;color:#958e80;font:8px/1.6 Consolas,monospace}
.copyguard-log-privacy{margin:0 0 10px;padding:9px 10px;border:1px solid #ffffff15;background:#00000022;color:#969083;font:8px/1.7 Consolas,monospace}
.copyguard-log-privacy b{color:#d7c9ae;font-weight:500}
.copyguard-log-row{position:relative;margin:0 0 8px;padding:11px 12px 12px;border:1px solid #ffffff16;border-left:2px solid #a48f6d;border-radius:4px;background:linear-gradient(120deg,#ffffff09,#ffffff02);animation:copyguardLogEnter .32s ease both;animation-delay:calc(var(--log-index,0)*24ms)}
.copyguard-log-row[data-severity="review"]{border-left-color:#c49a76}
.copyguard-log-head{display:flex;align-items:flex-start;justify-content:space-between;gap:10px}
.copyguard-log-title{color:#e8e2d7;font-size:10px;font-weight:600;line-height:1.55}
.copyguard-log-time{color:#8a8479;font:8px Consolas,monospace;text-align:right}
.copyguard-log-summary{margin:7px 0;color:#b8b1a4;font-size:9px;line-height:1.6}
.copyguard-log-meta{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px;margin-top:8px}
.copyguard-log-meta div{padding:7px;border:1px solid #ffffff10;background:#0000001c;min-width:0}
.copyguard-log-meta span{display:block;color:#888275;font:7px Consolas,monospace;letter-spacing:.1em}
.copyguard-log-meta b{display:block;margin-top:4px;color:#d9d2c5;font:9px/1.5 Consolas,monospace;overflow-wrap:anywhere;font-weight:400}
.copyguard-log-links{display:flex;flex-wrap:wrap;gap:12px;margin-top:9px}
.copyguard-log-links a{color:#d0c0a0;font-size:8px;border-bottom:1px solid #c6b28a55}
.copyguard-log-badge{display:inline-block;padding:4px 6px;border:1px solid #ffffff20;border-radius:3px;color:#bdb5a8;font:7px Consolas,monospace;letter-spacing:.1em;white-space:nowrap}
.copyguard-log-badge.review{border-color:#c49a7655;color:#e0b995}
.copyguard-log-empty{padding:18px 10px;text-align:center;color:#8e887c;font-size:9px;line-height:1.7}
@keyframes copyguardLogEnter{from{opacity:0;transform:translateY(7px)}to{opacity:1;transform:translateY(0)}}
@media(max-width:520px){.copyguard-tabs{grid-template-columns:repeat(2,minmax(0,1fr))}.copyguard-log-meta{grid-template-columns:1fr}}
@media(prefers-reduced-motion:reduce){.copyguard-log-row{animation:none}}
`;

const COPYGUARD_LOG_SCRIPT = `(()=>{"use strict";
let activityTabActive=false,activityLogBusy=false;
const reportUrl="https://support.github.com/contact/report-abuse?category=report-abuse&report=other&report_type=unspecified";
const safeText=(value,fallback="—")=>value===null||value===undefined||value===""?fallback:String(value);
const make=(tag,cls,value)=>{const element=document.createElement(tag);if(cls)element.className=cls;if(value!==undefined)element.textContent=value;return element};
const safeGitHubUrl=value=>{try{const url=new URL(String(value||""));return url.protocol==="https:"&&url.hostname==="github.com"?url.href:""}catch(_){return""}};
const dateValue=value=>{const parsed=Date.parse(value||"");return Number.isFinite(parsed)?new Date(parsed).toLocaleString():"TIME UNKNOWN"};
function addMeta(grid,label,value){const cell=make("div");cell.append(make("span","",label),make("b","",safeText(value)));grid.append(cell)}
function renderActivityLog(data){
 const list=document.getElementById("copyguard-list");if(!list)return;
 const items=Array.isArray(data.activity_log)?data.activity_log:[];
 const count=document.getElementById("copyguard-log-count");if(count)count.textContent=String(items.length);
 list.replaceChildren();
 const hero=make("div","copyguard-log-hero");
 const copy=make("div");copy.append(make("strong","","ACTIVITY / AUDIT TRAIL"),make("small","",items.length+" RETAINED EVENTS · "+safeText(data.last_checked,"AWAITING SCAN")));
 const action=make("a","mini-action","OPEN GITHUB SUPPORT FORM ↗");action.href=reportUrl;action.target="_blank";action.rel="noopener noreferrer";hero.append(copy,action);list.append(hero);
 const privacy=make("div","copyguard-log-privacy");
 privacy.append(make("b","","IDENTITY BOUNDARIES  "),document.createTextNode("IP address: not supplied by fork APIs · MAC address: not transmitted over HTTP · Device fingerprint: not supplied by GitHub · Private email: unavailable · Public email: shown only when the account owner has made it public."));
 list.append(privacy);
 if(!items.length){list.append(make("div","copyguard-log-empty","No post-baseline events have been observed. The initial scan is a baseline, not a claim that no prior activity occurred."))}
 else items.slice(0,100).forEach((item,index)=>{
  const row=make("article","copyguard-log-row");row.style.setProperty("--log-index",String(index));row.dataset.severity=item.severity||"info";
  const head=make("div","copyguard-log-head"),heading=make("div");
  heading.append(make("div","copyguard-log-title",safeText(item.type,"repository_activity").replace(/_/g," ").toUpperCase()));
  const badge=make("span","copyguard-log-badge"+(item.severity==="review"?" review":""),item.severity==="review"?"REVIEW SIGNAL":"INFORMATION");
  head.append(heading,badge);row.append(head);
  row.append(make("p","copyguard-log-summary",safeText(item.summary)));
  const meta=make("div","copyguard-log-meta");
  addMeta(meta,"ACTOR / USERNAME",item.actor);
  addMeta(meta,"REPOSITORY",item.repository);
  addMeta(meta,"SOURCE EVENT TIME",dateValue(item.created_at));
  addMeta(meta,"FIRST DETECTED",dateValue(item.detected_at));
  if(item.account){
   addMeta(meta,"PUBLIC DISPLAY NAME",item.account.name);
   addMeta(meta,"PUBLIC EMAIL",item.account.public_email||"Not publicly disclosed");
   addMeta(meta,"ACCOUNT CREATED",dateValue(item.account.created_at));
   addMeta(meta,"ACCOUNT AGE AT FORK",item.details&&item.details.account_age_at_fork_days!=null?item.details.account_age_at_fork_days+" days":"Unavailable");
   addMeta(meta,"PUBLIC REPOSITORIES",item.account.public_repos);
   addMeta(meta,"PUBLIC FOLLOWERS",item.account.followers);
  }
  if(item.details){
   if(item.details.default_branch)addMeta(meta,"DEFAULT BRANCH",item.details.default_branch);
   if(item.details.updated_at)addMeta(meta,"FORK UPDATED",dateValue(item.details.updated_at));
   if(item.details.path)addMeta(meta,"MATCHED FILE",item.details.path);
   if(item.details.observed_new_forks!=null)addMeta(meta,"FORKS IN SCAN WINDOW",item.details.observed_new_forks);
   if(Array.isArray(item.details.risk_reasons)&&item.details.risk_reasons.length)addMeta(meta,"REVIEW REASON",item.details.risk_reasons.join(" "));
  }
  row.append(meta);
  const links=make("div","copyguard-log-links");
  const source=safeGitHubUrl(item.url);if(source){const a=make("a","","OPEN SOURCE ↗");a.href=source;a.target="_blank";a.rel="noopener noreferrer";links.append(a)}
  const profile=safeGitHubUrl(item.account&&item.account.html_url||"https://github.com/"+encodeURIComponent(item.actor||""));if(profile){const a=make("a","","OPEN PROFILE ↗");a.href=profile;a.target="_blank";a.rel="noopener noreferrer";links.append(a)}
  if(item.severity==="review"){const report=make("a","","REVIEW GITHUB REPORT ↗");report.href=reportUrl;report.target="_blank";report.rel="noopener noreferrer";links.append(report)}
  if(links.childElementCount)row.append(links);
  list.append(row);
 });
 const forks=Array.isArray(data.forks)?data.forks:[];
 const inventoryTitle=make("div","copyguard-log-hero");inventoryTitle.append(make("div","","CURRENT FORK INVENTORY"),make("span","copyguard-log-badge",forks.length+" OBSERVED"));list.append(inventoryTitle);
 if(!forks.length)list.append(make("div","copyguard-log-empty","No forks are currently present in the returned GitHub API page."));
 forks.slice(0,60).forEach((fork,index)=>{
  const row=make("article","copyguard-log-row");row.style.setProperty("--log-index",String(index));row.dataset.severity=fork.risk_level==="review"?"review":"info";
  const head=make("div","copyguard-log-head"),heading=make("div");heading.append(make("div","copyguard-log-title",safeText(fork.full_name,"Unknown fork")));head.append(heading,make("span","copyguard-log-badge"+(fork.risk_level==="review"?" review":""),fork.risk_level==="review"?"REVIEW SIGNAL":"OBSERVED"));row.append(head);
  const meta=make("div","copyguard-log-meta");
  addMeta(meta,"GITHUB USER ID",fork.owner_profile&&fork.owner_profile.id);
  addMeta(meta,"GITHUB USERNAME",fork.owner);
  addMeta(meta,"PUBLIC DISPLAY NAME",fork.owner_profile&&fork.owner_profile.name);
  addMeta(meta,"ACCOUNT TYPE",fork.owner_profile&&fork.owner_profile.type);
  addMeta(meta,"PUBLIC EMAIL",fork.owner_profile&&fork.owner_profile.public_email||"Not publicly disclosed");
  addMeta(meta,"ACCOUNT CREATED",dateValue(fork.owner_profile&&fork.owner_profile.created_at));
  addMeta(meta,"ACCOUNT AGE AT FORK",fork.account_age_at_fork_days==null?"Unavailable":fork.account_age_at_fork_days+" days");
  addMeta(meta,"PUBLIC REPOSITORIES",fork.owner_profile&&fork.owner_profile.public_repos);
  addMeta(meta,"PUBLIC FOLLOWERS",fork.owner_profile&&fork.owner_profile.followers);
  addMeta(meta,"FORK CREATED",dateValue(fork.created_at));
  addMeta(meta,"FORK UPDATED",dateValue(fork.updated_at));
  addMeta(meta,"DEFAULT BRANCH",fork.default_branch);
  addMeta(meta,"PROFILE LOOKUP",fork.owner_profile_status||"pending");
  addMeta(meta,"REVIEW REASON",(fork.risk_reasons||[]).join(" ")||"No rule-based flag");
  row.append(meta);
  if(fork.description)row.append(make("p","copyguard-log-summary",fork.description));
  const links=make("div","copyguard-log-links"),source=safeGitHubUrl(fork.html_url),profile=safeGitHubUrl(fork.owner_profile&&fork.owner_profile.html_url||fork.owner_profile_url);
  if(source){const a=make("a","","OPEN FORK ↗");a.href=source;a.target="_blank";a.rel="noopener noreferrer";links.append(a)}
  if(profile){const a=make("a","","OPEN PUBLIC PROFILE ↗");a.href=profile;a.target="_blank";a.rel="noopener noreferrer";links.append(a)}
  row.append(links);list.append(row);
 });
}
async function loadActivityLog(){
 if(activityLogBusy)return;activityLogBusy=true;
 const list=document.getElementById("copyguard-list");if(list&&!list.childElementCount)list.append(make("div","copyguard-log-empty","Loading FLASH activity records…"));
 try{const response=await fetch("/api/v1/copyguard/activity?limit=100",{cache:"no-store"});if(!response.ok)throw new Error("CopyGuard API HTTP "+response.status);const data=await response.json();renderActivityLog(data)}
 catch(error){if(list)list.replaceChildren(make("div","copyguard-log-empty","Activity API unavailable: "+String(error&&error.message||error)))}
 finally{activityLogBusy=false}
}
document.addEventListener("click",event=>{
 const tab=event.target&&event.target.closest?event.target.closest('[data-copyguard-tab="activity_log"]'):null;
 if(tab){event.preventDefault();event.stopImmediatePropagation();activityTabActive=true;document.querySelectorAll("[data-copyguard-tab]").forEach(button=>button.classList.toggle("active",button===tab));loadActivityLog();return}
 const refresh=event.target&&event.target.closest?event.target.closest("#copyguard-refresh"):null;
 if(refresh&&activityTabActive)setTimeout(loadActivityLog,450);
 const other=event.target&&event.target.closest?event.target.closest("[data-copyguard-tab]"):null;
 if(other&&other.dataset.copyguardTab!=="activity_log")activityTabActive=false;
},true);
})();`;

export function enhanceDashboardHTML(html) {
  const tab = '<button class="copyguard-tab" type="button" data-copyguard-tab="activity_log">ACTIVITY LOG<span id="copyguard-log-count">—</span></button>';
  if (!html.includes(COPYGUARD_TAB_ANCHOR)) throw new Error("CopyGuard tab anchor was not found in the desktop template.");
  let output = html.replace(COPYGUARD_TAB_ANCHOR, COPYGUARD_TAB_ANCHOR + tab);
  output = output.replace("</style>", COPYGUARD_LOG_STYLES + "</style>");
  output = output.replace("</body>", "<script>" + COPYGUARD_LOG_SCRIPT + "</script></body>");
  return output;
}
