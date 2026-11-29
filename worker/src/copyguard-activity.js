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


export const CLAUDE_BOT_IDENTITY = Object.freeze({
  login: "claude[bot]",
  id: 41898282,
  identity_source: "Anthropic Claude Code Action defaults",
  enforcement_scope: "exact GitHub bot identity only"
});

export function isClaudeBotIdentity(user) {
  if (!user || typeof user !== "object") return false;
  return String(user.login || "").toLowerCase() === CLAUDE_BOT_IDENTITY.login ||
    Number(user.id) === CLAUDE_BOT_IDENTITY.id;
}

export function inspectClaudeCommit(commit, pullRequest = {}) {
  const author = commit && commit.author || {};
  const committer = commit && commit.committer || {};
  const metadata = commit && commit.commit || {};
  const authorIsClaude = isClaudeBotIdentity(author);
  const committerIsClaude = isClaudeBotIdentity(committer);
  if (!authorIsClaude && !committerIsClaude) return null;
  const sha = String(commit.sha || "").slice(0, 64);
  return {
    id: "claude_commit:" + sha,
    type: "claude_bot_commit",
    severity: "blocked_identity",
    matching_method: authorIsClaude && committerIsClaude
      ? "github_author_and_committer_identity"
      : authorIsClaude ? "github_author_identity" : "github_committer_identity",
    sha,
    url: String(commit.html_url || ""),
    message: String(metadata.message || "").split("\n")[0].slice(0, 240),
    committed_at: metadata.committer && metadata.committer.date || metadata.author && metadata.author.date || null,
    author: { login: author.login || null, id: author.id || null },
    committer: { login: committer.login || null, id: committer.id || null },
    pull_request: {
      number: Number(pullRequest.number || 0),
      title: String(pullRequest.title || "").slice(0, 240),
      url: String(pullRequest.html_url || ""),
      author: String(pullRequest.user || "")
    },
    summary: "A commit is attributed by GitHub to the official Claude Code bot account."
  };
}

export function buildClaudeActivity({ commits = [], pullRequests = [], workflowRuns = [], previous = {}, errors = [], now = new Date().toISOString() } = {}) {
  const previousEvents = Array.isArray(previous.activity_log) ? previous.activity_log : [];
  const events = [...previousEvents];
  const seen = new Set(previousEvents.map(item => item.id));
  const append = event => {
    if (!seen.has(event.id)) {
      seen.add(event.id);
      events.push({ ...event, detected_at: now });
    }
  };

  const commitSignals = commits.map(item => inspectClaudeCommit(item.commit, item.pull_request))
    .filter(Boolean);
  for (const signal of commitSignals) append({
    ...signal,
    created_at: signal.committed_at || now,
    actor: CLAUDE_BOT_IDENTITY.login,
    repository: itemRepository(signal.pull_request.url),
    url: signal.url || signal.pull_request.url
  });

  const trackedRuns = workflowRuns.filter(run => {
    const name = String(run.name || "").toLowerCase();
    const path = String(run.path || "").toLowerCase();
    return isClaudeBotIdentity(run.actor) || name.includes("claude") ||
      path.includes("claude-code-action") || path.includes("/claude");
  }).slice(0, 50);

  for (const run of trackedRuns) {
    const botActor = isClaudeBotIdentity(run.actor);
    append({
      id: "claude_workflow:" + String(run.id),
      type: "claude_workflow_run",
      severity: botActor ? "blocked_identity" : "review",
      matching_method: botActor ? "github_workflow_actor_identity" : "workflow_name_or_path_match",
      created_at: run.created_at || now,
      actor: run.actor && run.actor.login || "unknown",
      repository: String(run.repository && run.repository.full_name || ""),
      url: String(run.html_url || ""),
      workflow: String(run.name || "Claude-related workflow").slice(0, 160),
      branch: String(run.head_branch || "").slice(0, 160),
      event: String(run.event || "").slice(0, 80),
      conclusion: String(run.conclusion || run.status || "unknown").slice(0, 40),
      summary: botActor
        ? "A GitHub Actions run was triggered by the official Claude Code bot identity."
        : "A workflow name or path matches Claude-related automation; verify the workflow before attributing activity to Claude."
    });
  }

  const uniquePRs = new Map();
  for (const pr of pullRequests) {
    if (!isClaudeBotIdentity({ login: pr.user, id: pr.user_id })) continue;
    const number = Number(pr.number || 0);
    if (!number) continue;
    const payload = {
      number,
      title: String(pr.title || "").slice(0, 240),
      url: String(pr.html_url || ""),
      author: String(pr.user || CLAUDE_BOT_IDENTITY.login),
      state: String(pr.state || "unknown")
    };
    uniquePRs.set(number, payload);
    append({
      id: "claude_pull_request:" + number,
      type: "claude_bot_pull_request",
      severity: "blocked_identity",
      matching_method: "github_pull_request_author_identity",
      created_at: pr.created_at || now,
      actor: CLAUDE_BOT_IDENTITY.login,
      repository: itemRepository(pr.html_url),
      url: pr.html_url || "",
      pull_request: payload,
      summary: "The pull request author is the official Claude Code bot account."
    });
  }
  for (const signal of commitSignals) {
    if (signal.pull_request.number) uniquePRs.set(signal.pull_request.number, signal.pull_request);
  }
  const sortedEvents = events.sort((a, b) =>
    (timestamp(b.detected_at || b.created_at) || 0) -
    (timestamp(a.detected_at || a.created_at) || 0)
  ).slice(0, 100);

  return {
    service: "FLASH CLAUDE ACTIVITY GUARD",
    status: errors.length ? (commitSignals.length || trackedRuns.length ? "partial" : "degraded") : "healthy",
    agent: "Claude Code",
    bot_identity: CLAUDE_BOT_IDENTITY,
    last_checked: now,
    counts: {
      bot_commits: commitSignals.length,
      bot_pull_requests: uniquePRs.size,
      claude_workflow_runs: trackedRuns.length,
      retained_events: sortedEvents.length
    },
    pull_requests: Array.from(uniquePRs.values()),
    commits: commitSignals.slice(0, 100),
    workflow_runs: trackedRuns.map(run => ({
      id: run.id,
      name: String(run.name || "").slice(0, 160),
      path: String(run.path || "").slice(0, 240),
      actor: run.actor && run.actor.login || "unknown",
      event: String(run.event || "").slice(0, 80),
      status: String(run.status || "unknown").slice(0, 40),
      conclusion: String(run.conclusion || "unknown").slice(0, 40),
      created_at: run.created_at || null,
      updated_at: run.updated_at || null,
      head_branch: String(run.head_branch || "").slice(0, 160),
      html_url: String(run.html_url || "")
    })),
    activity_log: sortedEvents,
    errors: errors.slice(0, 10),
    coverage: {
      pull_request_commits: commits.length ? "scanned_subset" : "no_commits_returned",
      workflow_runs: workflowRuns.length ? "first_100_observed" : "no_matching_runs_returned"
    },
    limitations: [
      "Only the official claude[bot] GitHub identity and Claude-named workflow metadata can be identified reliably.",
      "Claude-assisted work committed under a human GitHub identity is not distinguishable from ordinary human work through public Git metadata.",
      "A workflow name/path match is a review signal, not proof that Anthropic Claude generated the code.",
      "This monitor does not inspect private prompts, local agent sessions or contributor devices."
    ]
  };
}

function itemRepository(pullRequestUrl) {
  try {
    const url = new URL(pullRequestUrl);
    const match = url.pathname.match(/^\/([^/]+\/[^/]+)\/pull\//);
    return match ? match[1] : "";
  } catch {
    return "";
  }
}

export function buildCopyGuardTimeline(previous = [], values = {}, checkedAt = new Date().toISOString()) {
  const timeline = Array.isArray(previous) ? [...previous] : [];
  if (timeline.length && timeline[timeline.length - 1].checked_at === checkedAt) return timeline;
  const metrics = [
    "forks_total", "forks_observed", "pull_requests_total", "source_matches",
    "review_flags", "claude_bot_commits", "claude_bot_pull_requests", "claude_workflow_runs"
  ];
  const point = { checked_at: checkedAt };
  for (const key of metrics) point[key] = Math.max(0, Number(values[key] || 0));
  timeline.push(point);
  return timeline.slice(-200);
}

export function compareCopyGuardTimeline(timeline = [], fromIndex = null, toIndex = null) {
  const points = Array.isArray(timeline) ? timeline : [];
  if (!points.length) return { available: false, reason: "No tracker timeline has been collected yet.", from: null, to: null, metrics: [] };
  const last = points.length - 1;
  const normalizeIndex = (value, fallback) => {
    if (value === null || value === undefined || value === "") return fallback;
    const parsed = Number(value);
    return Number.isInteger(parsed) ? Math.max(0, Math.min(last, parsed)) : fallback;
  };
  const startIndex = normalizeIndex(fromIndex, 0);
  const endIndex = normalizeIndex(toIndex, last);
  const start = points[startIndex];
  const end = points[endIndex];
  const keys = [
    ["forks_total", "Total forks"],
    ["forks_observed", "Observed forks"],
    ["pull_requests_total", "Pull requests"],
    ["source_matches", "Potential source matches"],
    ["review_flags", "Review signals"],
    ["claude_bot_commits", "Claude bot commits"],
    ["claude_bot_pull_requests", "Claude bot pull requests"],
    ["claude_workflow_runs", "Claude-related workflow runs"]
  ];
  const metrics = keys.map(([key, label]) => {
    const before = Number(start[key] || 0), after = Number(end[key] || 0);
    return {
      key, label, from: before, to: after,
      delta: after - before,
      percent_change: before === 0 ? (after === 0 ? 0 : null) : Number(((after - before) / before * 100).toFixed(2))
    };
  });
  return {
    available: true,
    from_index: startIndex,
    to_index: endIndex,
    from: start,
    to: end,
    direction: endIndex >= startIndex ? "forward" : "reverse",
    metrics
  };
}
