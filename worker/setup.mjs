import { spawnSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { chmod, writeFile } from "node:fs/promises";
import { readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { resolveCloudflareAccountId } from "./cloudflare-account.mjs";
const ROOT=path.dirname(fileURLToPath(import.meta.url));
const DB_NAME=validateResourceName(process.env.D1_DATABASE_NAME||"flash-live-telemetry","D1 database name");
const WORKER_NAME=validateResourceName(process.env.WORKER_NAME||"flash-live-telemetry","Worker name");
const CONFIG_PATH=path.join(ROOT,"wrangler.jsonc");
const SECRET_PATH=path.join(ROOT,".secrets.local");
const WRANGLER_ROOT=path.join(ROOT,"node_modules","wrangler");
const WRANGLER_PACKAGE=path.join(WRANGLER_ROOT,"package.json");
function wranglerEntry(){
 const metadata=JSON.parse(readFileSync(WRANGLER_PACKAGE,"utf8"));
 const bin=typeof metadata.bin==="string"?metadata.bin:metadata.bin&&metadata.bin.wrangler;
 if(typeof bin!=="string"||!bin)throw new Error("The installed Wrangler package does not expose a CLI entry point. Run npm install in worker/ first.");
 const entry=path.resolve(WRANGLER_ROOT,bin);
 const relative=path.relative(WRANGLER_ROOT,entry);
 if(relative.startsWith("..")||path.isAbsolute(relative))throw new Error("Wrangler CLI entry point resolved outside node_modules/wrangler.");
 return entry;
}
function validateResourceName(value,label){
 if(typeof value!=="string"||value.length<1||value.length>63||!/^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$/.test(value)){
  throw new Error(label+" must be 1–63 lowercase letters, numbers, or hyphens and must start and end with a letter or number.");
 }
 return value;
}

function run(args,input){
 const opts={cwd:ROOT,encoding:"utf8",windowsHide:true,maxBuffer:8*1024*1024,stdio:input===undefined?["inherit","pipe","pipe"]:["pipe","pipe","pipe"],input};
 const result=spawnSync(process.execPath,[wranglerEntry(),...args],opts);
 if(result.error)throw result.error;
 if(result.status!==0)throw new Error("wrangler "+args.join(" ")+" failed:\n"+(result.stdout||"")+(result.stderr||""));
 if(result.stdout)process.stdout.write(result.stdout);
 if(result.stderr)process.stderr.write(result.stderr);
 return result.stdout||"";
}
function parseJson(output){
 const start=output.search(/[\[{]/);if(start<0)throw new Error("No JSON found in Wrangler output: "+output.slice(0,500));
 for(let end=output.length;end>start;end--){try{return JSON.parse(output.slice(start,end));}catch{}}
 throw new Error("Could not parse Wrangler JSON output.");
}
function findId(value,name){
 if(Array.isArray(value)){for(const item of value){const found=findId(item,name);if(found)return found;}}
 else if(value&&typeof value==="object"){
  const itemName=value.name||value.database_name||value.databaseName;
  const id=value.uuid||value.database_id||value.databaseId;
  if(id&&(!itemName||itemName===name))return String(id);
  for(const child of Object.values(value)){const found=findId(child,name);if(found)return found;}
 }
 return null;
}
async function hiddenPrompt(label){
 if(!process.stdin.isTTY||typeof process.stdin.setRawMode!=="function")throw new Error("Set GITHUB_API_TOKEN in the environment and rerun setup.");
 return new Promise((resolve,reject)=>{
  const input=process.stdin;let value="";process.stdout.write(label);input.setRawMode(true);input.resume();
  function finish(error){input.removeListener("data",onData);input.setRawMode(false);input.pause();process.stdout.write("\n");error?reject(error):resolve(value);}
  function onData(buffer){const c=buffer.toString("utf8");if(c==="\u0003")return finish(new Error("Setup cancelled."));if(c==="\r"||c==="\n")return finish();if(c==="\u007f"||c==="\b"){value=value.slice(0,-1);return;}value+=c;}
  input.on("data",onData);
 });
}
function buildWorker(){
 const result=spawnSync(process.execPath,["build.mjs"],{cwd:ROOT,encoding:"utf8",stdio:["inherit","pipe","pipe"]});
 if(result.error)throw result.error;
 if(result.stdout)process.stdout.write(result.stdout);
 if(result.stderr)process.stderr.write(result.stderr);
 if(result.status!==0)throw new Error("FLASH Worker obfuscation build failed: "+(result.stderr||result.stdout||"unknown build error"));
}
async function putSecret(name,value){
 run(["secret","put",name,"--config",CONFIG_PATH],value);
}
const GITHUB_USERNAME=process.env.GITHUB_USERNAME||"flashhez777";
if(!/^[A-Za-z0-9-]{1,39}$/.test(GITHUB_USERNAME))throw new Error("GITHUB_USERNAME is not a valid GitHub login.");
async function main(){
 console.log("\nFLASH / LIVE TELEMETRY CLOUD BOOTSTRAP\n1. Resolving the target Cloudflare account…");
 const accountId = await resolveCloudflareAccountId({
  accountId: process.env.CLOUDFLARE_ACCOUNT_ID,
  apiToken: process.env.CLOUDFLARE_API_TOKEN
 });
 // Pin the account before invoking Wrangler. In CI, account-scoped API tokens
 // must not rely on the interactive/user-membership discovery used by whoami.
 process.env.CLOUDFLARE_ACCOUNT_ID = accountId;
 console.log("Cloudflare account selected: " + accountId);
 console.log("\n2. Finding or creating the D1 database…");
 let listing=parseJson(run(["d1","list","--json"])),databaseId=findId(listing,DB_NAME);
 if(!databaseId){
  const createdOutput=run(["d1","create",DB_NAME]);
  const uuid=createdOutput.match(/\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b/i);
  databaseId=uuid?uuid[0]:null;
 }
 if(!databaseId){listing=parseJson(run(["d1","list","--json"]));databaseId=findId(listing,DB_NAME);}
 if(!databaseId)throw new Error("D1 database ID could not be resolved. Check Wrangler D1 list output.");
 const config={
  "$schema":"node_modules/wrangler/config-schema.json",name:WORKER_NAME,account_id:accountId,main:"dist/worker.js",
  compatibility_date:"2026-11-29",workers_dev:true,observability:{enabled:true},
  vars:{
   GITHUB_USERNAME,
   GITHUB_API_URL:process.env.GITHUB_API_URL||"https://api.github.com",
   GITHUB_WEB_URL:process.env.GITHUB_WEB_URL||"https://github.com",
   GITHUB_ALLOWED_OWNERS:process.env.GITHUB_ALLOWED_OWNERS||GITHUB_USERNAME,
   GITHUB_TRACKER_REPOSITORY:process.env.GITHUB_TRACKER_REPOSITORY||GITHUB_USERNAME+"/"+GITHUB_USERNAME,
   SYNC_NODE_ID:process.env.SYNC_NODE_ID||"flashhez777-primary",
   SYNC_PEERS:process.env.SYNC_PEERS||"[]"
  },triggers:{crons:["* * * * *"]},
  d1_databases:[{binding:"DB",database_name:DB_NAME,database_id:databaseId,migrations_dir:"migrations"}]
 };
 await writeFile(CONFIG_PATH,JSON.stringify(config,null,2)+"\n",{encoding:"utf8",mode:0o600});
 await chmod(CONFIG_PATH,0o600);
 console.log("\n3. Applying the D1 schema…");
 run(["d1","migrations","apply",DB_NAME,"--remote","--config",CONFIG_PATH]);
 console.log("\n4. Setting the read-only GitHub token…");
 let token=process.env.GITHUB_API_TOKEN||"";
 if(!token)token=await hiddenPrompt("Paste a long-lived GitHub token issued by the configured profile owner (hidden input): ");
 if(!token.trim())throw new Error("GitHub read token is required for minute-level API polling.");
 await putSecret("GITHUB_API_TOKEN",token.trim());
 console.log("\n5. Creating webhook signature secret…");
 const webhookSecret=process.env.GITHUB_WEBHOOK_SECRET||randomBytes(32).toString("hex");
 await putSecret("GITHUB_WEBHOOK_SECRET",webhookSecret);
 console.log("\n6. Provisioning FLASH Sync API bearer token…");
 const syncApiToken=process.env.FLASH_SYNC_API_TOKEN||randomBytes(32).toString("base64url");
 if(syncApiToken.length<32)throw new Error("FLASH_SYNC_API_TOKEN must contain at least 32 characters.");
 await putSecret("FLASH_SYNC_API_TOKEN",syncApiToken);
 await writeFile(SECRET_PATH,"GITHUB_WEBHOOK_SECRET="+webhookSecret+"\nFLASH_SYNC_API_TOKEN="+syncApiToken+"\nWORKER_NAME="+WORKER_NAME+"\nD1_DATABASE_NAME="+DB_NAME+"\n",{encoding:"utf8",mode:0o600});
 await chmod(SECRET_PATH,0o600);
 if(process.env.SYNC_PEERS&&process.env.SYNC_PEERS.trim()!=="[]"&&!process.env.SYNC_SHARED_SECRET)throw new Error("SYNC_SHARED_SECRET is required when SYNC_PEERS is configured.");
 if(process.env.SYNC_SHARED_SECRET&&process.env.SYNC_SHARED_SECRET.trim()){
  console.log("\n7. Storing the federated sync secret…");
  await putSecret("SYNC_SHARED_SECRET",process.env.SYNC_SHARED_SECRET.trim());
 }
 console.log("\n8. Bundling and obfuscating all first-party Worker modules…");
 buildWorker();
 console.log("\n9. Deploying the obfuscated Worker and one-minute Cron Trigger…");
 const output=run(["deploy","--config",CONFIG_PATH]);
 const match=output.match(/https:\/\/[a-z0-9-]+(?:\.[a-z0-9-]+)?\.workers\.dev/i);
 if(match){
  await writeFile(path.join(ROOT,"worker-url.txt"),match[0]+"\n","utf8");
  console.log("\nWorker URL: "+match[0]+"\nWebhook URL: "+match[0]+"/webhooks/github\nDashboard: "+match[0]+"/\nHealth: "+match[0]+"/health");
 }else console.log("\nDeploy completed. Use the workers.dev URL shown by Wrangler or in Cloudflare Workers & Pages.");
 console.log("\nWebhook secret saved locally in worker/.secrets.local. Add it to each configured repository webhook.");
 console.log("Federation node: "+config.vars.SYNC_NODE_ID+" · peer URLs configured: "+(process.env.SYNC_PEERS&&process.env.SYNC_PEERS.trim()!=="[]"? "yes":"no"));
 console.log("The Worker stores only public profile/repository/activity data. Never commit tokens or secrets.");
}
main().catch(error=>{console.error("\nBOOTSTRAP FAILED: "+(error&&error.message?error.message:String(error)));process.exitCode=1;});
