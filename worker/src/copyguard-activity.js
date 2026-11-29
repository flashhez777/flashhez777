const MAX_ACTIVITY_LOG = 200;
const RECENT_ACCOUNT_DAYS = 7;
const FORK_BURST_THRESHOLD = 5;

function timestamp(value) {
  const parsed = Date.parse(value || "");
  return Number.isFinite(parsed) ? parsed : null;
}

function accountAgeAtForkDays(fork) {
  const created = timestamp(fork && fork.created_at);
  const accountCreated = timestamp(fork && fork.owner_profile && fork.owner_profile.created_at);
  if (created === null || accountCreated === null || accountCreated > created) return null;
  return Math.floor((created - accountCreated) / 86_400_000);
}

export function assessForkActivity(fork) {
  const ageDays = accountAgeAtForkDays(fork);
  const recentAccount = ageDays !== null && ageDays <= RECENT_ACCOUNT_DAYS;
  const reasons = recentAccount
    ? ["The GitHub account was created within seven days before this fork."]
    : [];
  return {
    ...fork,
    account_age_at_fork_days: ageDays,
    risk_level: recentAccount ? "review" : "informational",
    risk_score: recentAccount ? 35 : 0,
    risk_reasons: reasons
  };
}

function eventId(type, subject, sourceTime) {
  return [type, subject, sourceTime || "unknown"].join(":").slice(0, 500);
}

export function buildCopyGuardActivityLog({ previous = {}, forks = [], pullRequests = [], potentialCopies = [], now = new Date().toISOString() } = {}) {
  const previousForks = new Map((previous.forks || []).map(item => [item.full_name, item]));
  const previousPulls = new Map((previous.pull_requests || []).map(item => [String(item.number), item]));
  const previousCopies = new Map((previous.potential_copies || []).map(item => [item.full_name + "/" + item.path, item]));
  const baseline = timestamp(previous.last_checked);
  const seen = new Set((previous.activity_log || []).map(item => item.id));
  const log = [...(previous.activity_log || [])];
  const newForkEvents = [];
  const append = event => {
    if (seen.has(event.id)) return;
    seen.add(event.id);
    log.push(event);
  };

  for (const fork of forks) {
    const prior = previousForks.get(fork.full_name);
    const created = timestamp(fork.created_at);
    if (!prior && baseline !== null && created !== null && created > baseline) {
      const accountAge = fork.account_age_at_fork_days;
      const recentAccount = accountAge !== null && accountAge !== undefined && accountAge <= RECENT_ACCOUNT_DAYS;
      const entry = {
        id: eventId("fork_created", fork.full_name, fork.created_at),
        type: "fork_created",
        severity: recentAccount ? "review" : "info",
        created_at: fork.created_at,
        detected_at: now,
        actor: fork.owner || "unknown",
        repository: fork.full_name,
        url: fork.html_url || "",
        summary: recentAccount
          ? "New fork created by a recently created GitHub account."
          : "GitHub reports a new fork of the tracked repository.",
        account: fork.owner_profile || null,
        details: {
          description: fork.description || "",
          default_branch: fork.default_branch || "",
          updated_at: fork.updated_at || null,
          account_age_at_fork_days: accountAge,
          risk_reasons: fork.risk_reasons || [],
          evidence: "GitHub fork metadata; identity fields are limited to public profile data."
        }
      };
      append(entry);
      newForkEvents.push(entry);
    } else if (prior && prior.updated_at && fork.updated_at && prior.updated_at !== fork.updated_at) {
      append({
        id: eventId("fork_updated", fork.full_name, fork.updated_at),
        type: "fork_updated",
        severity: "info",
        created_at: fork.updated_at,
        detected_at: now,
        actor: fork.owner || "unknown",
        repository: fork.full_name,
        url: fork.html_url || "",
        summary: "A previously observed fork has new repository metadata or activity.",
        account: fork.owner_profile || null,
        details: {
          previous_updated_at: prior.updated_at,
          default_branch: fork.default_branch || "",
          description: fork.description || ""
        }
      });
    }
  }

  for (const pull of pullRequests) {
    const key = String(pull.number);
    const prior = previousPulls.get(key);
    if (!prior && baseline !== null && timestamp(pull.created_at) > baseline) {
      append({
        id: eventId("pull_request_opened", key, pull.created_at),
        type: "pull_request_opened",
        severity: "info",
        created_at: pull.created_at,
        detected_at: now,
        actor: pull.user || "unknown",
        repository: pull.head || "",
        url: pull.html_url || "",
        summary: "A new pull request was opened against the tracked repository.",
        account: null,
        details: { number: pull.number, title: pull.title, state: pull.state, base: pull.base, head: pull.head }
      });
    } else if (prior && prior.updated_at && pull.updated_at && prior.updated_at !== pull.updated_at) {
      append({
        id: eventId("pull_request_updated", key, pull.updated_at),
        type: "pull_request_updated",
        severity: "info",
        created_at: pull.updated_at,
        detected_at: now,
        actor: pull.user || "unknown",
        repository: pull.head || "",
        url: pull.html_url || "",
        summary: "A tracked pull request was updated.",
        account: null,
        details: { number: pull.number, title: pull.title, state: pull.state, base: pull.base, head: pull.head }
      });
    }
  }

  for (const match of potentialCopies) {
    const key = match.full_name + "/" + match.path;
    if (previousCopies.has(key)) continue;
    append({
      id: eventId("source_marker_match", key, now),
      type: "source_marker_match",
      severity: "review",
      created_at: now,
      detected_at: now,
      actor: match.full_name.split("/")[0] || "unknown",
      repository: match.full_name,
      url: match.html_url || match.repository_url || "",
      summary: "A public repository matched the unique FLASH source marker; manual verification is required.",
      account: null,
      details: {
        path: match.path,
        marker: match.matched_marker || "",
        evidence: "Exact source-marker search result; this is a lead, not proof of unauthorized copying."
      }
    });
  }

  if (newForkEvents.length >= FORK_BURST_THRESHOLD) {
    const names = newForkEvents.map(item => item.repository).slice(0, 20);
    append({
      id: eventId("fork_burst", "tracked-repository", now),
      type: "fork_burst",
      severity: "review",
      created_at: now,
      detected_at: now,
      actor: "multiple_accounts",
      repository: previous.repository || "flashhez777/flashhez777",
      url: "https://github.com/" + (previous.repository || "flashhez777/flashhez777") + "/network/members",
      summary: newForkEvents.length + " new forks appeared between tracker scans; review the burst in context.",
      account: null,
      details: { threshold: FORK_BURST_THRESHOLD, observed_new_forks: newForkEvents.length, repositories: names }
    });
  }

  return log.sort((a, b) => (timestamp(b.detected_at) || 0) - (timestamp(a.detected_at) || 0)).slice(0, MAX_ACTIVITY_LOG);
}

export const COPYGUARD_IDENTITY_LIMITS = Object.freeze({
  ip_address: "not_provided_by_github_fork_metadata",
  mac_address: "not_transmitted_over_http",
  device_fingerprint: "not_provided_by_github_fork_metadata",
  private_email: "not_accessible",
  public_email: "included_only_when_explicitly_public_on_the_github_profile"
});

export const COPYGUARD_ACTIVITY_LIMITS = Object.freeze({
  recent_account_days: RECENT_ACCOUNT_DAYS,
  fork_burst_threshold: FORK_BURST_THRESHOLD,
  activity_log_limit: MAX_ACTIVITY_LOG,
  review_flags_are_not_proof: true,
  a_fork_alone_is_not_abuse: true
});
