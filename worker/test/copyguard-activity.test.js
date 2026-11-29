import test from "node:test";
import assert from "node:assert/strict";
import {
  assessForkActivity,
  buildCopyGuardActivityLog,
  COPYGUARD_IDENTITY_LIMITS,
  COPYGUARD_ACTIVITY_LIMITS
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
