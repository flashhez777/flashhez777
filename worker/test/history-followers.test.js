import test from "node:test";
import assert from "node:assert/strict";
import worker from "../src/index.js";

function databaseFor(row) {
  return {
    prepare(sql) {
      return {
        bind() { return this; },
        async all() {
          assert.match(sql, /FROM telemetry_snapshots/);
          return { results: [row] };
        }
      };
    }
  };
}

async function history(row) {
  const response = await worker.fetch(new Request("https://flash.example/api/v1/history?limit=1"), {
    DB: databaseFor(row)
  });
  assert.equal(response.status, 200);
  return (await response.json()).history[0];
}

test("history hides legacy SQLite follower zero when snapshot says owner token is required", async () => {
  const item = await history({
    collected_at: "2026-11-30T12:00:00.000Z",
    followers: 0,
    public_repositories: 3,
    stars: 2,
    forks: 0,
    events_7d: 3,
    pushes_7d: 2,
    status: "healthy",
    payload: JSON.stringify({ profile: { followers: null, followers_status: "owner_token_required" } })
  });
  assert.equal(item.followers, null);
  assert.equal(item.followers_status, "owner_token_required");
});

test("history preserves a real zero when the snapshot is owner-authenticated", async () => {
  const item = await history({
    collected_at: "2026-11-30T12:00:00.000Z",
    followers: 0,
    public_repositories: 3,
    stars: 2,
    forks: 0,
    events_7d: 3,
    pushes_7d: 2,
    status: "healthy",
    payload: JSON.stringify({ profile: { followers: 0, followers_status: "verified_owner_token" } })
  });
  assert.equal(item.followers, 0);
  assert.equal(item.followers_status, "verified_owner_token");
});

test("history does not convert an unverified legacy zero into a verified count", async () => {
  const item = await history({
    collected_at: "2026-11-30T12:00:00.000Z",
    followers: 0,
    public_repositories: 3,
    stars: 2,
    forks: 0,
    events_7d: 3,
    pushes_7d: 2,
    status: "healthy",
    payload: JSON.stringify({ profile: { followers: 0, public_repositories: 3 } })
  });
  assert.equal(item.followers, null);
  assert.equal(item.followers_status, "owner_token_required");
});

test("history retains older positive follower counts while marking their provenance unverified", async () => {
  const item = await history({
    collected_at: "2026-11-30T12:00:00.000Z",
    followers: 8,
    public_repositories: 3,
    stars: 2,
    forks: 0,
    events_7d: 3,
    pushes_7d: 2,
    status: "healthy",
    payload: "{}"
  });
  assert.equal(item.followers, 8);
  assert.equal(item.followers_status, "legacy_unverified");
});
