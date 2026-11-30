import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { createLocalConfig, validateResourceName, requireRemoteDatabase, LOCAL_D1_ID } from "../local.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const TEMPLATE = await readFile(path.join(ROOT, "wrangler.template.jsonc"), "utf8");

test("local Wrangler config materializes a valid local D1 binding", () => {
  const config = createLocalConfig(TEMPLATE);
  assert.equal(config.name, "flash-live-telemetry");
  assert.equal(config.d1_databases[0].binding, "DB");
  assert.equal(config.d1_databases[0].database_name, "flash-live-telemetry");
  assert.equal(config.d1_databases[0].database_id, LOCAL_D1_ID);
  assert.equal(config.d1_databases[0].migrations_dir, "migrations");
});

test("local Wrangler config accepts validated custom Worker and D1 names", () => {
  const config = createLocalConfig(TEMPLATE, {
    workerName: "flash-local",
    databaseName: "flash-local-db"
  });
  assert.equal(config.name, "flash-local");
  assert.equal(config.d1_databases[0].database_name, "flash-local-db");
});

test("resource names reject shell metacharacters and invalid Cloudflare names", () => {
  for (const value of [
    "",
    "-starts-with-dash",
    "UpperCase",
    "has space",
    "name;whoami",
    "name$(whoami)",
    "name/path",
    "x".repeat(64)
  ]) {
    assert.throws(() => validateResourceName(value), /must be 1–63/);
  }
  assert.equal(validateResourceName("flash-worker-01"), "flash-worker-01");
});

test("local config generation rejects a malformed template", () => {
  assert.throws(() => createLocalConfig("{not-json"), /valid JSON/);
  assert.throws(() => createLocalConfig("[]"), /JSON object/);
  assert.throws(() => createLocalConfig(TEMPLATE, { databaseName: "not valid" }), /D1 database name/);
});


test("remote commands reject the local placeholder database identifier", () => {
  const localConfig = createLocalConfig(TEMPLATE);
  assert.throws(() => requireRemoteDatabase(localConfig), /valid remote D1 database ID/);
});

test("remote commands accept a valid Cloudflare D1 database identifier", () => {
  const remoteConfig = createLocalConfig(TEMPLATE);
  remoteConfig.d1_databases[0].database_id = "12345678-1234-1234-1234-123456789abc";
  assert.equal(requireRemoteDatabase(remoteConfig), remoteConfig.d1_databases[0]);
});

test("remote commands reject malformed D1 identifiers", () => {
  const remoteConfig = createLocalConfig(TEMPLATE);
  for (const id of ["", "not-a-uuid", "../database", "12345678-1234-1234-1234-123456789ab"]) {
    remoteConfig.d1_databases[0].database_id = id;
    assert.throws(() => requireRemoteDatabase(remoteConfig), /valid remote D1 database ID/);
  }
});
