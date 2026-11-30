import { dashboardHTML } from "./dashboard.js";
import { isAICrawlerRequest, isCopyGuardDisclosurePath, robotsTxtBody, TDMREP_RULES, withTDMReservation, COPYGUARD_SOURCE_FINGERPRINT } from "./copyguard.js";
import {
  assessForkActivity, buildCopyGuardActivityLog, COPYGUARD_IDENTITY_LIMITS,
  buildClaudeActivity, buildCopyGuardTimeline, compareCopyGuardTimeline
} from "./copyguard-activity.js";
import { adaptiveScalingManifest, adaptiveScalingCapabilities, createAdaptiveScalingPlan } from "./adaptive-scaling.js";
const API = "https://api.github.com";
const MAX_WEBHOOK_BYTES = 1_000_000;
const MAX_SYNC_BYTES = 256_000;
const MAX_SYNC_EVENTS = 100;
const MAX_SYNC_PEERS = 8;
const ALLOWED_EVENTS = new Set(["push","pull_request","issues","issue_comment","release","create","delete","star","fork","workflow_run"]);
const API_TO_EVENT = { push:"PushEvent", pull_request:"PullRequestEvent", issues:"IssuesEvent", issue_comment:"IssueCommentEvent", release:"ReleaseEvent", create:"CreateEvent", delete:"DeleteEvent", star:"WatchEvent", fork:"ForkEvent", workflow_run:"WorkflowRunEvent" };

function json(data,status=200,extra={}) {
  return new Response(JSON.stringify(data,null,2),{status,headers:{
    "content-type":"application/json; charset=utf-8","cache-control":"no-store, max-age=0",
    "access-control-allow-origin":"*","access-control-allow-methods":"GET,POST,OPTIONS",
    "access-control-allow-headers":"content-type, authorization, idempotency-key, x-flash-request-id, x-hub-signature-256, x-github-event, x-github-delivery, x-flash-sync-timestamp, x-flash-sync-signature",...extra
  }});
}
function text(body,type="text/plain; charset=utf-8",status=200,extra={}) {
  return new Response(body,{status,headers:{"content-type":type,"cache-control":"no-store, max-age=0",...extra}});
}
function isoNow(){return new Date().toISOString();}
function safeParse(value,fallback=null){try{return JSON.parse(value);}catch{return fallback;}}
function boundedInteger(value,fallback,min,max){
  const parsed=Number(value);
  return Number.isFinite(parsed)?Math.min(max,Math.max(min,Math.trunc(parsed))):fallback;
}
function esc(value){return String(value??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}

async function getState(db,key){
  const row=await db.prepare("SELECT value FROM service_state WHERE key = ?").bind(key).first();
  return row?row.value:null;
}
async function setState(db,key,value){
  await db.prepare("INSERT INTO service_state(key,value,updated_at) VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value,updated_at=excluded.updated_at")
    .bind(key,String(value),isoNow()).run();
}

async function getPersistedCopyGuardTimeline(db,repository){
  try{
    const rows=await db.prepare("SELECT checked_at,status,counts_json,timeline_point_json FROM copyguard_scans WHERE repository=? ORDER BY checked_at DESC LIMIT 200")
      .bind(repository).all();
    return (rows.results||[]).reverse().map(row=>{
      const counts=safeParse(row.counts_json,{});
      const point=safeParse(row.timeline_point_json,{});
      return {...counts,...point,checked_at:point.checked_at||row.checked_at,status:row.status};
    }).filter(point=>point.checked_at);
  }catch(_){return [];}
}

async function getLatestPersistedCopyGuardSnapshot(db,repository=null){
  try{
    const statement=repository
      ?db.prepare("SELECT payload_json FROM copyguard_scans WHERE repository=? AND payload_json<>'' ORDER BY checked_at DESC LIMIT 1").bind(repository)
      :db.prepare("SELECT payload_json FROM copyguard_scans WHERE payload_json<>'' ORDER BY checked_at DESC LIMIT 1");
    const row=await statement.first();
    return row?safeParse(row.payload_json,null):null;
  }catch(_){return null;}
}

async function getPersistedCopyGuardActivity(db,repository,limit=200){
  try{
    const bounded=boundedInteger(limit,200,1,200);
    const rows=await db.prepare("SELECT event_id,payload_json FROM copyguard_activity_events WHERE repository=? ORDER BY detected_at DESC LIMIT ?")
      .bind(repository,bounded).all();
    return (rows.results||[]).map(row=>safeParse(row.payload_json,null)).filter(item=>item&&item.id);
  }catch(_){return [];}
}

async function persistCopyGuardSnapshot(db,snapshot){
  if(!db||!snapshot||!snapshot.repository||!snapshot.last_checked)return {scans:0,events:0};
  const timeline=Array.isArray(snapshot.timeline)?snapshot.timeline:[];
  const latestPoint=timeline.length?timeline[timeline.length-1]:{};
  await db.prepare(
    "INSERT INTO copyguard_scans(repository,checked_at,status,counts_json,timeline_point_json,payload_json) VALUES(?,?,?,?,?,?) " +
    "ON CONFLICT(repository,checked_at) DO UPDATE SET status=excluded.status,counts_json=excluded.counts_json,timeline_point_json=excluded.timeline_point_json,payload_json=excluded.payload_json"
  ).bind(
    snapshot.repository,snapshot.last_checked,String(snapshot.status||"unknown"),
    JSON.stringify(snapshot.counts||{}),JSON.stringify(latestPoint),JSON.stringify(snapshot)
  ).run();
  await db.prepare("UPDATE copyguard_scans SET payload_json='' WHERE repository=? AND checked_at<>? AND payload_json<>''")
    .bind(snapshot.repository,snapshot.last_checked).run();

  const events=new Map();
  for(const item of [...(snapshot.activity_log||[]),...((snapshot.ai_activity&&snapshot.ai_activity.activity_log)||[])]){
    if(!item||!item.id)continue;
    events.set(String(item.id).slice(0,500),item);
  }
  const statements=[];
  for(const [eventId,item] of events){
    let safeUrl="";
    try{
      const parsed=new URL(String(item.url||""));
      if(parsed.protocol==="https:"&&parsed.hostname==="github.com")safeUrl=parsed.href;
    }catch(_){}
    statements.push(db.prepare(
      "INSERT INTO copyguard_activity_events(event_id,repository,event_type,severity,actor,created_at,detected_at,url,payload_json) VALUES(?,?,?,?,?,?,?,?,?) " +
      "ON CONFLICT(repository,event_id) DO UPDATE SET severity=excluded.severity,actor=excluded.actor,created_at=excluded.created_at,detected_at=excluded.detected_at,url=excluded.url,payload_json=excluded.payload_json"
    ).bind(
      eventId,snapshot.repository,String(item.type||"activity").slice(0,80),
      String(item.severity||"info").slice(0,40),String(item.actor||"").slice(0,100),
      String(item.created_at||snapshot.last_checked),String(item.detected_at||snapshot.last_checked),
      safeUrl,JSON.stringify(item)
    ));
  }
  for(let offset=0;offset<statements.length;offset+=40){
    await db.batch(statements.slice(offset,offset+40));
  }
  await db.batch([
    db.prepare("DELETE FROM copyguard_scans WHERE repository=? AND id NOT IN (SELECT id FROM copyguard_scans WHERE repository=? ORDER BY checked_at DESC LIMIT 200)")
      .bind(snapshot.repository,snapshot.repository),
    db.prepare("DELETE FROM copyguard_activity_events WHERE repository=? AND detected_at<?")
      .bind(snapshot.repository,new Date(Date.now()-90*86400000).toISOString()),
    db.prepare("DELETE FROM copyguard_activity_events WHERE repository=? AND event_id NOT IN (SELECT event_id FROM copyguard_activity_events WHERE repository=? ORDER BY detected_at DESC LIMIT 10000)")
      .bind(snapshot.repository,snapshot.repository)
  ]);
  return {scans:1,events:events.size};
}

async function latestSnapshot(db){
  const row=await db.prepare("SELECT payload FROM telemetry_snapshots ORDER BY id DESC LIMIT 1").first();
  return row?safeParse(row.payload,null):null;
}
const MAX_GITHUB_API_RESPONSE_BYTES = 8 * 1024 * 1024;

export async function readBoundedResponse(response, maxBytes = MAX_GITHUB_API_RESPONSE_BYTES) {
  if (!Number.isSafeInteger(maxBytes) || maxBytes < 1) {
    throw new RangeError("Response byte limit must be a positive safe integer.");
  }
  const declaredLength = Number(response.headers.get("content-length") || 0);
  if (Number.isFinite(declaredLength) && declaredLength > maxBytes) {
    try { await response.body?.cancel(); } catch {}
    throw new Error("GitHub API response exceeded " + maxBytes + " bytes.");
  }
  if (!response.body) return "";
  const reader = response.body.getReader();
  const chunks = [];
  let total = 0;
  try {
    for (;;) {
      const part = await reader.read();
      if (part.done) break;
      total += part.value.byteLength;
      if (total > maxBytes) {
        try { await reader.cancel(); } catch {}
        throw new Error("GitHub API response exceeded " + maxBytes + " bytes.");
      }
      chunks.push(part.value);
    }
  } finally {
    try { reader.releaseLock(); } catch {}
  }
  const output = new Uint8Array(total);
  let offset = 0;
  for (const chunk of chunks) {
    output.set(chunk, offset);
    offset += chunk.byteLength;
  }
  return new TextDecoder().decode(output);
}

export function githubApiUrl(apiBase, path) {
  if (typeof apiBase !== "string" || !apiBase.trim() || apiBase.length > 2048) {
    throw new Error("GITHUB_API_URL must be a non-empty URL shorter than 2048 characters.");
  }
  if (typeof path !== "string" || !path.startsWith("/") || path.startsWith("//") || /[\u0000-\u0020\\]/.test(path)) {
    throw new Error("GitHub API request path must be an absolute same-origin API path.");
  }

  let parsedBase;
  try {
    parsedBase = new URL(apiBase.trim());
  } catch {
    throw new Error("GITHUB_API_URL is not a valid URL.");
  }
  const localHosts = new Set(["localhost", "127.0.0.1", "[::1]"]);
  if (parsedBase.protocol !== "https:" &&
      !(parsedBase.protocol === "http:" && localHosts.has(parsedBase.hostname))) {
    throw new Error("GITHUB_API_URL must use HTTPS except for local development.");
  }
  if (!parsedBase.hostname || parsedBase.username || parsedBase.password ||
      parsedBase.search || parsedBase.hash) {
    throw new Error("GITHUB_API_URL must not contain credentials, query parameters, or a fragment.");
  }

  const basePath = parsedBase.pathname.replace(/\/+$/, "");
  const target = new URL(parsedBase.origin + basePath + path);
  if (target.origin !== parsedBase.origin || target.username || target.password) {
    throw new Error("GitHub API request must remain on the configured origin.");
  }
  return target.href;
}

async function githubFetch(env,path){
  const apiBase=String(env.GITHUB_API_URL||API).replace(/\/+$/,"");
  const url=githubApiUrl(apiBase,path);
  const headers={"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28","User-Agent":"flash-profile-telemetry"};
  if(env.GITHUB_API_TOKEN) headers.Authorization="Bearer "+env.GITHUB_API_TOKEN;
  // Do not follow redirects: the bearer token is scoped to the configured API origin.
  const response=await fetch(url,{headers,redirect:"error",signal:AbortSignal.timeout(20000)});
  const body=await readBoundedResponse(response,MAX_GITHUB_API_RESPONSE_BYTES);
  if(!response.ok) throw new Error("GitHub API "+response.status+" for "+path+": "+body.slice(0,350));
  try {
    return JSON.parse(body);
  } catch {
    throw new Error("GitHub API returned invalid JSON for "+path+".");
  }
}
async function listOwnedRepositories(env,username){
  const all=[];
  for(let page=1;page<=10;page++){
    const batch=await githubFetch(env,"/users/"+encodeURIComponent(username)+"/repos?type=owner&sort=updated&per_page=100&page="+page);
    if(!Array.isArray(batch)) throw new Error("Unexpected repository API response");
    all.push(...batch);
    if(batch.length<100) return {repositories:all,capped:false};
  }
  return {repositories:all,capped:true};
}
function instanceOrigin(value,fallback="https://github.com"){
  try{return new URL(value||fallback).origin;}catch{return "https://github.com";}
}
function apiEventParts(event,instanceUrl=API){
  const p=event.payload||{},type=event.type||"UnknownEvent",repo=(event.repo&&event.repo.name)||"",actor=(event.actor&&event.actor.login)||"",action=p.action||"";
  let summary=type.replace(/Event$/,"").replace(/([a-z])([A-Z])/g,"$1 $2"),url="";
  if(type==="PushEvent") summary="Pushed updates to "+repo;
  if(type==="ForkEvent"){summary="Forked "+repo;url=(p.forkee&&p.forkee.html_url)||"";}
  if(type==="PullRequestEvent"){summary="Pull request "+(action||"activity")+" in "+repo;url=(p.pull_request&&p.pull_request.html_url)||"";}
  if(type==="IssuesEvent"){summary="Issue "+(action||"activity")+" in "+repo;url=(p.issue&&p.issue.html_url)||"";}
  if(type==="IssueCommentEvent"){summary="Commented on an issue in "+repo;url=(p.comment&&p.comment.html_url)||"";}
  if(type==="ReleaseEvent"){summary="Published a release in "+repo;url=(p.release&&p.release.html_url)||"";}
  return {type,action,repository:repo,actor,createdAt:event.created_at||isoNow(),summary,url,payload:p,instance_url:instanceOrigin(instanceUrl)};
}
function webhookEventParts(name,b,env){
  const repo=(b.repository&&b.repository.full_name)||"",actor=(b.sender&&b.sender.login)||"",action=b.action||"",type=API_TO_EVENT[name]||name;
  let createdAt=b.created_at||b.updated_at||isoNow(),summary=type.replace(/Event$/,"").replace(/([a-z])([A-Z])/g,"$1 $2"),url="";
  if(name==="push"){createdAt=(b.head_commit&&b.head_commit.timestamp)||createdAt;summary="Pushed updates to "+repo+" ("+String(b.ref||"").replace("refs/heads/","")+")";}
  else if(name==="pull_request"){createdAt=(b.pull_request&&b.pull_request.updated_at)||createdAt;summary="Pull request "+(action||"activity")+" in "+repo;url=(b.pull_request&&b.pull_request.html_url)||"";}
  else if(name==="issues"){createdAt=(b.issue&&b.issue.updated_at)||createdAt;summary="Issue "+(action||"activity")+" in "+repo;url=(b.issue&&b.issue.html_url)||"";}
  else if(name==="issue_comment"){createdAt=(b.comment&&b.comment.created_at)||createdAt;summary="Commented on an issue in "+repo;url=(b.comment&&b.comment.html_url)||"";}
  else if(name==="release"){createdAt=(b.release&&b.release.published_at)||createdAt;summary="Published a release in "+repo;url=(b.release&&b.release.html_url)||"";}
  else if(name==="workflow_run"){createdAt=(b.workflow_run&&b.workflow_run.updated_at)||createdAt;summary="Workflow "+((b.workflow_run&&b.workflow_run.conclusion)||"updated")+" in "+repo;url=(b.workflow_run&&b.workflow_run.html_url)||"";}
  else if(name==="star") summary="Star "+(action||"activity")+" in "+repo;
  else if(name==="fork"){
    const forkee=b.forkee||{};
    createdAt=forkee.created_at||createdAt;
    summary="Forked "+repo+" → "+String(forkee.full_name||"new repository");
    url=String(forkee.html_url||"");
  }
  else if(name==="create"||name==="delete") summary=name+"d "+(b.ref_type||"ref")+" in "+repo;
  return {type,action,repository:repo,actor,createdAt,summary,url,payload:b,instance_url:instanceOrigin(b.repository&&b.repository.html_url,env.GITHUB_WEB_URL||"https://github.com")};
}
async function digestHex(value){
  const digest=await crypto.subtle.digest("SHA-256",new TextEncoder().encode(value));
  return Array.from(new Uint8Array(digest)).map(x=>x.toString(16).padStart(2,"0")).join("");
}
async function eventFingerprint(parts,fallbackId){
  const p=parts.payload||{},type=parts.type,repo=parts.repository;
  let stable="";
  if(type==="PushEvent") stable=[type,repo,p.ref||"",p.head||p.after||"",p.before||""].join("|");
  else if(type==="PullRequestEvent"){const x=p.pull_request||{};stable=[type,repo,x.id||x.number||"",parts.action,x.updated_at||""].join("|");}
  else if(type==="IssuesEvent"){const x=p.issue||{};stable=[type,repo,x.id||x.number||"",parts.action,x.updated_at||""].join("|");}
  else if(type==="IssueCommentEvent") stable=[type,repo,(p.comment&&p.comment.id)||"",parts.action].join("|");
  else if(type==="ReleaseEvent") stable=[type,repo,(p.release&&p.release.id)||"",parts.action].join("|");
  else stable=[type,repo,parts.actor,parts.action,p.ref||"",p.ref_type||"",parts.createdAt,fallbackId||""].join("|");
  return digestHex((parts.instance_url||"")+"|"+stable);
}
function configuredOwners(env){
  const raw=String(env.GITHUB_ALLOWED_OWNERS||env.GITHUB_USERNAME||"flashhez777");
  return raw.split(",").map(x=>x.trim().toLowerCase()).filter(Boolean);
}
function repositoryAllowed(env,repository){
  if(typeof repository!=="string"||! /^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repository))return false;
  return configuredOwners(env).includes(repository.split("/")[0].toLowerCase());
}

const COPYGUARD_TRACKER_STATE_KEY="copyguard_tracker_snapshot";
const COPYGUARD_TRACKER_TTL_MS=15*60*1000;
const COPYGUARD_REPOSITORY="flashhez777/flashhez777";

function trackedEntries(current,previous,keyOf,now){
  const old=new Map((previous||[]).map(item=>[keyOf(item),item]));
  return current.map(item=>{
    const prior=old.get(keyOf(item));
    return {...item,first_seen_at:prior&&prior.first_seen_at||now,newly_seen:!prior};
  });
}

async function getCopyGuardActivity(db,limit=100){
  const snapshot=await getCopyGuardTracker(db);
  const bounded=boundedInteger(limit,100,1,200);
  const rows=await db.prepare("SELECT event_key,actor,created_at,received_at,summary,url,source FROM telemetry_events WHERE event_type='ForkEvent' AND repository=? ORDER BY created_at DESC LIMIT ?")
    .bind(snapshot.repository,bounded).all();
  const log=[...(snapshot.activity_log||[])];
  const seen=new Set(log.map(item=>String(item.actor||"")+"|"+String(item.created_at||"")+"|"+String(item.url||"")));
  for(const row of rows.results||[]){
    const key=String(row.actor||"")+"|"+String(row.created_at||"")+"|"+String(row.url||"");
    if(seen.has(key))continue;
    seen.add(key);
    log.push({
      id:"github_fork_event:"+String(row.event_key||""),
      type:"fork_event_received",
      severity:"info",
      created_at:row.created_at,
      detected_at:row.received_at,
      actor:row.actor||"unknown",
      repository:snapshot.repository,
      url:row.url||"",
      summary:row.summary||"GitHub delivered a repository fork event.",
      account:null,
      details:{source:row.source||"github-event-stream",evidence:"GitHub event metadata; no network or device identifiers are supplied."}
    });
  }
  log.sort((a,b)=>(Date.parse(b.detected_at||b.created_at||"")||0)-(Date.parse(a.detected_at||a.created_at||"")||0));
  return {
    service:snapshot.service,status:snapshot.status,repository:snapshot.repository,last_checked:snapshot.last_checked,
    counts:snapshot.counts,activity_log:log.slice(0,bounded),
    unusual_activity:(snapshot.unusual_activity||[]).slice(0,bounded),
    forks:(snapshot.forks||[]).slice(0,100),
    timeline:snapshot.timeline||[],
    ai_activity:snapshot.ai_activity||{},
    identity_limits:snapshot.identity_limits||COPYGUARD_IDENTITY_LIMITS
  };
}

async function getCopyGuardTracker(db){
  const raw=await getState(db,COPYGUARD_TRACKER_STATE_KEY);
  let snapshot=safeParse(raw,null);
  if(!snapshot||typeof snapshot!=="object")snapshot=null;
  const persistedRepository=String(snapshot&&snapshot.repository||COPYGUARD_REPOSITORY);
  const persistedSnapshot=await getLatestPersistedCopyGuardSnapshot(db,persistedRepository);
  const snapshotTime=Date.parse(snapshot&&snapshot.last_checked||"");
  const persistedTime=Date.parse(persistedSnapshot&&persistedSnapshot.last_checked||"");
  if(persistedSnapshot&&typeof persistedSnapshot==="object"&&
    (!snapshot||!Number.isFinite(snapshotTime)||(Number.isFinite(persistedTime)&&persistedTime>snapshotTime))){
    snapshot=persistedSnapshot;
  }
  if(snapshot&&typeof snapshot==="object"){
    const [persistedTimeline,persistedActivity]=await Promise.all([
      getPersistedCopyGuardTimeline(db,snapshot.repository),
      getPersistedCopyGuardActivity(db,snapshot.repository,200)
    ]);
    const activityById=new Map();
    for(const item of [...persistedActivity,...(Array.isArray(snapshot.activity_log)?snapshot.activity_log:[])]){
      if(item&&item.id)activityById.set(String(item.id),item);
    }
    const activityLog=Array.from(activityById.values())
      .sort((a,b)=>(Date.parse(b.detected_at||b.created_at||"")||0)-(Date.parse(a.detected_at||a.created_at||"")||0))
      .slice(0,200);
    const age=Math.max(0,Date.now()-Date.parse(snapshot.last_checked||0));
    return {
      ...snapshot,
      counts:{forks_total:0,forks_observed:0,pull_requests_total:0,pull_requests_observed:0,potential_copy_matches:0,unusual_activity:0,activity_log_events:0,...(snapshot.counts||{})},
      activity_log:activityLog,
      unusual_activity:Array.isArray(snapshot.unusual_activity)?snapshot.unusual_activity:[],
      ai_activity:snapshot.ai_activity||{service:"FLASH CLAUDE ACTIVITY GUARD",status:"waiting_for_first_scan",counts:{bot_commits:0,bot_pull_requests:0,claude_workflow_runs:0},pull_requests:[],commits:[],workflow_runs:[],activity_log:[],errors:[],limitations:["Only the official claude[bot] identity can be reliably attributed."]},
      timeline:persistedTimeline.length?persistedTimeline:(Array.isArray(snapshot.timeline)?snapshot.timeline:[]),
      persistence:{scan_history:"d1",activity_history:"d1",retention_scans:200,retention_activity_days:90},
      identity_limits:snapshot.identity_limits||COPYGUARD_IDENTITY_LIMITS,
      cache_age_seconds:Number.isFinite(age)?Math.floor(age/1000):null,
      cache_ttl_seconds:Math.floor(COPYGUARD_TRACKER_TTL_MS/1000)
    };
  }
  return {
    service:"FLASH COPYGUARD TRACKER",
    status:"waiting_for_first_scan",
    repository:COPYGUARD_REPOSITORY,
    last_checked:null,
    cache_age_seconds:null,
    cache_ttl_seconds:Math.floor(COPYGUARD_TRACKER_TTL_MS/1000),
    counts:{forks_total:0,forks_observed:0,pull_requests_total:0,pull_requests_observed:0,potential_copy_matches:0,unusual_activity:0,activity_log_events:0},
    forks:[],pull_requests:[],potential_copies:[],activity_log:[],unusual_activity:[],
    ai_activity:{service:"FLASH CLAUDE ACTIVITY GUARD",status:"waiting_for_first_scan",agent:"Claude Code",counts:{bot_commits:0,bot_pull_requests:0,claude_workflow_runs:0,retained_events:0},pull_requests:[],commits:[],workflow_runs:[],activity_log:[],errors:[],limitations:["Only the official claude[bot] identity can be reliably attributed."]},
    timeline:[],
    identity_limits:COPYGUARD_IDENTITY_LIMITS,
    coverage:{forks:"waiting",pull_requests:"waiting",code_search:"waiting"},
    errors:[]
  };
}

async function getCopyGuardAIActivity(db){
  const snapshot=await getCopyGuardTracker(db);
  const rows=await db.prepare(
    "SELECT event_key,event_type,action,repository,actor,created_at,received_at,summary,url,source " +
    "FROM telemetry_events WHERE repository=? AND LOWER(actor)=? " +
    "AND event_type IN ('PullRequestEvent','PushEvent','IssueCommentEvent','WorkflowRunEvent') " +
    "ORDER BY created_at DESC LIMIT ?"
  ).bind(snapshot.repository,"claude[bot]",100).all();
  const webhookEvents=(rows.results||[]).map(row=>({
    id:"claude_webhook:"+String(row.event_key||""),
    type:"claude_github_webhook",
    severity:"blocked_identity",
    matching_method:"verified_repository_webhook_actor",
    created_at:row.created_at,
    detected_at:row.received_at,
    actor:row.actor,
    repository:row.repository||snapshot.repository,
    url:row.url||"",
    event_type:row.event_type,
    action:row.action||"",
    source:row.source||"github-webhook",
    summary:row.summary||"A verified GitHub webhook was attributed to claude[bot]."
  }));
  const ai=snapshot.ai_activity||{};
  const merged=[...(ai.activity_log||[]),...webhookEvents]
    .reduce((items,item)=>{if(!items.some(existing=>existing.id===item.id))items.push(item);return items;},[])
    .sort((a,b)=>(Date.parse(b.detected_at||b.created_at||"")||0)-(Date.parse(a.detected_at||a.created_at||"")||0))
    .slice(0,100);
  return {
    service:"FLASH CLAUDE ACTIVITY GUARD",
    repository:snapshot.repository,
    last_checked:ai.last_checked||snapshot.last_checked,
    last_webhook_event:webhookEvents[0]&&webhookEvents[0].detected_at||null,
    ai_activity:{
      ...ai,
      activity_log:merged,
      webhook_events:webhookEvents,
      counts:{...(ai.counts||{}),webhook_events:webhookEvents.length,retained_events:merged.length}
    },
    enforcement:{
      target_identity:"claude[bot]",
      action:"close PRs authored by or containing commits authored/committed by the exact official bot identity",
      workflow:"/.github/workflows/claude-contribution-guard.yml",
      direct_push_protection:"requires the repository main-branch ruleset; not currently configured"
    }
  };
}

async function enrichForkOwners(env,forks,previousForks){
  const previous=new Map((previousForks||[]).map(item=>[item.full_name,item]));
  const now=Date.now(),checkedAt=isoNow();
  const enriched=forks.map(fork=>{
    const old=previous.get(fork.full_name)||{};
    return {
      ...fork,
      owner_profile:old.owner_profile||null,
      owner_profile_status:old.owner_profile_status||"pending",
      owner_profile_checked_at:old.owner_profile_checked_at||null
    };
  });
  const candidates=enriched.filter(fork=>{
    if(!fork.owner||fork.owner_profile)return false;
    const checked=Date.parse(fork.owner_profile_checked_at||"");
    return !Number.isFinite(checked)||now-checked>=24*60*60*1000;
  }).slice(0,8);
  const profiles=await Promise.allSettled(candidates.map(fork=>
    githubFetch(env,"/users/"+encodeURIComponent(fork.owner))
  ));
  for(let index=0;index<candidates.length;index++){
    const fork=candidates[index],result=profiles[index];
    fork.owner_profile_checked_at=checkedAt;
    if(result.status!=="fulfilled"||!result.value||typeof result.value!=="object"){
      fork.owner_profile_status="unavailable";
      continue;
    }
    const user=result.value;
    const publicEmail=typeof user.email==="string"&&user.email.includes("@")?user.email.slice(0,254):null;
    fork.owner_profile={
      id:Number.isFinite(Number(user.id))?Number(user.id):null,
      login:String(user.login||fork.owner).slice(0,100),
      name:String(user.name||"").slice(0,160),
      html_url:String(user.html_url||"").startsWith("https://github.com/")?String(user.html_url):"",
      avatar_url:String(user.avatar_url||"").startsWith("https://")?String(user.avatar_url):"",
      public_email:publicEmail,
      email_visibility:publicEmail?"publicly_listed":"not_publicly_disclosed",
      created_at:user.created_at||null,
      type:String(user.type||"User").slice(0,40),
      public_repos:Number(user.public_repos||0),
      followers:Number(user.followers||0),
      following:Number(user.following||0)
    };
    fork.owner_profile_status="public_profile_loaded";
  }
  return enriched;
}

async function inspectClaudeActivity(env,target,pullRequests,previousState){
  const candidates=(pullRequests||[]).slice(0,20);
  const commitCalls=candidates.map(pr=>githubFetch(env,"/repos/"+target+"/pulls/"+pr.number+"/commits?per_page=100"));
  const calls=await Promise.allSettled([
    ...commitCalls,
    githubFetch(env,"/repos/"+target+"/actions/runs?per_page=100")
  ]);
  const errors=[];
  const commits=[];
  for(let index=0;index<candidates.length;index++){
    const result=calls[index],pr=candidates[index];
    if(result.status==="rejected"){
      errors.push("PR #"+pr.number+" commit inspection: "+String(result.reason&&result.reason.message||result.reason).slice(0,140));
      continue;
    }
    if(!Array.isArray(result.value)){
      errors.push("PR #"+pr.number+" commit inspection returned an unexpected response.");
      continue;
    }
    for(const commit of result.value)commits.push({commit,pull_request:pr});
  }
  const runResult=calls[candidates.length];
  let workflowRuns=[];
  if(runResult.status==="fulfilled"&&Array.isArray(runResult.value&&runResult.value.workflow_runs)){
    workflowRuns=runResult.value.workflow_runs;
  }else if(runResult.status==="rejected"){
    errors.push("Workflow-run inspection: "+String(runResult.reason&&runResult.reason.message||runResult.reason).slice(0,160));
  }else{
    errors.push("Workflow-run inspection returned an unexpected response.");
  }
  return buildClaudeActivity({commits,pullRequests,workflowRuns,previous:previousState||{},errors,now:isoNow()});
}

async function refreshCopyGuardTracker(env){
  const db=env.DB;
  const previous=await getCopyGuardTracker(db);
  if(previous.last_checked&&Date.now()-Date.parse(previous.last_checked)<COPYGUARD_TRACKER_TTL_MS)return previous;
  const target=String(env.GITHUB_TRACKER_REPOSITORY||COPYGUARD_REPOSITORY).toLowerCase();
  if(!/^[a-z0-9_.-]+\/[a-z0-9_.-]+$/.test(target))throw new Error("GITHUB_TRACKER_REPOSITORY must be owner/repository.");
  const pullQuery=encodeURIComponent("repo:"+target+" is:pr");
  const markerQuery=encodeURIComponent(COPYGUARD_SOURCE_FINGERPRINT+" in:file");
  const calls=await Promise.allSettled([
    githubFetch(env,"/repos/"+target),
    githubFetch(env,"/repos/"+target+"/forks?per_page=100&sort=newest"),
    githubFetch(env,"/repos/"+target+"/pulls?state=all&per_page=100&sort=updated&direction=desc"),
    githubFetch(env,"/search/issues?q="+pullQuery+"&per_page=1"),
    githubFetch(env,"/search/code?q="+markerQuery+"&per_page=100")
  ]);
  const [metaResult,forkResult,pullResult,pullCountResult,copyResult]=calls;
  const errors=[];
  const meta=metaResult.status==="fulfilled"?metaResult.value:null;
  const rawForks=forkResult.status==="fulfilled"&&Array.isArray(forkResult.value)?forkResult.value:[];
  const rawPulls=pullResult.status==="fulfilled"&&Array.isArray(pullResult.value)?pullResult.value:[];
  const rawCopies=copyResult.status==="fulfilled"&&Array.isArray(copyResult.value.items)?copyResult.value.items:[];
  if(metaResult.status==="rejected")errors.push("repository metadata: "+String(metaResult.reason&&metaResult.reason.message||metaResult.reason).slice(0,180));
  if(forkResult.status==="rejected")errors.push("fork listing: "+String(forkResult.reason&&forkResult.reason.message||forkResult.reason).slice(0,180));
  if(pullResult.status==="rejected")errors.push("pull request listing: "+String(pullResult.reason&&pullResult.reason.message||pullResult.reason).slice(0,180));
  if(pullCountResult.status==="rejected")errors.push("pull request count: "+String(pullCountResult.reason&&pullCountResult.reason.message||pullCountResult.reason).slice(0,180));
  if(copyResult.status==="rejected")errors.push("GitHub code search: "+String(copyResult.reason&&copyResult.reason.message||copyResult.reason).slice(0,180));
  const now=isoNow();
  const forks=rawForks.map(item=>({
    full_name:String(item.full_name||"").slice(0,200),
    owner:String(item.owner&&item.owner.login||"").slice(0,100),
    html_url:String(item.html_url||""),
    description:String(item.description||"").slice(0,280),
    created_at:item.created_at||null,
    updated_at:item.updated_at||null,
    default_branch:String(item.default_branch||"").slice(0,100),
    owner_id:Number.isFinite(Number(item.owner&&item.owner.id))?Number(item.owner.id):null,
    owner_type:String(item.owner&&item.owner.type||"").slice(0,40),
    owner_avatar_url:String(item.owner&&item.owner.avatar_url||"").startsWith("https://")?String(item.owner.avatar_url):"",
    owner_profile_url:String(item.owner&&item.owner.html_url||"").startsWith("https://github.com/")?String(item.owner.html_url):""
  })).filter(item=>item.full_name&&item.html_url.startsWith("https://github.com/"));
  const pullRequests=rawPulls.map(item=>({
    number:Number(item.number||0),
    title:String(item.title||"").slice(0,240),
    state:String(item.state||"unknown"),
    draft:Boolean(item.draft),
    merged:Boolean(item.merged_at),
    user:String(item.user&&item.user.login||"").slice(0,100),
    user_id:Number.isFinite(Number(item.user&&item.user.id))?Number(item.user.id):null,
    html_url:String(item.html_url||""),
    created_at:item.created_at||null,
    updated_at:item.updated_at||null,
    merged_at:item.merged_at||null,
    head:String(item.head&&item.head.label||"").slice(0,160),
    base:String(item.base&&item.base.ref||"").slice(0,100)
  })).filter(item=>item.number&&item.html_url.startsWith("https://github.com/"));
  const potentialCopies=rawCopies.map(item=>({
    full_name:String(item.repository&&item.repository.full_name||"").slice(0,200),
    path:String(item.path||"").slice(0,300),
    html_url:String(item.html_url||""),
    repository_url:String(item.repository&&item.repository.html_url||""),
    matched_marker:COPYGUARD_SOURCE_FINGERPRINT
  })).filter(item=>item.full_name&&item.full_name.toLowerCase()!==target&&item.html_url.startsWith("https://github.com/"));
  const profiledForks=await enrichForkOwners(env,forks,previous.forks||[]);
  const trackedForks=trackedEntries(profiledForks,previous.forks||[],item=>item.full_name,now).map(assessForkActivity);
  const trackedPulls=trackedEntries(pullRequests,previous.pull_requests||[],item=>String(item.number),now);
  const trackedCopies=trackedEntries(potentialCopies,previous.potential_copies||[],item=>item.full_name+"/"+item.path,now);
  const activityLog=buildCopyGuardActivityLog({
    previous,
    forks:trackedForks,
    pullRequests:trackedPulls,
    potentialCopies:trackedCopies,
    now
  });
  const aiActivity=await inspectClaudeActivity(env,target,trackedPulls,previous.ai_activity);
  const unifiedActivityLog=[...activityLog,...(aiActivity.activity_log||[])]
    .reduce((items,item)=>{if(!items.some(existing=>existing.id===item.id))items.push(item);return items;},[])
    .sort((a,b)=>(Date.parse(b.detected_at||b.created_at||"")||0)-(Date.parse(a.detected_at||a.created_at||"")||0))
    .slice(0,200);
  const pullTotal=pullCountResult.status==="fulfilled"&&Number.isFinite(Number(pullCountResult.value&&pullCountResult.value.total_count))
    ?Number(pullCountResult.value.total_count):Number(previous.counts&&previous.counts.pull_requests_total||pullRequests.length);
  const status=errors.length===0?"healthy":(meta||forks.length||pullRequests.length?"partial":"degraded");
  const snapshot={
    service:"FLASH COPYGUARD TRACKER",status,repository:target,last_checked:now,
    marker:COPYGUARD_SOURCE_FINGERPRINT,
    counts:{
      forks_total:meta&&Number.isFinite(Number(meta.forks_count))?Number(meta.forks_count):Number(previous.counts&&previous.counts.forks_total||forks.length),
      forks_observed:trackedForks.length,
      pull_requests_total:pullTotal,
      pull_requests_observed:trackedPulls.length,
      potential_copy_matches:copyResult.status==="fulfilled"?trackedCopies.length:Number(previous.counts&&previous.counts.potential_copy_matches||trackedCopies.length),
      unusual_activity:activityLog.filter(item=>item.severity==="review").length,
      activity_log_events:unifiedActivityLog.length,
      claude_bot_commits:aiActivity.counts.bot_commits,
      claude_bot_pull_requests:aiActivity.counts.bot_pull_requests,
      claude_workflow_runs:aiActivity.counts.claude_workflow_runs
    },
    forks:trackedForks.slice(0,100),
    pull_requests:trackedPulls.slice(0,100),
    potential_copies:(copyResult.status==="fulfilled"?trackedCopies:(previous.potential_copies||[])).slice(0,100),
    activity_log:unifiedActivityLog,
    ai_activity:aiActivity,
    timeline:buildCopyGuardTimeline(previous.timeline||[],{
      forks_total:meta&&Number.isFinite(Number(meta.forks_count))?Number(meta.forks_count):Number(previous.counts&&previous.counts.forks_total||forks.length),
      forks_observed:trackedForks.length,
      pull_requests_total:pullTotal,
      source_matches:copyResult.status==="fulfilled"?trackedCopies.length:Number(previous.counts&&previous.counts.potential_copy_matches||trackedCopies.length),
      review_flags:activityLog.filter(item=>item.severity==="review").length,
      claude_bot_commits:aiActivity.counts.bot_commits,
      claude_bot_pull_requests:aiActivity.counts.bot_pull_requests,
      claude_workflow_runs:aiActivity.counts.claude_workflow_runs
    },now),
    unusual_activity:activityLog.filter(item=>item.severity==="review"),
    identity_limits:COPYGUARD_IDENTITY_LIMITS,
    coverage:{
      forks:forkResult.status==="fulfilled"?(rawForks.length===100?"first_100_observed":"complete_page"):"unavailable",
      pull_requests:pullResult.status==="fulfilled"?(rawPulls.length===100?"first_100_observed":"complete_page"):"unavailable",
      pull_request_count:pullCountResult.status==="fulfilled"?"available":"unavailable",
      code_search:copyResult.status==="fulfilled"?"available":"unavailable"
    },
    errors
  };
  await persistCopyGuardSnapshot(db,snapshot);
  await setState(db,COPYGUARD_TRACKER_STATE_KEY,JSON.stringify(snapshot));
  return snapshot;
}

function configuredPeers(env){
  const raw=env.SYNC_PEERS||"[]";
  let values;
  try{values=Array.isArray(raw)?raw:JSON.parse(raw);}catch{values=String(raw).split(",").map(x=>x.trim()).filter(Boolean);}
  if(!Array.isArray(values))return [];
  const peers=[];
  for(const value of values){
    try{
      const url=new URL(String(value));
      if(url.protocol!=="https:"||url.username||url.password||url.search||url.hash)continue;
      const clean=(url.origin+url.pathname).replace(/\/+$/,"");
      if(clean&&!peers.includes(clean))peers.push(clean);
    }catch{}
    if(peers.length>=MAX_SYNC_PEERS)break;
  }
  return peers;
}
function nodeId(env){return String(env.SYNC_NODE_ID||env.GITHUB_USERNAME||"flashhez777-primary").slice(0,80);}
async function eventStatements(db,parts,source,deliveryId=null,fallbackId="",env=null){
  const key=await eventFingerprint(parts,fallbackId),origin=nodeId(env||{});
  const payload={
    event_key:key,event_type:String(parts.type||"UnknownEvent").slice(0,80),action:String(parts.action||"").slice(0,80),
    repository:String(parts.repository||"").slice(0,200),actor:String(parts.actor||"").slice(0,100),
    created_at:parts.createdAt||isoNow(),summary:String(parts.summary||parts.type||"Event").slice(0,500),
    url:String(parts.url||"").slice(0,2000),instance_url:instanceOrigin(parts.instance_url,"https://github.com"),origin_node:origin
  };
  const statements=[db.prepare("INSERT OR IGNORE INTO telemetry_events(event_key,delivery_id,event_type,action,repository,actor,created_at,received_at,summary,url,source,instance_url,origin_node) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)")
    .bind(key,deliveryId,payload.event_type,payload.action,payload.repository,payload.actor,payload.created_at,isoNow(),payload.summary,payload.url,source,payload.instance_url,origin)];
  if(env&&source!=="federation"){
    const serialized=JSON.stringify(payload),now=isoNow();
    for(const peer of configuredPeers(env)){
      statements.push(db.prepare("INSERT OR IGNORE INTO sync_outbox(peer_url,event_key,payload,attempts,next_attempt_at,last_error,delivered_at,created_at) VALUES(?,?,?,0,?,'',NULL,?)")
        .bind(peer,key,serialized,now,now));
    }
  }
  return statements;
}
async function hmacSignature(secret,message){
  const key=await crypto.subtle.importKey("raw",new TextEncoder().encode(secret),{name:"HMAC",hash:"SHA-256"},false,["sign"]);
  const digest=await crypto.subtle.sign("HMAC",key,new TextEncoder().encode(message));
  return "sha256="+Array.from(new Uint8Array(digest)).map(x=>x.toString(16).padStart(2,"0")).join("");
}
async function verifySyncSignature(secret,timestamp,raw,signature,nowSeconds=Math.floor(Date.now()/1000)){
  if(!secret||!timestamp||!signature||!/^\d+$/.test(timestamp)||!signature.startsWith("sha256="))return false;
  const seconds=Number(timestamp),hex=signature.slice(7);
  if(!Number.isSafeInteger(seconds)||Math.abs(nowSeconds-seconds)>300||! /^[a-f0-9]{64}$/i.test(hex))return false;
  const key=await crypto.subtle.importKey("raw",new TextEncoder().encode(secret),{name:"HMAC",hash:"SHA-256"},false,["verify"]);
  const supplied=new Uint8Array(hex.match(/.{2}/g).map(x=>parseInt(x,16)));
  const body=new TextDecoder().decode(raw);
  return crypto.subtle.verify("HMAC",key,supplied,new TextEncoder().encode(timestamp+"."+body));
}
async function dispatchOutbox(env){
  const peers=configuredPeers(env),secret=env.SYNC_SHARED_SECRET,db=env.DB;
  if(!peers.length)return {enabled:false,configured_peers:0,pending_events:0,peers:[]};
  if(!secret)return {enabled:false,misconfigured:true,configured_peers:peers.length,pending_events:0,peers:[]};
  const peerResults=[];
  for(const peer of peers){
    const rows=await db.prepare("SELECT event_key,payload,attempts FROM sync_outbox WHERE peer_url=? AND delivered_at IS NULL AND next_attempt_at<=? ORDER BY created_at ASC LIMIT ?")
      .bind(peer,isoNow(),MAX_SYNC_EVENTS).all();
    const batchRows=rows.results||[];
    let sentRows=[];
    try{
      const timestamp=String(Math.floor(Date.now()/1000));
      const base={version:1,node_id:nodeId(env),batch_id:crypto.randomUUID(),sent_at:isoNow()};
      const selected=[];
      let body=JSON.stringify({...base,events:[]});
      for(const row of batchRows){
        const event=safeParse(row.payload,null);
        if(!event)continue;
        const candidate=JSON.stringify({...base,events:[...selected.map(x=>x.event),event]});
        if(new TextEncoder().encode(candidate).byteLength>MAX_SYNC_BYTES)break;
        selected.push({row,event});
        body=candidate;
      }
      if(batchRows.length&&!selected.length)throw new Error("A queued event exceeds the peer payload limit.");
      sentRows=selected.map(x=>x.row);
      const signature=await hmacSignature(secret,timestamp+"."+body);
      const response=await fetch(peer+"/api/v1/sync",{method:"POST",headers:{"content-type":"application/json","x-flash-sync-timestamp":timestamp,"x-flash-sync-signature":signature},body,redirect:"error",signal:AbortSignal.timeout(15000)});
      if(!response.ok)throw new Error("Peer returned HTTP "+response.status);
      const acknowledgement=await response.json().catch(()=>null);
      if(!acknowledgement||acknowledgement.accepted!==true||
        (acknowledgement.duplicate!==true&&Number(acknowledgement.received)!==sentRows.length)){
        throw new Error("Peer returned an invalid sync acknowledgement.");
      }
      const now=isoNow();
      const updates=sentRows.map(row=>db.prepare("UPDATE sync_outbox SET delivered_at=?,last_error='' WHERE peer_url=? AND event_key=? AND delivered_at IS NULL").bind(now,peer,row.event_key));
      if(updates.length)await db.batch(updates);
      const pending=await db.prepare("SELECT COUNT(*) AS count FROM sync_outbox WHERE peer_url=? AND delivered_at IS NULL").bind(peer).first();
      await db.prepare("INSERT INTO sync_peer_state(peer_url,last_attempt,last_success,status,last_error) VALUES(?,?,?,'healthy','') ON CONFLICT(peer_url) DO UPDATE SET last_attempt=excluded.last_attempt,last_success=excluded.last_success,status='healthy',last_error=''")
        .bind(peer,now,now).run();
      peerResults.push({url:peer,status:"healthy",sent:sentRows.length,pending:Number((pending&&pending.count)||0)});
    }catch(error){
      const now=Date.now(),attemptRows=sentRows.length?sentRows:batchRows;
      const updates=attemptRows.map(row=>{
        const attempts=Number(row.attempts||0)+1,delay=Math.min(3600,Math.pow(2,Math.min(attempts,10))*15);
        return db.prepare("UPDATE sync_outbox SET attempts=?,next_attempt_at=?,last_error=? WHERE peer_url=? AND event_key=? AND delivered_at IS NULL")
          .bind(attempts,new Date(now+delay*1000).toISOString(),String(error&&error.message||error).slice(0,500),peer,row.event_key);
      });
      if(updates.length)await db.batch(updates);
      await db.prepare("INSERT INTO sync_peer_state(peer_url,last_attempt,last_success,status,last_error) VALUES(?,?,NULL,'degraded',?) ON CONFLICT(peer_url) DO UPDATE SET last_attempt=excluded.last_attempt,status='degraded',last_error=excluded.last_error")
        .bind(peer,isoNow(),String(error&&error.message||error).slice(0,500)).run();
      const pending=await db.prepare("SELECT COUNT(*) AS count FROM sync_outbox WHERE peer_url=? AND delivered_at IS NULL").bind(peer).first();
      peerResults.push({url:peer,status:"degraded",sent:0,pending:Number((pending&&pending.count)||0),error:String(error&&error.message||error).slice(0,160)});
    }
  }
  const total=await db.prepare("SELECT COUNT(*) AS count FROM sync_outbox WHERE delivered_at IS NULL").first();
  return {enabled:true,configured_peers:peers.length,pending_events:Number((total&&total.count)||0),peers:peerResults};
}
async function federationHealth(db,env){
  const peers=configuredPeers(env);
  const known=await db.prepare("SELECT COUNT(*) AS count FROM sync_nodes").first();
  if(!peers.length)return {enabled:false,configured_peers:0,known_nodes:Number((known&&known.count)||0),pending_events:0,status:"disabled",peers:[]};
  if(!env.SYNC_SHARED_SECRET)return {enabled:false,misconfigured:true,configured_peers:peers.length,known_nodes:Number((known&&known.count)||0),pending_events:0,status:"misconfigured",peers:[]};
  const states=await db.prepare("SELECT peer_url,last_attempt,last_success,status,last_error FROM sync_peer_state").all();
  const nodeRows=await db.prepare("SELECT node_id,last_seen_at,events_received,last_batch_id,last_error FROM sync_nodes ORDER BY last_seen_at DESC LIMIT 50").all();
  const nodes=(nodeRows.results||[]).map(row=>{
    const seconds=Math.max(0,Math.floor((Date.now()-Date.parse(row.last_seen_at))/1000));
    return {...row,seconds_since_seen:seconds,status:seconds>180?"stale":"healthy"};
  });
  const nodeCount=known;
  const stateMap=new Map((states.results||[]).map(x=>[x.peer_url,x]));
  const peersWithCounts=await Promise.all(peers.map(async peer=>{
    const row=await db.prepare("SELECT COUNT(*) AS count FROM sync_outbox WHERE peer_url=? AND delivered_at IS NULL").bind(peer).first();
    const state=stateMap.get(peer)||{};
    return {url:peer,status:state.status||"pending",last_attempt:state.last_attempt||null,last_success:state.last_success||null,pending:Number((row&&row.count)||0),last_error:state.last_error||""};
  }));
  const pending=peersWithCounts.reduce((sum,x)=>sum+x.pending,0);
  const status=peersWithCounts.some(x=>x.status==="degraded")?"degraded":(peersWithCounts.some(x=>x.status!=="healthy")?"pending":"healthy");
  return {enabled:true,configured_peers:peers.length,known_nodes:Number((nodeCount&&nodeCount.count)||0),pending_events:pending,status,peers:peersWithCounts,nodes};
}
async function handleSync(request,env){
  if(request.method!=="POST")return json({error:"POST required"},405);
  if(!env.SYNC_SHARED_SECRET)return json({error:"Federated sync is not enabled on this node"},503);
  const length=Number(request.headers.get("content-length")||0);
  if(length>MAX_SYNC_BYTES)return json({error:"Payload too large"},413);
  const raw=await request.arrayBuffer();
  if(raw.byteLength>MAX_SYNC_BYTES)return json({error:"Payload too large"},413);
  const timestamp=request.headers.get("x-flash-sync-timestamp")||"",signature=request.headers.get("x-flash-sync-signature")||"";
  if(!await verifySyncSignature(env.SYNC_SHARED_SECRET,timestamp,raw,signature))return json({error:"Invalid or expired sync signature"},401);
  const envelope=safeParse(new TextDecoder().decode(raw),null);
  if(!envelope||envelope.version!==1||typeof envelope.node_id!=="string"||envelope.node_id.length<3||envelope.node_id.length>80||envelope.node_id===nodeId(env)||!Array.isArray(envelope.events)||envelope.events.length>MAX_SYNC_EVENTS||typeof envelope.batch_id!=="string"||envelope.batch_id.length>100)return json({error:"Invalid sync envelope"},400);
  const seen=await env.DB.prepare("SELECT batch_id FROM sync_batches WHERE batch_id=?").bind(envelope.batch_id).first();
  if(seen)return json({accepted:true,duplicate:true,received:0},202);
  const statements=[];
  for(const event of envelope.events){
    if(!event||typeof event.event_key!=="string"||! /^[a-f0-9]{64}$/i.test(event.event_key)||!ALLOWED_NORMALIZED_TYPES.has(event.event_type)||!repositoryAllowed(env,event.repository)||typeof event.created_at!=="string"||!Number.isFinite(Date.parse(event.created_at))||typeof event.summary!=="string"||event.summary.length>500)return json({error:"Invalid event in sync batch"},400);
    const instance=instanceOrigin(event.instance_url,env.GITHUB_WEB_URL||"https://github.com");
    const safeUrl=event.url?String(event.url).slice(0,2000):"";
    if(safeUrl&&!safeUrl.startsWith("https://"))return json({error:"Event URL must use HTTPS"},400);
    statements.push(env.DB.prepare("INSERT OR IGNORE INTO telemetry_events(event_key,delivery_id,event_type,action,repository,actor,created_at,received_at,summary,url,source,instance_url,origin_node) VALUES(?,NULL,?,?,?,?,?,?,?,?,?,?,?)")
      .bind(event.event_key,event.event_type,String(event.action||"").slice(0,80),event.repository,String(event.actor||"").slice(0,100),event.created_at,isoNow(),event.summary,safeUrl,"federation",instance,envelope.node_id));
  }
  statements.push(env.DB.prepare("INSERT OR IGNORE INTO sync_batches(batch_id,node_id,received_at,event_count) VALUES(?,?,?,?)").bind(envelope.batch_id,envelope.node_id,isoNow(),envelope.events.length));
  statements.push(env.DB.prepare("INSERT INTO sync_nodes(node_id,last_seen_at,events_received,last_batch_id,last_error) VALUES(?,?,? ,?,'') ON CONFLICT(node_id) DO UPDATE SET last_seen_at=excluded.last_seen_at,events_received=sync_nodes.events_received+excluded.events_received,last_batch_id=excluded.last_batch_id,last_error=''")
    .bind(envelope.node_id,isoNow(),envelope.events.length,envelope.batch_id));
  await env.DB.batch(statements);
  return json({accepted:true,duplicate:false,received:envelope.events.length,node_id:nodeId(env)},202);
}
const ALLOWED_NORMALIZED_TYPES=new Set(["PushEvent","PullRequestEvent","IssuesEvent","IssueCommentEvent","ReleaseEvent","CreateEvent","DeleteEvent","WatchEvent","ForkEvent","WorkflowRunEvent"]);
function relativeTime(value){
  if(!value) return "NO PUBLIC ACTIVITY RECORDED";
  const sec=Math.max(0,Math.floor((Date.now()-new Date(value).getTime())/1000));
  if(!Number.isFinite(sec)) return "TIME UNKNOWN";
  if(sec<60) return sec+"s AGO";if(sec<3600)return Math.floor(sec/60)+"m AGO";
  if(sec<86400)return Math.floor(sec/3600)+"h AGO";return Math.floor(sec/86400)+"d AGO";
}
async function collectTelemetry(env){
  const username=env.GITHUB_USERNAME||"flashhez777",db=env.DB,previous=await latestSnapshot(db),errors=[];
  let profile=previous?previous.profile:{followers:0,public_repositories:0,following:0};
  let repositories=previous?previous.repositories:{observed:0,stars:0,forks:0,capped:false};
  const lastPublicFeedPoll=await getState(db,"last_public_feed_poll");
  const lastPublicFeedAt=Date.parse(lastPublicFeedPoll||"");
  const pollPublicFeed=!Number.isFinite(lastPublicFeedAt) || (Date.now()-lastPublicFeedAt>=5*60*1000);
  const results=await Promise.allSettled([
    githubFetch(env,"/users/"+encodeURIComponent(username)),
    listOwnedRepositories(env,username),
    pollPublicFeed
      ? githubFetch(env,"/users/"+encodeURIComponent(username)+"/events/public?per_page=100&page=1")
      : Promise.resolve({skipped:true}),
    env.GITHUB_API_TOKEN?githubFetch(env,"/user"):Promise.resolve(null)
  ]);
  let ownerProfileVerified=false;
  if(results[0].status==="fulfilled"){
    const x=results[0].value;
    profile={followers:Number(x.followers||0),public_repositories:Number(x.public_repos||0),following:Number(x.following||0),followers_status:"public_api"};
    const owner=results[3]&&results[3].status==="fulfilled"?results[3].value:null;
    if(owner&&String(owner.login||"").toLowerCase()===String(username).toLowerCase()){
      profile.followers=Number(owner.followers||0);
      profile.following=Number(owner.following||0);
      profile.followers_status="verified_owner_token";
      ownerProfileVerified=true;
    }else if(profile.followers===0){
      profile.followers=null;
      profile.followers_status="owner_token_required";
    }
    if(!ownerProfileVerified&&profile.following===0)profile.following=null;
  }else errors.push("profile: "+String(results[0].reason));
  if(results[1].status==="fulfilled"){
    const x=results[1].value;repositories={observed:x.repositories.length,stars:x.repositories.reduce((a,b)=>a+Number(b.stargazers_count||0),0),forks:x.repositories.reduce((a,b)=>a+Number(b.forks_count||0),0),capped:x.capped};
  }else errors.push("repositories: "+String(results[1].reason));
  if(results[2].status==="fulfilled"&&Array.isArray(results[2].value)){
    const statements=[];
    const apiBase=String(env.GITHUB_API_URL||API).replace(/\/+$/,"");
    for(const event of results[2].value) statements.push(...await eventStatements(db,apiEventParts(event,env.GITHUB_WEB_URL||"https://github.com"),"github-public-events",null,event.id||"",env));
    for(let i=0;i<statements.length;i+=50) await db.batch(statements.slice(i,i+50));
    await setState(db,"last_public_feed_poll",isoNow());
  }else if(results[2].status!=="fulfilled"){
    errors.push("public_events: "+String(results[2].reason));
  }

  const counts=await db.prepare("SELECT COUNT(*) AS events_7d,SUM(CASE WHEN event_type IN ('PushEvent','push') THEN 1 ELSE 0 END) AS pushes_7d FROM telemetry_events WHERE created_at>=?")
    .bind(new Date(Date.now()-7*86400000).toISOString()).first();
  const latest=await db.prepare("SELECT event_type,action,repository,actor,created_at,summary,url,source FROM telemetry_events ORDER BY created_at DESC LIMIT 1").first();
  const oldHealth=safeParse(await getState(db,"sync_health"),{});
  const now=isoNow(),lastGood=errors.length===0?now:(oldHealth.last_successful_sync||(previous&&previous.last_successful_sync)||null);
  const snapshot={
    schema_version:2,username,visibility:"public_data_only",generated_at:now,
    status:errors.length===0?"healthy":"degraded",last_successful_sync:lastGood,
    profile,repositories,
    activity:{
      events_7d:Number((counts&&counts.events_7d)||0),
      pushes_7d:Number((counts&&counts.pushes_7d)||0),
      latest:latest?{type:latest.event_type,action:latest.action,repository:latest.repository,actor:latest.actor,created_at:latest.created_at,summary:latest.summary,url:latest.url,source:latest.source,relative:relativeTime(latest.created_at)}:null
    },
    collection:{
      github_profile:results[0].status==="fulfilled"?"ok":"stale",
      owned_public_repositories:results[1].status==="fulfilled"?"ok":"stale",
      public_event_feed:results[2].status==="rejected"?"stale":(Array.isArray(results[2].value)?"ok":"cached"),
      event_feed_capped_by_api:results[2].status==="fulfilled"?results[2].value.length>=100:null,
      errors
    },
    source:"GitHub REST API and verified GitHub repository webhooks"
  };
  await db.prepare("INSERT INTO telemetry_snapshots(collected_at,followers,public_repositories,stars,forks,events_7d,pushes_7d,status,payload) VALUES(?,?,?,?,?,?,?,?,?)")
    .bind(now,Number(profile.followers??0),profile.public_repositories,repositories.stars,repositories.forks,snapshot.activity.events_7d,snapshot.activity.pushes_7d,snapshot.status,JSON.stringify(snapshot)).run();
  await setState(db,"last_attempt",now);
  await setState(db,"sync_health",JSON.stringify({status:snapshot.status,last_attempt:now,last_successful_sync:lastGood,errors}));
  if(errors.length===0){await setState(db,"last_successful_sync",now);await setState(db,"last_error","");}
  else await setState(db,"last_error",errors.join(" | "));
  const minute=new Date().getUTCMinutes(),hour=new Date().getUTCHours();
  if(minute===0&&hour%6===0){
    await db.batch([
      db.prepare("DELETE FROM telemetry_events WHERE created_at<?").bind(new Date(Date.now()-90*86400000).toISOString()),
      db.prepare("DELETE FROM telemetry_snapshots WHERE collected_at<?").bind(new Date(Date.now()-30*86400000).toISOString()),
      db.prepare("DELETE FROM webhook_deliveries WHERE received_at<?").bind(new Date(Date.now()-90*86400000).toISOString()),
      db.prepare("DELETE FROM sync_batches WHERE received_at<?").bind(new Date(Date.now()-90*86400000).toISOString()),
      db.prepare("DELETE FROM sync_outbox WHERE delivered_at IS NOT NULL AND delivered_at<?").bind(new Date(Date.now()-14*86400000).toISOString()),
      db.prepare("DELETE FROM sync_runs WHERE started_at<? AND status!='running'").bind(new Date(Date.now()-90*86400000).toISOString())
    ]);
  }
  return snapshot;
}
async function verifySignature(secret,raw,signature){
  if(!secret||!signature||!signature.startsWith("sha256="))return false;
  const hex=signature.slice(7);if(!/^[a-f0-9]{64}$/i.test(hex))return false;
  const key=await crypto.subtle.importKey("raw",new TextEncoder().encode(secret),{name:"HMAC",hash:"SHA-256"},false,["verify"]);
  const supplied=new Uint8Array(hex.match(/.{2}/g).map(x=>parseInt(x,16)));
  return crypto.subtle.verify("HMAC",key,supplied,raw);
}
async function handleWebhook(request,env){
  if(request.method!=="POST")return json({error:"POST required"},405);
  const length=Number(request.headers.get("content-length")||0);
  if(length>MAX_WEBHOOK_BYTES)return json({error:"Payload too large"},413);
  const raw=await request.arrayBuffer();if(raw.byteLength>MAX_WEBHOOK_BYTES)return json({error:"Payload too large"},413);
  if(!await verifySignature(env.GITHUB_WEBHOOK_SECRET,raw,request.headers.get("x-hub-signature-256")||""))return json({error:"Invalid webhook signature"},401);
  const name=request.headers.get("x-github-event")||"",delivery=request.headers.get("x-github-delivery")||"";
  if(!ALLOWED_EVENTS.has(name))return json({accepted:true,ignored:true,event:name},202);
  if(!delivery||delivery.length>128)return json({error:"Missing or invalid delivery id"},400);
  const body=safeParse(new TextDecoder().decode(raw),null);
  if(!body||typeof body!=="object")return json({error:"Invalid JSON payload"},400);
  const repo=(body.repository&&body.repository.full_name)||"";
  if(!repositoryAllowed(env,repo))return json({error:"Repository owner is not allowed"},403);
  const existing=await env.DB.prepare("SELECT delivery_id FROM webhook_deliveries WHERE delivery_id=?").bind(delivery).first();
  if(existing)return json({accepted:true,duplicate:true},202);
  const parts=webhookEventParts(name,body,env);
  if(name==="pull_request"&&body.pull_request&&body.pull_request.user&&body.pull_request.user.login){
    parts.actor=String(body.pull_request.user.login).slice(0,100);
  }
  const statements=[env.DB.prepare("INSERT OR IGNORE INTO webhook_deliveries(delivery_id,event_name,received_at) VALUES(?,?,?)").bind(delivery,name,isoNow()),...await eventStatements(env.DB,parts,"github-webhook",delivery,delivery,env)];
  await env.DB.batch(statements);
  return json({accepted:true,event:name,repository:repo},202);
}
async function getTelemetry(db,env){
  const rawSnapshot=await latestSnapshot(db);
  const rawProfile=rawSnapshot&&rawSnapshot.profile||{};
  const snapshot=rawSnapshot&&rawProfile.followers===0&&rawProfile.followers_status!=="verified_owner_token"
    ?{...rawSnapshot,profile:{...rawProfile,followers:null,followers_status:"owner_token_required"}}
    :rawSnapshot;
  const health=safeParse(await getState(db,"sync_health"),{status:"waiting_for_first_sync}),federation=await federationHealth(db,env);
  const events=await db.prepare("SELECT event_type,action,repository,actor,created_at,received_at,summary,url,source FROM telemetry_events ORDER BY created_at DESC LIMIT 20").all();
  const status=health.status==="healthy"&&["degraded","misconfigured","pending"].includes(federation.status)?"degraded":(health.status||"waiting_for_first_sync");
  return {service:{status,last_attempt:health.last_attempt||null,last_successful_sync:health.last_successful_sync||null,errors:health.errors||[],federation},snapshot,events:events.results||[]};
}
async function getHistory(db,limit){
  const rows=await db.prepare("SELECT collected_at,followers,public_repositories,stars,forks,events_7d,pushes_7d,status,payload FROM telemetry_snapshots ORDER BY id DESC LIMIT ?").bind(limit).all();
  return (rows.results||[]).reverse().map(row=>{
    const snapshot=safeParse(row.payload,{});
    const profile=snapshot&&snapshot.profile||{};
    const payloadFollowers=Object.prototype.hasOwnProperty.call(profile,"followers")?profile.followers:undefined;
    const payloadStatus=profile.followers_status||null;
    const rawFollowers=payloadFollowers!==undefined?payloadFollowers:(Number(row.followers)>0?Number(row.followers):null);
    const followers=rawFollowers===0&&payloadStatus!=="verified_owner_token"?null:rawFollowers;
    const followersStatus=payloadStatus||(followers===null?"owner_token_required":"legacy_unverified");
    return {
      collected_at:row.collected_at,
      followers,
      followers_status:followersStatus,
      public_repositories:Number(row.public_repositories||0),
      stars:Number(row.stars||0),
      forks:Number(row.forks||0),
      events_7d:Number(row.events_7d||0),
      pushes_7d:Number(row.pushes_7d||0),
      status:row.status
    };
  });
}
async function getDailyPushes(db){
  const cutoff=new Date(Date.now()-6*86400000).toISOString().slice(0,10);
  const rows=await db.prepare(
    "SELECT substr(created_at,1,10) AS day,COUNT(*) AS pushes FROM telemetry_events " +
    "WHERE event_type IN ('PushEvent','push') AND created_at>=? GROUP BY substr(created_at,1,10) ORDER BY day ASC"
  ).bind(cutoff).all();
  const counts=new Map((rows.results||[]).map(row=>[row.day,Number(row.pushes||0)]));
  const result=[];
  for(let offset=6;offset>=0;offset--){
    const date=new Date(Date.now()-offset*86400000);
    const day=date.toISOString().slice(0,10);
    result.push({date:day,label:date.toLocaleDateString("en-US",{weekday:"short",timeZone:"UTC"}).toUpperCase(),pushes:counts.get(day)||0});
  }
  return result;
}
function renderSVG(data){
  const s=data.snapshot||{},p=s.profile||{},r=s.repositories||{},a=s.activity||{},l=a.latest||{},status=(data.service&&data.service.status)||"waiting";
  const cards=[["FOLLOWERS",p.followers??"—",p.followers_status==="verified_owner_token"?"VERIFIED OWNER PROFILE":p.followers===null?"OWNER TOKEN REQUIRED":"PUBLIC PROFILE"],["PUBLIC REPOSITORIES",p.public_repositories??"—","PROFILE TOTAL"],["REPOSITORY STARS",r.stars??"—","OWNED PUBLIC REPOSITORIES"],["REPOSITORY FORKS",r.forks??"—","OWNED PUBLIC REPOSITORIES"]];
  const markup=cards.map((v,i)=>{const x=48+i*326;return '<g><rect x="'+x+'" y="88" width="300" height="106" rx="13" fill="#111110" stroke="#77756F" stroke-opacity=".5"/><text x="'+(x+18)+'" y="116" fill="#A19F96" font-size="10" letter-spacing="2">'+esc(v[0])+'</text><text x="'+(x+18)+'" y="160" fill="url(#silver)" font-family="Georgia,serif" font-size="36">'+esc(v[1])+'</text><text x="'+(x+18)+'" y="180" fill="#77756F" font-size="8" letter-spacing="1.2">'+esc(v[2])+'</text></g>';}).join("");
  return '<svg xmlns="http://www.w3.org/2000/svg" width="1400" height="330" viewBox="0 0 1400 330" role="img" aria-labelledby="title desc"><title id="title">FLASH — Live GitHub Telemetry</title><desc id="desc">Public GitHub profile metrics refreshed by a Cloudflare Worker. Last poll: '+esc(s.generated_at||"awaiting sync")+'</desc><defs><linearGradient id="background" x1="0" y1="0" x2="1" y2="1"><stop stop-color="#080808"/><stop offset=".55" stop-color="#1B1B1A"/><stop offset="1" stop-color="#070707"/></linearGradient><linearGradient id="silver" x1="0" y1="0" x2="0" y2="1"><stop stop-color="#F7F5F0"/><stop offset=".5" stop-color="#C9C6BE"/><stop offset="1" stop-color="#77756F"/></linearGradient></defs><rect width="1400" height="330" rx="22" fill="url(#background)"/><rect x="1" y="1" width="1398" height="328" rx="21" fill="none" stroke="#A19F96" stroke-opacity=".25"/><g font-family="Arial,Helvetica,sans-serif"><circle cx="55" cy="40" r="5" fill="#E7E4DC"><animate attributeName="opacity" values=".2;1;.2" dur="2s" repeatCount="indefinite"/></circle><text x="74" y="44" fill="#E7E4DC" font-size="12" letter-spacing="3">LIVE SIGNAL / '+esc(String(status).toUpperCase())+'</text><text x="1345" y="43" text-anchor="end" fill="#A19F96" font-size="9" letter-spacing="2">CLOUDFLARE WORKER · WEBHOOK + 1-MIN POLL</text>'+markup+'<text x="58" y="234" fill="#A19F96" font-size="10" letter-spacing="2">7-DAY ACTIVITY</text><text x="58" y="266" fill="url(#silver)" font-family="Georgia,serif" font-size="30">'+esc(a.pushes_7d??"—")+' PUSHES</text><text x="310" y="266" fill="url(#silver)" font-family="Georgia,serif" font-size="30">'+esc(a.events_7d??"—")+' EVENTS</text><text x="58" y="301" fill="#77756F" font-size="9" letter-spacing="1.2">LAST SUCCESSFUL SYNC: '+esc(s.last_successful_sync||"NOT YET AVAILABLE")+'</text><text x="1345" y="301" text-anchor="end" fill="#77756F" font-size="9" letter-spacing="1.2">'+esc(l.summary||"AWAITING PUBLIC ACTIVITY")+'</text></g></svg>';
}

function constantTimeEqual(left,right){
  const a=new TextEncoder().encode(String(left||"")),b=new TextEncoder().encode(String(right||""));
  let difference=a.length^b.length;
  const length=Math.max(a.length,b.length);
  for(let i=0;i<length;i++)difference|=(a[i]||0)^(b[i]||0);
  return difference===0;
}
function validSyncRequestId(value){
  return typeof value==="string"&&/^[A-Za-z0-9._:-]{8,100}$/.test(value);
}
function syncApiManifest(env){
  return {
    service:"FLASH SYNC",
    api_version:"1.0.0",
    protocol_version:1,
    generated_at:isoNow(),
    node:{id:nodeId(env),github_web_origin:instanceOrigin(env.GITHUB_WEB_URL||"https://github.com"),role:"collector-and-federation-node"},
    design:"One versioned API surface for GitHub collection, signed webhooks, normalized event storage, D1 history, peer federation and watchdog health.",
    sources:[
      {id:"github-profile",kind:"github-rest",cadence:"every-minute",data:["followers","public_repositories","following"]},
      {id:"owned-repositories",kind:"github-rest",cadence:"every-minute",data:["stars","forks","repository_count"],limit:1000},
      {id:"github-public-events",kind:"github-rest",cadence:"five-minute-fallback",data:["public_repository_events"]},
      {id:"github-webhooks",kind:"signed-webhook",cadence:"event-driven",data:["push","pull_request","issues","issue_comment","release","create","delete","star","fork","workflow_run"]},
      {id:"federation-peers",kind:"hmac-worker-api",cadence:"every-minute-outbox",data:["normalized_events"]},
      {id:"copyguard-fork-tracker",kind:"github-rest",cadence:"15-minute-cache",data:["forks","public_account_identity"]},
      {id:"copyguard-activity-audit",kind:"derived-github-events",cadence:"each-fork-tracker-refresh",data:["new_forks","fork_updates","new_pull_requests","source_marker_matches","review_flags"]},
      {id:"copyguard-pull-request-tracker",kind:"github-rest",cadence:"15-minute-cache",data:["pull_requests"]},
      {id:"copyguard-code-marker-search",kind:"github-code-search",cadence:"15-minute-cache",data:["potential_copy_matches"]},
      {id:"copyguard-claude-activity",kind:"github-pull-request-commits-and-actions",cadence:"15-minute-cache",data:["official_claude_bot_commits","claude_workflow_metadata","ai_activity_timeline"]}
    ],
    sinks:["telemetry_snapshots","telemetry_events","sync_outbox","sync_runs","Fallen Angel desktop","read-only JSON API","SVG dashboard","health endpoint","GitHub Actions watchdog"],
    endpoints:[
      {method:"GET",path:"/",auth:"public",purpose:"Fallen Angel hybrid desktop environment"},
      {method:"GET",path:"/dashboard",auth:"public",purpose:"Desktop dashboard route alias"},
      {method:"GET",path:"/health",auth:"public",purpose:"Collector freshness, service health and federation watchdog state"},
      {method:"GET",path:"/api/v1/telemetry",auth:"public",purpose:"Profile metrics, normalized event trace, activity and federation status"},
      {method:"GET",path:"/api/v1/events?limit=50",auth:"public",purpose:"Filtered normalized GitHub event stream"},
      {method:"GET",path:"/api/v1/history?limit=120",auth:"public",purpose:"Persisted D1 metric and activity snapshots"},
      {method:"GET",path:"/dashboard.svg",auth:"public",purpose:"Machine-rendered telemetry artwork"},
      {method:"GET",path:"/api/v1/sync",auth:"public",purpose:"API manifest and current sync status"},
      {method:"GET",path:"/api/v1/sync/manifest",auth:"public",purpose:"Versioned API contract, data sources, sinks and route map"},
      {method:"GET",path:"/api/v1/adaptive-scaling/manifest",auth:"public",purpose:"FLASH Adaptive Scaling contract and device-local execution model"},
      {method:"GET",path:"/api/v1/adaptive-scaling/capabilities",auth:"public",purpose:"Platform and GPU-vendor scaling capability matrix"},
      {method:"POST",path:"/api/v1/adaptive-scaling/plan",auth:"public",purpose:"Validate scaling request and produce a local-agent plan"},
      {method:"GET",path:"/api/v1/copyguard/tracker",auth:"public",purpose:"Cached fork, pull-request and possible source-copy tracking"},
      {method:"GET",path:"/api/v1/copyguard/activity?limit=100",auth:"public",purpose:"Bounded fork and repository activity audit log with public-profile-only identity metadata"},
      {method:"GET",path:"/api/v1/copyguard/ai-activity",auth:"public",purpose:"Exact Claude Code bot identity and Claude-related workflow activity metadata"},
      {method:"GET",path:"/api/v1/copyguard/compare?from_index=0&to_index=20",auth:"public",purpose:"Compare two persisted CopyGuard scan timeline points and metric deltas"},
      {method:"GET",path:"/api/v1/sync/status",auth:"public",purpose:"Collector, CopyGuard, GitHub sources, storage, webhook and federation status"},
      {method:"GET",path:"/api/v1/sync/runs?limit=20",auth:"public",purpose:"Recent Cron and manual orchestration run history"},
      {method:"POST",path:"/webhooks/github",auth:"github-hmac-sha256",purpose:"Receive verified repository webhooks"},
      {method:"POST",path:"/api/v1/sync/run",auth:"bearer-token",purpose:"Trigger GitHub telemetry, CopyGuard scan and federation outbox dispatch"},
      {method:"POST",path:"/api/v1/sync",auth:"hmac-sha256-peer",purpose:"Receive authenticated and deduplicated federation batches"}
    ],
    authentication:{
      read_api:"Public-data-only GET endpoints",
      manual_run:"Authorization: Bearer FLASH_SYNC_API_TOKEN",
      peer_transport:"HMAC-SHA256 with five-minute timestamp window and SYNC_SHARED_SECRET",
      github_webhooks:"X-Hub-Signature-256 and GITHUB_WEBHOOK_SECRET"
    },
    cadence:{
      collector_cron:"* * * * *",
      github_profile_and_repositories:"approximately every 60 seconds",
      public_event_fallback:"at least every 5 minutes",
      webhook_ingestion:"event-driven",
      peer_outbox_dispatch:"each collector run",
      dashboard_refresh:"5 seconds",
      manual_trigger_cooldown_seconds:30,
      copyguard_tracker_refresh_seconds:900,
      copyguard_scan_history_points:200,
      copyguard_activity_retention_days:90,
      copyguard_activity_limit_per_repository:10000,
      run_history_retention_days:90
    },
    guarantees:[
      "event fingerprints and delivery IDs are deduplicated",
      "federation batches require signed, fresh requests",
      "peer outbox delivery requires a valid acknowledgement",
      "manual sync runs are recorded and globally serialized per D1 database",
      "CopyGuard timeline points and activity events are persisted in D1 with bounded retention",
      "run and idempotency history is retained for 90 days",
      "public data only; private repository content is not fetched"
    ]
  };
}
function deriveSyncHealthStatus(collectorStatus,secondsSinceSuccess,federation,copyguardStatus=null){
  const pollStatus=secondsSinceSuccess===null?"waiting_for_first_sync":secondsSinceSuccess>180?"stale":collectorStatus||"healthy";
  const peerProblem=["degraded","misconfigured","pending"].includes(federation&&federation.status)||
    (federation&&Array.isArray(federation.nodes)&&federation.nodes.some(node=>node.status==="stale"));
  const copyguardProblem=["partial","degraded","error"].includes(String(copyguardStatus||"").toLowerCase());
  return pollStatus==="healthy"&&(peerProblem||copyguardProblem)?"degraded":pollStatus;
}
async function getSyncStatus(db,env){
  const [healthValue,lastRun,eventCount,snapshotCount,webhookRow,pendingCount,lastPublicFeedPoll,copyguardScanCount,copyguardActivityCount]=await Promise.all([
    getState(db,"sync_health"),
    db.prepare("SELECT run_id,request_id,trigger,started_at,finished_at,status,duration_ms,profile_status,repositories_status,public_events_status,events_7d,pushes_7d,configured_peers,pending_events,error_summary,copyguard_status,copyguard_error_summary FROM sync_runs ORDER BY started_at DESC LIMIT 1").first(),
    db.prepare("SELECT COUNT(*) AS count FROM telemetry_events").first(),
    db.prepare("SELECT COUNT(*) AS count FROM telemetry_snapshots").first(),
    db.prepare("SELECT received_at,event_name FROM webhook_deliveries ORDER BY received_at DESC LIMIT 1").first(),
    db.prepare("SELECT COUNT(*) AS count FROM sync_outbox WHERE delivered_at IS NULL").first(),
    getState(db,"last_public_feed_poll"),
    db.prepare("SELECT COUNT(*) AS count FROM copyguard_scans").first(),
    db.prepare("SELECT COUNT(*) AS count FROM copyguard_activity_events").first()
  ]);
  const health=safeParse(healthValue,{status:"waiting_for_first_sync"});
  const snapshot=await latestSnapshot(db);
  const [federation,copyguard]=await Promise.all([federationHealth(db,env),getCopyGuardTracker(db)]);
  const lastSuccess=health.last_successful_sync||null;
  const age=lastSuccess?Math.max(0,Math.floor((Date.now()-Date.parse(lastSuccess))/1000)):null;
  const status=deriveSyncHealthStatus(health.status,age,federation,copyguard.status);
  const collection=snapshot&&snapshot.collection||{};
  return {
    service:"flash-sync",
    api_version:"1.0.0",
    generated_at:isoNow(),
    node:{id:nodeId(env),github_instance:instanceOrigin(env.GITHUB_WEB_URL||"https://github.com")},
    status,
    last_successful_sync:lastSuccess,
    seconds_since_success:age,
    last_public_event_poll:lastPublicFeedPoll||null,
    last_webhook:webhookRow?{received_at:webhookRow.received_at,event:webhookRow.event_name}:null,
    sources:{
      github_profile:collection.github_profile||"waiting",
      owned_public_repositories:collection.owned_public_repositories||"waiting",
      public_event_feed:collection.public_event_feed||"waiting",
      github_webhooks:webhookRow?"receiving":"awaiting_first_webhook",
      copyguard_tracker:copyguard.status||"waiting_for_first_scan",
      federation:federation.status
    },
    storage:{
      events:Number(eventCount&&eventCount.count||0),
      snapshots:Number(snapshotCount&&snapshotCount.count||0),
      pending_outbox_events:Number(pendingCount&&pendingCount.count||0),
      copyguard_scans:Number(copyguardScanCount&&copyguardScanCount.count||0),
      copyguard_activity_events:Number(copyguardActivityCount&&copyguardActivityCount.count||0)
    },
    manual_trigger:{available:Boolean(env.FLASH_SYNC_API_TOKEN),cooldown_seconds:30},
    latest_run:lastRun||null,
    errors:Array.isArray(health.errors)?health.errors:[],
    copyguard:{status:copyguard.status||"waiting_for_first_scan",last_checked:copyguard.last_checked||null,cache_age_seconds:copyguard.cache_age_seconds??null,errors:Array.isArray(copyguard.errors)?copyguard.errors:[]},
    federation
  };
}
async function getSyncRuns(db,limit){
  const rows=await db.prepare("SELECT run_id,request_id,trigger,started_at,finished_at,status,duration_ms,profile_status,repositories_status,public_events_status,events_7d,pushes_7d,configured_peers,pending_events,error_summary,copyguard_status,copyguard_error_summary FROM sync_runs ORDER BY started_at DESC LIMIT ?").bind(limit).all();
  return rows.results||[];
}
async function runUnifiedSync(env,{trigger="cron",requestId=null}={}){
  const db=env.DB,runId=crypto.randomUUID(),started=isoNow(),startedMs=Date.now();
  if(requestId){
    const previous=await db.prepare("SELECT run_id,request_id,trigger,started_at,finished_at,status,duration_ms,error_summary,copyguard_status,copyguard_error_summary FROM sync_runs WHERE request_id=?").bind(requestId).first();
    if(previous)return {duplicate:true,busy:false,run:previous};
  }
  const oldLock=await db.prepare("SELECT owner_id,expires_at FROM sync_locks WHERE lock_key='collector'").first();
  const expires=new Date(Date.now()+10*60*1000).toISOString();
  const lock=await db.prepare("INSERT INTO sync_locks(lock_key,owner_id,expires_at) VALUES('collector',?,?) ON CONFLICT(lock_key) DO UPDATE SET owner_id=excluded.owner_id,expires_at=excluded.expires_at WHERE sync_locks.expires_at<=? RETURNING owner_id")
    .bind(runId,expires,started).first();
  if(!lock){
    if(requestId){
      const previous=await db.prepare("SELECT run_id,request_id,trigger,started_at,finished_at,status,duration_ms,error_summary,copyguard_status,copyguard_error_summary FROM sync_runs WHERE request_id=?").bind(requestId).first();
      if(previous)return {duplicate:true,busy:false,run:previous};
    }
    const active=await db.prepare("SELECT owner_id,expires_at FROM sync_locks WHERE lock_key='collector'").first();
    return {busy:true,run:{run_id:null,trigger,started_at:started,status:"busy",active_run_id:active&&active.owner_id||null,lock_expires_at:active&&active.expires_at||null}};
  }
  if(oldLock&&oldLock.owner_id!==runId&&oldLock.expires_at<=started){
    await db.prepare("UPDATE sync_runs SET status='stale',finished_at=?,error_summary='Execution lock expired before the run completed.' WHERE run_id=? AND status='running'")
      .bind(started,oldLock.owner_id).run();
  }
  try{
    await db.prepare("INSERT INTO sync_runs(run_id,request_id,trigger,started_at,status) VALUES(?,?,?,?,'running')")
      .bind(runId,requestId,trigger,started).run();
    const lastSuccessfulBeforeRun=await getState(db,"last_successful_sync");
    let snapshot=null,copyguardSnapshot=null,copyguardStatus="pending",copyguardError="",dispatch={enabled:false,configured_peers:0,pending_events:0,peers:[]},errors=[];
    try{
      snapshot=await collectTelemetry(env);
      try{
        copyguardSnapshot=await refreshCopyGuardTracker(env);
        copyguardStatus=String(copyguardSnapshot&&copyguardSnapshot.status||"unknown").slice(0,40);
        if(copyguardStatus!=="healthy"){
          const details=Array.isArray(copyguardSnapshot&&copyguardSnapshot.errors)?copyguardSnapshot.errors.slice(0,3).join(" | "):"";
          copyguardError=(details||"CopyGuard scan status: "+copyguardStatus).slice(0,1000);
          errors.push("CopyGuard "+copyguardStatus+": "+copyguardError);
        }
      }catch(error){
        copyguardStatus="degraded";
        copyguardError=String(error&&error.message||error).slice(0,1000);
        errors.push("CopyGuard tracker refresh failed: "+copyguardError);
      }
      dispatch=await dispatchOutbox(env);
      if(snapshot&&snapshot.collection&&Array.isArray(snapshot.collection.errors))errors.push(...snapshot.collection.errors);
      if(dispatch.misconfigured)errors.push("Federation peers are configured but SYNC_SHARED_SECRET is missing.");
      for(const peer of dispatch.peers||[])if(peer.status==="degraded")errors.push("Peer "+peer.url+": "+(peer.error||"delivery failed"));
    }catch(error){
      errors.push(String(error&&error.message||error).slice(0,500));
      await setState(db,"sync_health",JSON.stringify({status:"degraded",last_attempt:started,last_successful_sync:lastSuccessfulBeforeRun||null,errors}));
      await setState(db,"last_error",errors.join(" | "));
    }
    const healthy=Boolean(snapshot&&snapshot.status==="healthy"&&errors.length===0);
    const status=healthy?"healthy":"degraded",finished=isoNow(),duration=Date.now()-startedMs;
    const lastSuccessful=healthy?finished:(lastSuccessfulBeforeRun||null);
    await setState(db,"sync_health",JSON.stringify({status,last_attempt:finished,last_successful_sync:lastSuccessful,errors}));
    if(healthy){await setState(db,"last_successful_sync",finished);await setState(db,"last_error","");}
    else await setState(db,"last_error",errors.join(" | ").slice(0,1500));
    const activity=snapshot&&snapshot.activity||{};
    const collection=snapshot&&snapshot.collection||{};
    const profileStatus=collection.github_profile||"error";
    const repositoryStatus=collection.owned_public_repositories||"error";
    const publicEventsStatus=collection.public_event_feed||"error";
    const pending=Number(dispatch.pending_events||0),configured=Number(dispatch.configured_peers||0);
    await db.prepare("UPDATE sync_runs SET finished_at=?,status=?,duration_ms=?,profile_status=?,repositories_status=?,public_events_status=?,events_7d=?,pushes_7d=?,configured_peers=?,pending_events=?,error_summary=?,copyguard_status=?,copyguard_error_summary=? WHERE run_id=?")
      .bind(finished,status,duration,profileStatus,repositoryStatus,publicEventsStatus,Number(activity.events_7d||0),Number(activity.pushes_7d||0),configured,pending,errors.join(" | ").slice(0,1500),copyguardStatus,copyguardError,runId).run();
    return {busy:false,duplicate:false,run:{run_id:runId,request_id:requestId,trigger,started_at:started,finished_at:finished,status,duration_ms:duration,profile_status:profileStatus,repositories_status:repositoryStatus,public_events_status:publicEventsStatus,events_7d:Number(activity.events_7d||0),pushes_7d:Number(activity.pushes_7d||0),configured_peers:configured,pending_events:pending,error_summary:errors.join(" | ").slice(0,1500),copyguard_status:copyguardStatus,copyguard_error_summary:copyguardError},copyguard:copyguardSnapshot?{status:copyguardStatus,last_checked:copyguardSnapshot.last_checked||null,errors:copyguardSnapshot.errors||[]}:{status:copyguardStatus,error:copyguardError},federation:dispatch};
  }finally{
    await db.prepare("DELETE FROM sync_locks WHERE lock_key='collector' AND owner_id=?").bind(runId).run();
  }
}
async function handleManualSync(request,env){
  if(!env.FLASH_SYNC_API_TOKEN)return json({error:"Manual sync is not configured. Set FLASH_SYNC_API_TOKEN as a Worker secret."},503);
  const authorization=request.headers.get("authorization")||"";
  const supplied=authorization.startsWith("Bearer ")?authorization.slice(7):"";
  if(!constantTimeEqual(env.FLASH_SYNC_API_TOKEN,supplied))return json({error:"Unauthorized"},401);
  const length=Number(request.headers.get("content-length")||0);
  if(length>2048)return json({error:"Request body too large"},413);
  const raw=await request.arrayBuffer();
  if(raw.byteLength>2048)return json({error:"Request body too large"},413);
  if(raw.byteLength){
    const body=safeParse(new TextDecoder().decode(raw),null);
    if(!body||typeof body!=="object"||Array.isArray(body)||Object.keys(body).some(key=>key!=="mode")||(body.mode!==undefined&&body.mode!=="full"))return json({error:"Only an optional {\"mode\":\"full\"} request is supported."},400);
  }
  const requestId=request.headers.get("idempotency-key")||request.headers.get("x-flash-request-id")||null;
  if(requestId&&!validSyncRequestId(requestId))return json({error:"Idempotency key must be 8–100 characters using letters, numbers, dot, underscore, colon or hyphen."},400);
  if(requestId){
    const existing=await env.DB.prepare("SELECT run_id,request_id,trigger,started_at,finished_at,status,duration_ms,error_summary,copyguard_status,copyguard_error_summary FROM sync_runs WHERE request_id=?").bind(requestId).first();
    if(existing)return json({api:"flash-sync",accepted:true,duplicate:true,run:existing},200);
  }
  const latest=await env.DB.prepare("SELECT started_at FROM sync_runs WHERE trigger='api' ORDER BY started_at DESC LIMIT 1").first();
  if(latest&&Date.now()-Date.parse(latest.started_at)<30000){
    const retry=Math.max(1,Math.ceil((30000-(Date.now()-Date.parse(latest.started_at)))/1000));
    return json({error:"Manual sync cooldown is active.",retry_after_seconds:retry},429,{"retry-after":String(retry)});
  }
  const result=await runUnifiedSync(env,{trigger:"api",requestId});
  if(result.busy)return json({api:"flash-sync",accepted:false,busy:true,run:result.run},409);
  return json({api:"flash-sync",accepted:true,duplicate:Boolean(result.duplicate),run:result.run,federation:result.federation||null},200);
}

async function route(request,env){
  const url=new URL(request.url);
  if(request.method==="GET"&&isAICrawlerRequest(request)&&!isCopyGuardDisclosurePath(url.pathname)){
    return json({
      error:"Automated AI crawler access is denied by FLASH API CopyGuard.",
      code:"FLASH_COPYGUARD_AI_CRAWLER_BLOCKED",
      policy:"https://github.com/flashhez777/flashhez777/blob/main/AI-USAGE-POLICY.md",
      rights_reserved:true
    },403,{"cache-control":"no-store","x-robots-tag":"noindex, nofollow"});
  }
  if(request.method==="GET"&&url.pathname==="/robots.txt"){
    return text(robotsTxtBody(),"text/plain; charset=utf-8",200,{"cache-control":"public, max-age=3600","x-content-type-options":"nosniff"});
  }
  if(request.method==="GET"&&url.pathname==="/.well-known/tdmrep.json"){
    return json(TDMREP_RULES,200,{"cache-control":"public, max-age=3600","x-content-type-options":"nosniff"});
  }
  if(request.method==="OPTIONS")return new Response(null,{status:204,headers:{"access-control-allow-origin":"*","access-control-allow-methods":"GET,POST,OPTIONS","access-control-allow-headers":"content-type,authorization,idempotency-key,x-flash-request-id,x-hub-signature-256,x-github-event,x-github-delivery,x-flash-sync-timestamp,x-flash-sync-signature"}});
  if(url.pathname==="/api/v1/adaptive-scaling/manifest"){
    return request.method==="GET"?json(adaptiveScalingManifest()):json({error:"GET required"},405);
  }
  if(url.pathname==="/api/v1/adaptive-scaling/capabilities"){
    return request.method==="GET"?json(adaptiveScalingCapabilities()):json({error:"GET required"},405);
  }
  if(url.pathname==="/api/v1/adaptive-scaling/plan"){
    if(request.method!=="POST")return json({error:"POST required"},405);
    const length=Number(request.headers.get("content-length")||0);
    if(length>8192)return json({error:"Request body too large"},413);
    const raw=await request.text();
    if(new TextEncoder().encode(raw).byteLength>8192)return json({error:"Request body too large"},413);
    const input=safeParse(raw,null);
    if(!input||typeof input!=="object"||Array.isArray(input))return json({error:"A JSON object body is required."},400);
    try{return json(createAdaptiveScalingPlan(input));}
    catch(error){return json({error:String(error&&error.message||error).slice(0,500),code:"FLASH_ADAPTIVE_SCALING_INVALID_PLAN"},400);}
  }
  if(request.method==="GET"&&url.pathname==="/api/v1/copyguard/tracker"){
    return json(await getCopyGuardTracker(env.DB));
  }
  if(request.method==="GET"&&url.pathname==="/api/v1/copyguard/activity"){
    const limit=boundedInteger(url.searchParams.get("limit"),100,1,200);
    return json(await getCopyGuardActivity(env.DB,limit));
  }
  if(request.method==="GET"&&url.pathname==="/api/v1/copyguard/ai-activity"){
    return json(await getCopyGuardAIActivity(env.DB));
  }
  if(request.method==="GET"&&url.pathname==="/api/v1/copyguard/compare"){
    const snapshot=await getCopyGuardTracker(env.DB);
    const fromRaw=url.searchParams.get("from_index"),toRaw=url.searchParams.get("to_index");
    const fromIndex=fromRaw===null?null:boundedInteger(fromRaw,null,0,199);
    const toIndex=toRaw===null?null:boundedInteger(toRaw,null,0,199);
    return json({
      service:"FLASH COPYGUARD TIMELINE COMPARISON",
      repository:snapshot.repository,
      comparison:compareCopyGuardTimeline(snapshot.timeline||[],fromIndex,toIndex)
    });
  }
  if(url.pathname==="/webhooks/github")return handleWebhook(request,env);
  if(url.pathname==="/api/v1/sync"){
    if(request.method==="POST")return handleSync(request,env);
    if(request.method==="GET")return json({...syncApiManifest(env),status:await getSyncStatus(env.DB,env)});
    return json({error:"GET or POST required"},405);
  }
  if(url.pathname==="/api/v1/sync/manifest")return request.method==="GET"?json(syncApiManifest(env)):json({error:"GET required"},405);
  if(url.pathname==="/api/v1/sync/status")return request.method==="GET"?json(await getSyncStatus(env.DB,env)):json({error:"GET required"},405);
  if(url.pathname==="/api/v1/sync/runs"){
    if(request.method!=="GET")return json({error:"GET required"},405);
    const limit=boundedInteger(url.searchParams.get("limit"),20,1,100);
    return json({runs:await getSyncRuns(env.DB,limit)});
  }
  if(url.pathname==="/api/v1/sync/run")return request.method==="POST"?handleManualSync(request,env):json({error:"POST required"},405);
  if(request.method!=="GET")return json({error:"Method not allowed"},405);
  if(url.pathname==="/"||url.pathname==="/dashboard")return text(dashboardHTML(env.GITHUB_USERNAME||"flashhez777"),"text/html; charset=utf-8",200,{"content-security-policy":"default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src 'self' data:; connect-src 'self'; font-src 'self'; base-uri 'none'; form-action 'none'; frame-ancestors 'none'","x-content-type-options":"nosniff","referrer-policy":"no-referrer","permissions-policy":"camera=(), microphone=(), geolocation=()","x-frame-options":"DENY"});
  if(url.pathname==="/health"){
    const state=safeParse(await getState(env.DB,"sync_health"),{}),last=state.last_successful_sync||null;
    const age=last?Math.max(0,Math.floor((Date.now()-new Date(last).getTime())/1000)):null;
    const federation=await federationHealth(env.DB,env);
    const status=deriveSyncHealthStatus(state.status,age,federation);
    return json({service:"flash-live-telemetry",status,last_attempt:state.last_attempt||null,last_successful_sync:last,seconds_since_success:age,errors:state.errors||[],federation,cron_target:"every minute",dashboard_refresh_target:"every 5 seconds"});
  }
  if(url.pathname==="/api/v1/telemetry"){const data=await getTelemetry(env.DB,env);data.daily_pushes=await getDailyPushes(env.DB);data.copyguard_tracker=await getCopyGuardTracker(env.DB);return json(data);}
  if(url.pathname==="/api/v1/history"){const limit=boundedInteger(url.searchParams.get("limit"),120,1,500);return json({history:await getHistory(env.DB,limit)});}
  if(url.pathname==="/api/v1/events"){
    const limit=boundedInteger(url.searchParams.get("limit"),50,1,100),rawType=url.searchParams.get("type"),type=rawType?rawType.slice(0,80):null;
    const result=await env.DB.prepare("SELECT event_type,action,repository,actor,created_at,received_at,summary,url,source FROM telemetry_events WHERE (? IS NULL OR event_type=?) ORDER BY created_at DESC LIMIT ?").bind(type,type,limit).all();
    return json({events:result.results||[]});
  }
  if(url.pathname==="/dashboard.svg")return text(renderSVG(await getTelemetry(env.DB,env)),"image/svg+xml; charset=utf-8");
  return json({error:"Not found",routes:["/","/health","/api/v1/telemetry","/api/v1/history","/api/v1/events","/dashboard.svg","/webhooks/github","/api/v1/sync","/api/v1/sync/manifest","/api/v1/sync/status","/api/v1/sync/runs","/api/v1/sync/run","/api/v1/copyguard/tracker","/api/v1/copyguard/activity","/api/v1/copyguard/ai-activity","/api/v1/copyguard/compare"]},404);
}
export default {
  async fetch(request,env){
    try{
      const isHead=request.method==="HEAD";
      const routedRequest=isHead?new Request(request.url,{method:"GET",headers:request.headers}):request;
      let response=await route(routedRequest,env);
      if(routedRequest.method==="GET")response=withTDMReservation(response);
      if(isHead)return new Response(null,{status:response.status,statusText:response.statusText,headers:response.headers});
      return response;
    }catch(error){
      console.error("Request failed:",error&&error.message?error.message:String(error));
      const response=json({error:"Internal telemetry service error"},500);
      return request.method==="GET"||request.method==="HEAD"?withTDMReservation(response):response;
    }
  },
  async scheduled(controller,env,ctx){
    ctx.waitUntil((async()=>{
      try{const result=await runUnifiedSync(env,{trigger:"cron"});if(result.busy)console.log("FLASH SYNC collector skipped: another run owns the execution lock.");}
      catch(error){
        console.error("Scheduled collection or peer sync failed:",error&&error.message?error.message:String(error));
        await setState(env.DB,"sync_health",JSON.stringify({status:"degraded",last_attempt:isoNow(),last_successful_sync:await getState(env.DB,"last_successful_sync"),errors:[String(error)]}));
        await setState(env.DB,"last_error",String(error));
      }
    })());
  }
};
export {readBoundedResponse,githubApiUrl,configuredPeers,configuredOwners,repositoryAllowed,verifySyncSignature,eventFingerprint,eventStatements,handleSync,dispatchOutbox,syncApiManifest,constantTimeEqual,validSyncRequestId,deriveSyncHealthStatus,getSyncStatus,getSyncRuns,runUnifiedSync,handleManualSync,getCopyGuardTracker,getCopyGuardActivity,getCopyGuardAIActivity,persistCopyGuardSnapshot,refreshCopyGuardTracker};
export { adaptiveScalingManifest, adaptiveScalingCapabilities, createAdaptiveScalingPlan };
