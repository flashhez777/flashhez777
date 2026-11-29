import test from "node:test";
import assert from "node:assert/strict";
import { createHmac } from "node:crypto";
import {
  configuredPeers,
  configuredOwners,
  repositoryAllowed,
  verifySyncSignature,
  eventFingerprint
} from "../src/index.js";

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
