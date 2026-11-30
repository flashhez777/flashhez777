import test from "node:test";
import assert from "node:assert/strict";
import { resolveCloudflareAccountId } from "../cloudflare-account.mjs";

const ACCOUNT_A = "0123456789abcdef0123456789abcdef";
const ACCOUNT_B = "abcdef0123456789abcdef0123456789";

function response(payload, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    async json() { return payload; }
  };
}

test("an explicit Cloudflare account ID is validated and avoids account-list API calls", async () => {
  let called = false;
  const id = await resolveCloudflareAccountId({
    accountId: ACCOUNT_A,
    apiToken: "",
    fetchImpl: async () => { called = true; throw new Error("must not fetch"); }
  });
  assert.equal(id, ACCOUNT_A);
  assert.equal(called, false);
});

test("an invalid explicit Cloudflare account ID is rejected", async () => {
  await assert.rejects(
    resolveCloudflareAccountId({ accountId: "not-an-account-id", apiToken: "token" }),
    /32-character hexadecimal/
  );
});

test("account discovery selects the only accessible Cloudflare account", async () => {
  let request;
  const id = await resolveCloudflareAccountId({
    apiToken: "test-token",
    fetchImpl: async (url, options) => {
      request = { url, options };
      return response({
        success: true,
        result: [{ id: ACCOUNT_A, name: "FLASH account" }],
        result_info: { total_count: 1 }
      });
    }
  });
  assert.equal(id, ACCOUNT_A);
  assert.match(request.url, /api\.cloudflare\.com\/client\/v4\/accounts/);
  assert.equal(request.options.headers.Authorization, "Bearer test-token");
  assert.equal(request.options.redirect, "error");
  assert.equal(request.url.includes("test-token"), false);
});

test("account discovery refuses to choose between multiple accounts", async () => {
  await assert.rejects(
    resolveCloudflareAccountId({
      apiToken: "test-token",
      fetchImpl: async () => response({
        success: true,
        result: [{ id: ACCOUNT_A }, { id: ACCOUNT_B }],
        result_info: { total_count: 2 }
      })
    }),
    /multiple accounts.*refusing to guess/i
  );
});

test("account discovery detects multiple accounts even when only one result is returned", async () => {
  await assert.rejects(
    resolveCloudflareAccountId({
      apiToken: "test-token",
      fetchImpl: async () => response({
        success: true,
        result: [{ id: ACCOUNT_A }],
        result_info: { total_count: 3 }
      })
    }),
    /multiple accounts.*refusing to guess/i
  );
});

test("account discovery rejects empty account results", async () => {
  await assert.rejects(
    resolveCloudflareAccountId({
      apiToken: "test-token",
      fetchImpl: async () => response({ success: true, result: [], result_info: { total_count: 0 } })
    }),
    /No Cloudflare account was returned/
  );
});

test("account discovery explains an authorization failure without leaking token data", async () => {
  await assert.rejects(
    resolveCloudflareAccountId({
      apiToken: "sensitive-test-token",
      fetchImpl: async () => response({ success: false, result: [] }, 403)
    }),
    error => {
      assert.match(error.message, /HTTP 403/);
      assert.equal(error.message.includes("sensitive-test-token"), false);
      return true;
    }
  );
});

test("account discovery rejects malformed API payloads", async () => {
  await assert.rejects(
    resolveCloudflareAccountId({
      apiToken: "test-token",
      fetchImpl: async () => response({ success: false, errors: [{ message: "no" }] })
    }),
    /did not return an account list/
  );
});

test("account discovery requires a non-empty token", async () => {
  await assert.rejects(
    resolveCloudflareAccountId({ accountId: "", apiToken: "" }),
    /CLOUDFLARE_API_TOKEN is required/
  );
});
