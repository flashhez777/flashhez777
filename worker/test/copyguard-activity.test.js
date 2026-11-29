import test from "node:test";
import assert from "node:assert/strict";
import {
  assessForkActivity,
  buildCopyGuardActivityLog,
  COPYGUARD_IDENTITY_LIMITS,
  COPYGUARD_ACTIVITY_LIMITS,
  CLAUDE_BOT_IDENTITY,
  isClaudeBotIdentity,
  inspectClaudeCommit,
  buildClaudeActivity,
  buildCopyGuardTimeline,
  compareCopyGuardTimeline
} from "../src/copyguard-activity.js";

const baseline = "2026-11-29T10:00:00.000Z";

function fork(name, createdAt, accountCreatedAt, updatedAt = createdAt) {
  return assessForkActivity({
    full_name: name,
    owner: name.split("/")[0],
    html_url: "https://github.com/" + name,
    created_at: createdAt,
    updated_at: updatedAt,
    default_branch: "main",
    description: "Test fork",
    owner_profile: {
      id: 123,
      login: name.split("/")[0],
      name: "Public Display",
      html_url: "https://github.com/" + name.split("/")[0],
      public_email: null,
      created_at: accountCreatedAt,
      public_repos: 2,
      followers: 1
    }
  });
}

test("CopyGuard records a fork created after the previous scan with public attribution", () => {
  const item = fork(
    "alice/project-copy",
    "2026-11-29T10:05:00.000Z",
    "2026-11-01T10:05:00.000Z"
  );
  const log = buildCopyGuardActivityLog({
    previous: { last_checked: baseline, repository: "flashhez777/flashhez777", forks: [], pull_requests: [], potential_copies: [] },
    forks: [item],
    now: "2026-11-29T10:15:00.000Z"
  });
  assert.equal(log.length, 1);
  assert.equal(log[0].type, "fork_created");
  assert.equal(log[0].actor, "alice");
  assert.equal(log[0].repository, "alice/project-copy");
  assert.equal(log[0].severity, "info");
  assert.equal(log[0].account.name, "Public Display");
});

test("recently created accounts are flagged for review without treating a fork as proof of abuse", () => {
  const item = fork(
    "newuser/project-copy",
    "2026-11-29T10:05:00.000Z",
    "2026-11-25T10:05:00.000Z"
  );
  const log = buildCopyGuardActivityLog({
    previous: { last_checked: baseline, repository: "flashhez777/flashhez777", forks: [], pull_requests: [], potential_copies: [] },
    forks: [item],
    now: "2026-11-29T10:15:00.000Z"
  });
  assert.equal(item.risk_level, "review");
  assert.equal(log[0].severity, "review");
  assert.match(log[0].summary, /recently created GitHub account/);
  assert.equal(COPYGUARD_ACTIVITY_LIMITS.a_fork_alone_is_not_abuse, true);
});

test("first scan establishes a baseline instead of misreporting old forks as new", () => {
  const item = fork(
    "olduser/old-fork",
    "2026-11-01T10:00:00.000Z",
    "2025-01-01T10:00:00.000Z"
  );
  const log = buildCopyGuardActivityLog({
    previous: { last_checked: null, forks: [], pull_requests: [], potential_copies: [] },
    forks: [item],
    now: "2026-11-29T10:15:00.000Z"
  });
  assert.deepEqual(log, []);
});

test("a burst of five new forks creates an aggregate review signal", () => {
  const forks = Array.from({ length: 5 }, (_, index) =>
    fork(
      "user" + index + "/fork-" + index,
      "2026-11-29T10:0" + (index + 1) + ":00.000Z",
      "2025-01-01T10:00:00.000Z"
    )
  );
  const log = buildCopyGuardActivityLog({
    previous: { last_checked: baseline, repository: "flashhez777/flashhez777", forks: [], pull_requests: [], potential_copies: [] },
    forks,
    now: "2026-11-29T10:15:00.000Z"
  });
  assert.equal(log.filter(entry => entry.type === "fork_created").length, 5);
  assert.equal(log.filter(entry => entry.type === "fork_burst").length, 1);
  assert.equal(log.find(entry => entry.type === "fork_burst").severity, "review");
});

test("exact source-marker matches are review leads, not proof", () => {
  const log = buildCopyGuardActivityLog({
    previous: { last_checked: baseline, repository: "flashhez777/flashhez777", forks: [], pull_requests: [], potential_copies: [] },
    potentialCopies: [{
      full_name: "example/copied-project",
      path: "worker/src/copyguard.js",
      html_url: "https://github.com/example/copied-project/blob/main/worker/src/copyguard.js",
      matched_marker: "FLASHHEZ777_COPYGUARD_SOURCE_FINGERPRINT_2026"
    }],
    now: "2026-11-29T10:15:00.000Z"
  });
  assert.equal(log[0].type, "source_marker_match");
  assert.equal(log[0].severity, "review");
  assert.match(log[0].details.evidence, /not proof/);
});

test("identity boundary explicitly excludes private network and device identifiers", () => {
  assert.equal(COPYGUARD_IDENTITY_LIMITS.ip_address, "not_provided_by_github_fork_metadata");
  assert.equal(COPYGUARD_IDENTITY_LIMITS.mac_address, "not_transmitted_over_http");
  assert.equal(COPYGUARD_IDENTITY_LIMITS.device_fingerprint, "not_provided_by_github_fork_metadata");
  assert.equal(COPYGUARD_IDENTITY_LIMITS.private_email, "not_accessible");
  assert.equal(COPYGUARD_IDENTITY_LIMITS.public_email, "included_only_when_explicitly_public_on_the_github_profile");
});


test("Claude guard recognizes the official bot account by stable GitHub identity", () => {
  assert.equal(isClaudeBotIdentity({ login: "claude[bot]", id: 41898282 }), true);
  assert.equal(isClaudeBotIdentity({ login: "someone-else", id: 41898282 }), true);
  assert.equal(isClaudeBotIdentity({ login: "claude-helper[bot]", id: 99 }), false);
  assert.equal(isClaudeBotIdentity({ login: "human-user", id: 99 }), false);
  assert.equal(CLAUDE_BOT_IDENTITY.login, "claude[bot]");
  assert.equal(CLAUDE_BOT_IDENTITY.id, 41898282);
});

test("Claude commit inspection requires GitHub-linked bot author or committer attribution", () => {
  const match = inspectClaudeCommit({
    sha: "abc123",
    html_url: "https://github.com/example/repo/commit/abc123",
    author: { login: "claude[bot]", id: 41898282 },
    committer: { login: "claude[bot]", id: 41898282 },
    commit: {
      message: "Add generated patch",
      author: { name: "Claude", email: "private@example.invalid" },
      committer: { name: "Claude", email: "private@example.invalid", date: "2026-11-29T11:00:00Z" }
    }
  }, { number: 7, title: "Test", html_url: "https://github.com/example/repo/pull/7", user: "claude[bot]" });
  assert.equal(match.type, "claude_bot_commit");
  assert.equal(match.matching_method, "github_author_and_committer_identity");
  assert.equal(match.pull_request.number, 7);
  assert.equal(JSON.stringify(match).includes("private@example.invalid"), false);
  assert.equal(inspectClaudeCommit({
    sha: "def456", author: { login: "human" }, committer: { login: "human" },
    commit: { author: { name: "Claude", email: "someone@example.invalid" }, committer: {} }
  }), null);
});

test("Claude activity distinguishes exact bot runs from workflow-name review signals", () => {
  const result = buildClaudeActivity({
    commits: [{
      commit: {
        sha: "123abc", html_url: "https://github.com/a/b/commit/123abc",
        author: { login: "claude[bot]", id: 41898282 },
        committer: { login: "claude[bot]", id: 41898282 },
        commit: { message: "Generated change", author: {}, committer: { date: "2026-11-29T11:00:00Z" } }
      },
      pull_request: { number: 4, title: "Bot PR", html_url: "https://github.com/a/b/pull/4", user: "claude[bot]" }
    }],
    workflowRuns: [
      { id: 1, name: "Claude Code Action", path: ".github/workflows/claude.yml", actor: { login: "human" }, event: "issue_comment", status: "completed", conclusion: "success", html_url: "https://github.com/a/b/actions/runs/1" },
      { id: 2, name: "CI", path: ".github/workflows/ci.yml", actor: { login: "claude[bot]", id: 41898282 }, status: "completed", html_url: "https://github.com/a/b/actions/runs/2" }
    ],
    now: "2026-11-29T11:05:00Z"
  });
  assert.equal(result.counts.bot_commits, 1);
  assert.equal(result.counts.bot_pull_requests, 1);
  assert.equal(result.counts.claude_workflow_runs, 2);
  assert.equal(result.activity_log.find(item => item.id === "claude_workflow:1").severity, "review");
  assert.equal(result.activity_log.find(item => item.id === "claude_workflow:2").severity, "blocked_identity");
  assert.ok(result.limitations.some(item => item.includes("human GitHub identity")));
});

test("CopyGuard timeline compares scan metrics and calculates signed deltas", () => {
  const points = buildCopyGuardTimeline([], {
    forks_total: 2, forks_observed: 2, pull_requests_total: 1,
    source_matches: 0, review_flags: 0, claude_bot_commits: 0,
    claude_bot_pull_requests: 0, claude_workflow_runs: 0
  }, "2026-11-29T10:00:00Z");
  const next = buildCopyGuardTimeline(points, {
    forks_total: 5, forks_observed: 5, pull_requests_total: 2,
    source_matches: 1, review_flags: 1, claude_bot_commits: 2,
    claude_bot_pull_requests: 1, claude_workflow_runs: 3
  }, "2026-11-29T10:15:00Z");
  const comparison = compareCopyGuardTimeline(next, 0, 1);
  assert.equal(comparison.available, true);
  assert.equal(comparison.metrics.find(item => item.key === "forks_total").delta, 3);
  assert.equal(comparison.metrics.find(item => item.key === "claude_bot_commits").delta, 2);
  assert.equal(comparison.metrics.find(item => item.key === "source_matches").percent_change, null);
  assert.equal(next.length, 2);
});

test("CopyGuard timeline stays bounded to the most recent 200 scans", () => {
  const many = Array.from({ length: 205 }, (_, i) => ({
    checked_at: new Date(Date.UTC(2026, 0, 1, 0, i)).toISOString(),
    forks_total: i
  }));
  const trimmed = buildCopyGuardTimeline(many, { forks_total: 999 }, "2026-11-29T12:00:00Z");
  assert.equal(trimmed.length, 200);
  assert.equal(trimmed[trimmed.length - 1].forks_total, 999);
});

test("timeline comparison safely handles an empty history", () => {
  const result = compareCopyGuardTimeline([]);
  assert.equal(result.available, false);
});

test("timeline comparison defaults to the first and latest samples when indexes are omitted", () => {
  const points = [
    { checked_at: "2026-11-29T10:00:00Z", forks_total: 3 },
    { checked_at: "2026-11-29T10:15:00Z", forks_total: 5 },
    { checked_at: "2026-11-29T10:30:00Z", forks_total: 9 }
  ];
  const result = compareCopyGuardTimeline(points);
  assert.equal(result.available, true);
  assert.equal(result.from_index, 0);
  assert.equal(result.to_index, 2);
  assert.equal(result.from.checked_at, points[0].checked_at);
  assert.equal(result.to.checked_at, points[2].checked_at);
  assert.equal(result.metrics.find(item => item.key === "forks_total").delta, 6);
});

test("Claude activity identifies bot-authored PRs even before any bot commit is present", () => {
  const result = buildClaudeActivity({
    pullRequests: [{
      number: 44,
      title: "Bot-authored change",
      user: "claude[bot]",
      user_id: 41898282,
      state: "open",
      created_at: "2026-11-29T11:00:00Z",
      html_url: "https://github.com/example/repo/pull/44"
    }],
    now: "2026-11-29T11:05:00Z"
  });
  assert.equal(result.counts.bot_commits, 0);
  assert.equal(result.counts.bot_pull_requests, 1);
  assert.equal(result.pull_requests[0].number, 44);
  assert.equal(result.activity_log[0].type, "claude_bot_pull_request");
  assert.equal(result.activity_log[0].severity, "blocked_identity");
});
