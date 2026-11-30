import test from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import worker from "../src/index.js";
import { isAICrawlerUserAgent, TDMREP_RULES } from "../src/copyguard.js";
import {
  readBoundedResponse,
  githubApiUrl,
  configuredPeers,
  configuredOwners,
  repositoryAllowed,
  verifySyncSignature,
  eventFingerprint,
  syncApiManifest,
  constantTimeEqual,
  validSyncRequestId,
  runUnifiedSync,
  deriveSyncHealthStatus,
  getCopyGuardActivity,
  getCopyGuardTracker,
  getCopyGuardAIActivity,
  persistCopyGuardSnapshot
} from "../src/index.js";



test("GitHub API response reader accepts bounded UTF-8 JSON bodies", async () => {
  const response = new Response(JSON.stringify({ login: "flashhez777" }), {
    headers: { "content-type": "application/json" }
  });
  const body = await readBoundedResponse(response, 1024);
  assert.deepEqual(JSON.parse(body), { login: "flashhez777" });
});

test("GitHub API response reader rejects oversized declared content lengths", async () => {
  const response = new Response("short", {
    headers: { "content-length": "128" }
  });
  await assert.rejects(
    readBoundedResponse(response, 16),
    /exceeded 16 bytes/
  );
});

test("GitHub API response reader bounds streamed bodies without content length", async () => {
  const encoder = new TextEncoder();
  const response = new Response(new ReadableStream({
    start(controller) {
      controller.enqueue(encoder.encode("12345678"));
      controller.enqueue(encoder.encode("abcdefgh"));
      controller.close();
    }
  }));
  await assert.rejects(
    readBoundedResponse(response, 12),
    /exceeded 12 bytes/
  );
});

test("GitHub API URLs preserve an Enterprise API prefix and remain same-origin", () => {
  assert.equal(
    githubApiUrl("https://git.example.test/api/v3", "/users/flashhez777/repos?per_page=100&page=1"),
    "https://git.example.test/api/v3/users/flashhez777/repos?per_page=100&page=1"
  );
  assert.equal(
    githubApiUrl("https://api.github.com/", "/users/flashhez777"),
    "https://api.github.com/users/flashhez777"
  );
  assert.equal(
    githubApiUrl("http://localhost:8787/api/v3", "/user"),
    "http://localhost:8787/api/v3/user"
  );
});

test("GitHub API URL validation rejects insecure remote URLs and embedded credentials", () => {
  for (const value of [
    "http://api.github.com",
    "https://user:password@api.github.com",
    "https://api.github.com/?token=secret",
    "https://api.github.com/#fragment",
    "not-a-url"
  ]) {
    assert.throws(() => githubApiUrl(value, "/user"));
  }
});

test("GitHub API path validation rejects malformed and cross-origin path forms", () => {
  for (const value of ["", "user", "//attacker.example/path", "/user\\nX-Test: injected", "/user\\\\@attacker"]) {
    assert.throws(() => githubApiUrl("https://api.github.com", value));
  }
});

test("peer configuration accepts unique HTTPS endpoints only", () => {
  const peers = configuredPeers({
    SYNC_PEERS: JSON.stringify([
      "https://telemetry-a.example.workers.dev/",
      "https://telemetry-b.example.workers.dev",
      "https://telemetry-a.example.workers.dev",
      "http://insecure.example",
      "https://user:pass@bad.example"
    ])
  });
  assert.deepEqual(peers, [
    "https://telemetry-a.example.workers.dev",
    "https://telemetry-b.example.workers.dev"
  ]);
});

test("owner allow-list is case-insensitive and repository-scoped", () => {
  const env = { GITHUB_ALLOWED_OWNERS: "flashhez777, ExampleOrg" };
  assert.deepEqual(configuredOwners(env), ["flashhez777", "exampleorg"]);
  assert.equal(repositoryAllowed(env, "FLASHHEZ777/profile"), true);
  assert.equal(repositoryAllowed(env, "exampleorg/service"), true);
  assert.equal(repositoryAllowed(env, "attacker/profile"), false);
  assert.equal(repositoryAllowed(env, "../profile"), false);
  assert.equal(repositoryAllowed(env, "flashhez777"), false);
});

test("sync HMAC validates current payload and rejects tampering or stale timestamps", async () => {
  const secret = "test-only-shared-key";
  const timestamp = String(Math.floor(Date.now() / 1000));
  const body = JSON.stringify({ version: 1, node_id: "test-node", events: [] });
  const raw = new TextEncoder().encode(body);
  const digest = createHmac("sha256", secret).update(timestamp + "." + body).digest("hex");
  const signature = "sha256=" + digest;

  assert.equal(await verifySyncSignature(secret, timestamp, raw, signature), true);
  assert.equal(await verifySyncSignature(secret, timestamp, new TextEncoder().encode(body + " "), signature), false);
  assert.equal(await verifySyncSignature(secret, String(Number(timestamp) - 600), raw, signature), false);
  assert.equal(await verifySyncSignature(secret, timestamp, raw, "sha256=invalid"), false);
});

test("event fingerprint is stable within an instance and isolated across GitHub hosts", async () => {
  const event = {
    type: "PushEvent",
    repository: "flashhez777/profile",
    actor: "flashhez777",
    action: "",
    createdAt: "2026-11-29T00:00:00.000Z",
    instance_url: "https://github.com",
    payload: { ref: "refs/heads/main", head: "abc123", before: "def456" }
  };
  const first = await eventFingerprint(event, "event-1");
  const second = await eventFingerprint({ ...event }, "event-1");
  const enterprise = await eventFingerprint({ ...event, instance_url: "https://git.example.net" }, "event-1");
  assert.equal(first, second);
  assert.notEqual(first, enterprise);
});

test("FLASH Sync API manifest describes the complete GitHub-to-D1 pipeline", () => {
  const manifest = syncApiManifest({ GITHUB_USERNAME: "flashhez777", GITHUB_WEB_URL: "https://github.com" });
  assert.equal(manifest.service, "FLASH SYNC");
  assert.equal(manifest.api_version, "1.0.0");
  assert.equal(manifest.protocol_version, 1);
  assert.ok(manifest.sources.some(source => source.id === "github-profile"));
  assert.ok(manifest.sources.some(source => source.id === "github-webhooks"));
  assert.ok(manifest.sources.some(source => source.id === "federation-peers"));
  assert.ok(manifest.sinks.includes("telemetry_snapshots"));
  assert.ok(manifest.sinks.includes("sync_runs"));
  assert.ok(manifest.sinks.includes("Fallen Angel desktop"));
  assert.equal(manifest.cadence.run_history_retention_days, 90);
  assert.ok(manifest.endpoints.some(endpoint => endpoint.path === "/api/v1/telemetry"));
  assert.ok(manifest.endpoints.some(endpoint => endpoint.path === "/api/v1/history?limit=120"));
  assert.ok(manifest.endpoints.some(endpoint => endpoint.path === "/dashboard.svg"));
  assert.ok(manifest.endpoints.some(endpoint => endpoint.path === "/api/v1/sync/run" && endpoint.auth === "bearer-token"));
});

test("FLASH Sync API tokens compare safely and request IDs are tightly validated", () => {
  assert.equal(constantTimeEqual("high-entropy-token", "high-entropy-token"), true);
  assert.equal(constantTimeEqual("high-entropy-token", "high-entropy-t0ken"), false);
  assert.equal(constantTimeEqual("short", "a much longer value"), false);
  assert.equal(constantTimeEqual("", ""), true);
  assert.equal(validSyncRequestId("profile-run:2026.11.29"), true);
  assert.equal(validSyncRequestId("tiny"), false);
  assert.equal(validSyncRequestId("bad key with spaces"), false);
  assert.equal(validSyncRequestId("x".repeat(101)), false);
});

test("manifest route remains public and manual full-sync route requires its bearer secret", async () => {
  const manifestResponse = await worker.fetch(new Request("https://flash.example/api/v1/sync/manifest"), {
    GITHUB_USERNAME: "flashhez777"
  });
  assert.equal(manifestResponse.status, 200);
  const manifest = await manifestResponse.json();
  assert.equal(manifest.service, "FLASH SYNC");
  assert.equal(manifest.api_version, "1.0.0");

  const missingSecret = await worker.fetch(new Request("https://flash.example/api/v1/sync/run", { method: "POST" }), {});
  assert.equal(missingSecret.status, 503);

  const unauthorized = await worker.fetch(new Request("https://flash.example/api/v1/sync/run", {
    method: "POST",
    headers: { authorization: "Bearer wrong-token" }
  }), { FLASH_SYNC_API_TOKEN: "correct-token-that-is-long-enough-for-a-test" });
  assert.equal(unauthorized.status, 401);

  const preflight = await worker.fetch(new Request("https://flash.example/api/v1/sync/run", {
    method: "OPTIONS",
    headers: { origin: "https://client.example", "access-control-request-headers": "authorization,idempotency-key" }
  }), {});
  assert.match(preflight.headers.get("access-control-allow-headers") || "", /authorization/);
});

test("unified sync refuses a concurrent collector run when the D1 lock is held", async () => {
  const db = {
    prepare(sql) {
      return {
        bind() { return this; },
        async first() {
          if (sql.includes("SELECT owner_id,expires_at FROM sync_locks")) {
            return { owner_id: "active-run", expires_at: new Date(Date.now() + 60000).toISOString() };
          }
          if (sql.includes("INSERT INTO sync_locks")) return null;
          throw new Error("Unexpected query: " + sql);
        }
      };
    }
  };
  const result = await runUnifiedSync({ DB: db }, { trigger: "api" });
  assert.equal(result.busy, true);
  assert.equal(result.run.status, "busy");
  assert.equal(result.run.active_run_id, "active-run");
});

test("unified sync returns the original run for a previously used idempotency key", async () => {
  const existing = {
    run_id: "prior-run",
    request_id: "desktop-run-0001",
    trigger: "api",
    started_at: "2026-11-29T08:00:00.000Z",
    status: "healthy"
  };
  const db = {
    prepare(sql) {
      return {
        bind() { return this; },
        async first() {
          if (sql.includes("WHERE request_id=?")) return existing;
          throw new Error("Unexpected query: " + sql);
        }
      };
    }
  };
  const result = await runUnifiedSync({ DB: db }, { trigger: "api", requestId: "desktop-run-0001" });
  assert.equal(result.duplicate, true);
  assert.equal(result.busy, false);
  assert.equal(result.run.run_id, "prior-run");
});

test("FLASH Sync health treats degraded or stale configured peers as service degradation", () => {
  const healthyFederation = { status: "healthy", nodes: [{ status: "healthy" }] };
  const pendingFederation = { status: "pending", nodes: [] };
  const staleNodeFederation = { status: "healthy", nodes: [{ status: "stale" }] };
  const disabledFederation = { status: "disabled", nodes: [] };

  assert.equal(deriveSyncHealthStatus("healthy", 10, healthyFederation), "healthy");
  assert.equal(deriveSyncHealthStatus("healthy", 10, pendingFederation), "degraded");
  assert.equal(deriveSyncHealthStatus("healthy", 10, staleNodeFederation), "degraded");
  assert.equal(deriveSyncHealthStatus("healthy", 10, disabledFederation), "healthy");
  assert.equal(deriveSyncHealthStatus("healthy", 10, healthyFederation, "partial"), "degraded");
  assert.equal(deriveSyncHealthStatus("healthy", 10, healthyFederation, "degraded"), "degraded");
  assert.equal(deriveSyncHealthStatus("healthy", 10, healthyFederation, "healthy"), "healthy");
  assert.equal(deriveSyncHealthStatus("degraded", 10, healthyFederation), "degraded");
  assert.equal(deriveSyncHealthStatus("healthy", 181, healthyFederation), "stale");
  assert.equal(deriveSyncHealthStatus("waiting_for_first_sync", null, disabledFederation), "waiting_for_first_sync");
});

test("FLASH CopyGuard identifies common AI crawlers and leaves ordinary browsers alone", () => {
  assert.equal(isAICrawlerUserAgent("Mozilla/5.0 compatible; GPTBot/1.2"), true);
  assert.equal(isAICrawlerUserAgent("ClaudeBot/1.0"), true);
  assert.equal(isAICrawlerUserAgent("PerplexityBot"), true);
  assert.equal(isAICrawlerUserAgent("CCBot/2.0"), true);
  assert.equal(isAICrawlerUserAgent("Mozilla/5.0 Chrome/158.0.0.0 Safari/537.36"), false);
  assert.equal(isAICrawlerUserAgent(""), false);
});

test("FLASH CopyGuard publishes TDM reservation and blocks recognized crawler requests", async () => {
  const blocked = await worker.fetch(new Request("https://flash.example/api/v1/sync/manifest", {
    headers: { "user-agent": "GPTBot/1.2" }
  }), {});
  assert.equal(blocked.status, 403);
  assert.equal(blocked.headers.get("tdm-reservation"), "1");
  assert.equal(blocked.headers.get("x-flash-copyguard"), "rights-reserved");
  assert.equal((await blocked.json()).code, "FLASH_COPYGUARD_AI_CRAWLER_BLOCKED");

  const disclosure = await worker.fetch(new Request("https://flash.example/.well-known/tdmrep.json", {
    headers: { "user-agent": "GPTBot/1.2" }
  }), {});
  assert.equal(disclosure.status, 200);
  assert.deepEqual(await disclosure.json(), TDMREP_RULES);

  const robots = await worker.fetch(new Request("https://flash.example/robots.txt"), {});
  const robotsBody = await robots.text();
  assert.match(robotsBody, /User-agent: gptbot/);
  assert.match(robotsBody, /Disallow: \//);

  const ordinary = await worker.fetch(new Request("https://flash.example/api/v1/sync/manifest", {
    headers: { "user-agent": "Mozilla/5.0 Chrome/158.0.0.0 Safari/537.36" }
  }), { GITHUB_USERNAME: "flashhez777" });
  assert.equal(ordinary.status, 200);
  assert.equal(ordinary.headers.get("tdm-reservation"), "1");

  const head = await worker.fetch(new Request("https://flash.example/api/v1/sync/manifest", {
    method: "HEAD",
    headers: { "user-agent": "GPTBot/1.2" }
  }), {});
  assert.equal(head.status, 403);
  assert.equal(head.headers.get("tdm-reservation"), "1");
});

test("FLASH CopyGuard tracker responds with an explicit not-yet-scanned cache state", async () => {
  const db = { prepare() { return { bind() { return this; }, async first() { return null; } }; } };
  const response = await worker.fetch(new Request("https://flash.example/api/v1/copyguard/tracker"), { DB: db });
  assert.equal(response.status, 200);
  const result = await response.json();
  assert.equal(result.service, "FLASH COPYGUARD TRACKER");
  assert.equal(result.status, "waiting_for_first_scan");
  assert.equal(result.repository, "flashhez777/flashhez777");
  assert.deepEqual(result.forks, []);
  assert.deepEqual(result.pull_requests, []);
  assert.deepEqual(result.potential_copies, []);
  assert.deepEqual(result.activity_log, []);
  assert.equal(result.identity_limits.mac_address, "not_transmitted_over_http");
  assert.deepEqual(result.timeline, []);
  assert.equal(result.ai_activity.status, "waiting_for_first_scan");
});

test("FLASH CopyGuard exposes dedicated Claude AI activity and timeline comparison endpoints", async () => {
  const db = {
    prepare() {
      return {
        bind() { return this; },
        async first() { return null; },
        async all() { return { results: [] }; }
      };
    }
  };
  const aiResponse = await worker.fetch(new Request("https://flash.example/api/v1/copyguard/ai-activity"), { DB: db });
  assert.equal(aiResponse.status, 200);
  const ai = await aiResponse.json();
  assert.equal(ai.service, "FLASH CLAUDE ACTIVITY GUARD");
  assert.equal(ai.enforcement.target_identity, "claude[bot]");
  assert.match(ai.enforcement.action, /close PRs/);

  const compareResponse = await worker.fetch(new Request("https://flash.example/api/v1/copyguard/compare"), { DB: db });
  assert.equal(compareResponse.status, 200);
  const comparison = await compareResponse.json();
  assert.equal(comparison.service, "FLASH COPYGUARD TIMELINE COMPARISON");
  assert.equal(comparison.comparison.available, false);
});

test("CopyGuard activity endpoint exposes the public fork inventory and explicit identity limits", async () => {
  const db = {
    prepare(sql) {
      return {
        bind() { return this; },
        async first() { return null; },
        async all() { return { results: [] }; }
      };
    }
  };
  const response = await worker.fetch(new Request("https://flash.example/api/v1/copyguard/activity?limit=80"), { DB: db });
  assert.equal(response.status, 200);
  const result = await response.json();
  assert.equal(result.service, "FLASH COPYGUARD TRACKER");
  assert.deepEqual(result.activity_log, []);
  assert.deepEqual(result.forks, []);
  assert.equal(result.identity_limits.ip_address, "not_provided_by_github_fork_metadata");
  assert.equal(result.identity_limits.private_email, "not_accessible");
  assert.equal(result.identity_limits.public_email, "included_only_when_explicitly_public_on_the_github_profile");
});

test("CopyGuard activity endpoint merges verified repository fork webhook events", async () => {
  const event = {
    event_key: "a".repeat(64),
    actor: "new-forker",
    created_at: "2026-11-29T10:05:00.000Z",
    received_at: "2026-11-29T10:05:01.000Z",
    summary: "Forked flashhez777/flashhez777 → new-forker/flashhez777",
    url: "https://github.com/new-forker/flashhez777",
    source: "github-webhook"
  };
  const db = {
    prepare(sql) {
      return {
        bind() { return this; },
        async first() { return null; },
        async all() { return sql.includes("FROM telemetry_events") ? { results: [event] } : { results: [] }; }
      };
    }
  };
  const result = await getCopyGuardActivity(db, 20);
  assert.equal(result.activity_log.length, 1);
  assert.equal(result.activity_log[0].type, "fork_event_received");
  assert.equal(result.activity_log[0].actor, "new-forker");
  assert.equal(result.activity_log[0].details.source, "github-webhook");
});


test("CopyGuard snapshot persists scan points and deduplicated activity into D1", async () => {
  const calls = [];
  const db = {
    prepare(sql) {
      return {
        sql,
        args: [],
        bind(...args) { this.args = args; return this; },
        async run() { calls.push({ sql: this.sql, args: this.args }); return { success: true }; }
      };
    },
    async batch(statements) {
      calls.push(...statements.map(statement => ({ sql: statement.sql, args: statement.args })));
      return statements.map(() => ({ success: true }));
    }
  };
  const event = {
    id: "fork_created:" + "x".repeat(300),
    type: "fork_created",
    severity: "info",
    actor: "alice",
    created_at: "2026-11-29T10:00:00Z",
    detected_at: "2026-11-29T10:02:00Z",
    url: "https://github.com/alice/project"
  };
  const snapshot = {
    repository: "flashhez777/flashhez777",
    last_checked: "2026-11-29T10:15:00Z",
    status: "healthy",
    counts: { forks_total: 4 },
    timeline: [{ checked_at: "2026-11-29T10:15:00Z", forks_total: 4 }],
    activity_log: [event],
    ai_activity: { activity_log: [event] }
  };
  const result = await persistCopyGuardSnapshot(db, snapshot);
  assert.deepEqual(result, { scans: 1, events: 1 });
  assert.ok(calls.some(call => call.sql.includes("INSERT INTO copyguard_scans")));
  assert.ok(calls.some(call => call.sql.includes("INSERT INTO copyguard_activity_events")));
  const persistedEvent = calls.find(call => call.sql.includes("INSERT INTO copyguard_activity_events"));
  assert.equal(persistedEvent.args[0], event.id);
  assert.ok(persistedEvent.args[0].length > 255);
  assert.ok(calls.some(call => call.sql.includes("UPDATE copyguard_scans SET payload_json")));
  assert.ok(calls.some(call => call.sql.includes("DELETE FROM copyguard_scans")));
  assert.ok(calls.some(call => call.sql.includes("DELETE FROM copyguard_activity_events")));
});

test("CopyGuard tracker recovers its timeline from durable SQL rows", async () => {
  const snapshot = {
    service: "FLASH COPYGUARD TRACKER",
    status: "healthy",
    repository: "flashhez777/flashhez777",
    last_checked: "2026-11-29T10:15:00Z",
    counts: { forks_total: 4 },
    timeline: [{ checked_at: "2026-11-29T10:00:00Z", forks_total: 3 }],
    forks: [],
    pull_requests: [],
    potential_copies: [],
    activity_log: []
  };
  const durablePoint = {
    checked_at: "2026-11-29T10:15:00Z",
    forks_total: 4,
    pull_requests_total: 2
  };
  const db = {
    prepare(sql) {
      return {
        bind() { return this; },
        async first() {
          if (sql.includes("FROM service_state")) return { value: JSON.stringify(snapshot) };
          return null;
        },
        async all() {
          if (sql.includes("FROM copyguard_scans")) {
            return { results: [{
              checked_at: durablePoint.checked_at,
              status: "healthy",
              counts_json: JSON.stringify({ forks_total: 4 }),
              timeline_point_json: JSON.stringify(durablePoint)
            }] };
          }
          if (sql.includes("FROM copyguard_activity_events")) {
            return { results: [{
              event_id: "claude_webhook:delivery-1",
              payload_json: JSON.stringify({
                id: "claude_webhook:delivery-1",
                type: "claude_github_webhook",
                actor: "claude[bot]",
                repository: "flashhez777/flashhez777",
                created_at: durablePoint.checked_at,
                detected_at: durablePoint.checked_at
              })
            }] };
          }
          return { results: [] };
        }
      };
    }
  };
  const result = await getCopyGuardTracker(db);
  assert.equal(result.timeline.length, 1);
  assert.equal(result.timeline[0].pull_requests_total, 2);
  assert.equal(result.timeline[0].checked_at, durablePoint.checked_at);
  assert.equal(result.persistence.scan_history, "d1");
  assert.equal(result.activity_log.length, 1);
  assert.equal(result.activity_log[0].id, "claude_webhook:delivery-1");
});


test("CopyGuard tracker prefers a newer durable D1 snapshot when the service-state cache lags", async () => {
  const staleSnapshot = {
    service: "FLASH COPYGUARD TRACKER",
    status: "partial",
    repository: "flashhez777/flashhez777",
    last_checked: "2026-11-29T10:00:00Z",
    counts: { forks_total: 3 },
    timeline: [{ checked_at: "2026-11-29T10:00:00Z", forks_total: 3 }],
    forks: [], pull_requests: [], potential_copies: [], activity_log: []
  };
  const durableSnapshot = {
    ...staleSnapshot,
    status: "healthy",
    last_checked: "2026-11-29T10:15:00Z",
    counts: { forks_total: 8 },
    timeline: [{ checked_at: "2026-11-29T10:15:00Z", forks_total: 8 }]
  };
  let queriedRepository = null;
  const db = {
    prepare(sql) {
      return {
        bind(...args) {
          if (sql.includes("payload_json<>''")) queriedRepository = args[0];
          return this;
        },
        async first() {
          if (sql.includes("FROM service_state")) return { value: JSON.stringify(staleSnapshot) };
          if (sql.includes("FROM copyguard_scans") && sql.includes("payload_json<>''")) {
            return { payload_json: JSON.stringify(durableSnapshot) };
          }
          return null;
        },
        async all() {
          if (sql.includes("FROM copyguard_scans")) return { results: [] };
          if (sql.includes("FROM copyguard_activity_events")) return { results: [] };
          return { results: [] };
        }
      };
    }
  };
  const result = await getCopyGuardTracker(db);
  assert.equal(queriedRepository, staleSnapshot.repository);
  assert.equal(result.last_checked, durableSnapshot.last_checked);
  assert.equal(result.status, "healthy");
  assert.equal(result.counts.forks_total, 8);
  assert.equal(result.timeline[0].forks_total, 8);
});

test("Claude webhook activity retains its repository from the SQL row", async () => {
  const snapshot = {
    service: "FLASH COPYGUARD TRACKER",
    status: "healthy",
    repository: "flashhez777/flashhez777",
    last_checked: "2026-11-29T10:15:00Z",
    counts: {},
    timeline: [],
    activity_log: [],
    ai_activity: { activity_log: [] }
  };
  let query = "";
  const db = {
    prepare(sql) {
      query = sql;
      return {
        bind() { return this; },
        async first() {
          if (sql.includes("FROM service_state")) return { value: JSON.stringify(snapshot) };
          return null;
        },
        async all() {
          if (sql.includes("FROM copyguard_scans") || sql.includes("FROM copyguard_activity_events")) return { results: [] };
          if (sql.includes("FROM telemetry_events")) return { results: [{
            event_key: "delivery-1",
            event_type: "PullRequestEvent",
            action: "opened",
            repository: "flashhez777/flashhez777",
            actor: "claude[bot]",
            created_at: "2026-11-29T10:15:00Z",
            received_at: "2026-11-29T10:15:01Z",
            summary: "Claude bot opened a PR",
            url: "https://github.com/flashhez777/flashhez777/pull/42",
            source: "github-webhook"
          }] };
          return { results: [] };
        }
      };
    }
  };
  const result = await getCopyGuardAIActivity(db);
  assert.match(query, /repository/);
  assert.equal(result.ai_activity.webhook_events[0].repository, "flashhez777/flashhez777");
});
