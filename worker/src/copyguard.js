export const COPYGUARD_SOURCE_FINGERPRINT = "FLASHHEZ777_COPYGUARD_SOURCE_FINGERPRINT_2026";

const AI_CRAWLER_USER_AGENT_TOKENS = Object.freeze([
  "gptbot","oai-searchbot","chatgpt-user","claudebot","claude-web",
  "anthropic-ai","google-extended","googleother","ccbot","bytespider",
  "meta-externalagent","meta-externalfetcher","perplexitybot","perplexity-user",
  "youbot","cohere-ai","amazonbot","applebot-extended","diffbot",
  "omgilibot","ai2bot","img2dataset","commoncrawl","mistralbot",
  "deepseekbot","timpibot","facebookbot"
]);

export const TDMREP_PATH = "/.well-known/tdmrep.json";
export const ROBOTS_PATH = "/robots.txt";
export const TDMREP_RULES = Object.freeze([
  Object.freeze({location:"/", "tdm-reservation":1})
]);

export function isAICrawlerUserAgent(userAgent) {
  const normalized=String(userAgent||"").toLowerCase();
  return Boolean(normalized)&&AI_CRAWLER_USER_AGENT_TOKENS.some(token=>normalized.includes(token));
}

export function isAICrawlerRequest(request) {
  return isAICrawlerUserAgent(request.headers.get("user-agent")||"");
}

export function isCopyGuardDisclosurePath(pathname) {
  return pathname===ROBOTS_PATH||pathname===TDMREP_PATH;
}

export function robotsTxtBody() {
  const agents=AI_CRAWLER_USER_AGENT_TOKENS.map(token=>"User-agent: "+token+"\nDisallow: /");
  return [
    "# FLASH API CopyGuard — automated AI/TDM crawling is not authorized.",
    "# TDM reservation: /.well-known/tdmrep.json",
    ...agents,
    ""
  ].join("\n\n");
}

export function withTDMReservation(response) {
  const headers=new Headers(response.headers);
  headers.set("tdm-reservation","1");
  headers.set("x-flash-copyguard","rights-reserved");
  return new Response(response.body,{status:response.status,statusText:response.statusText,headers});
}
