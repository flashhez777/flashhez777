import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import path from "node:path";
import { createLocalConfig, validateResourceName, assertLocalDatabase, LOCAL_D1_ID } from "../local.mjs";

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const TEMPLATE = await readFile(path.join(ROOT, "wrangler.template.jsonc"), "utf8");
const PACKAGE = JSON.parse(await readFile(path.join(ROOT, "package.json"), "utf8"));

test("local Wrangler config materializes a local-only D1 binding", () => {
  const config = createLocalConfig(TEMPLATE);
  assert.equal(config.name, "flash-local-telemetry");
  assert.equal(config.workers_dev, false);
  assert.equal(config.triggers, undefined);
  assert.equal(config.d1_databases[0].binding, "DB");
  assert.equal(config.d1_databases[0].database_name, "flash-local-telemetry");
  assert.equal(config.d1_databases[0].database_id, LOCAL_D1_ID);
  assert.equal(assertLocalDatabase(config), config.d1_databases[0]);
});

test("local config accepts validated custom local names", () => {
  const config = createLocalConfig(TEMPLATE, {
    workerName: "flash-local",
    databaseName: "flash-local-db"
  });
  assert.equal(config.name, "flash-local");
  assert.equal(config.d1_databases[0].database_name, "flash-local-db");
});

test("resource names reject shell metacharacters and invalid identifiers", () => {
  for (const value of [
    "", "-starts-with-dash", "UpperCase", "has space", "name;whoami",
    "name$(whoami)", "name/path", "x".repeat(64)
  ]) {
    assert.throws(() => validateResourceName(value), /must be 1–63/);
  }
  assert.equal(validateResourceName("flash-local-01"), "flash-local-01");
});

test("local config generation rejects malformed templates and names", () => {
  assert.throws(() => createLocalConfig("{not-json"), /valid JSON/);
  assert.throws(() => createLocalConfig("[]"), /JSON object/);
  assert.throws(
    () => createLocalConfig(TEMPLATE, { databaseName: "not valid" }),
    /Local D1 database name/
  );
});

test("remote D1 configuration is rejected fail-closed", () => {
  const config = createLocalConfig(TEMPLATE);
  config.d1_databases[0].database_id = "12345678-1234-1234-1234-123456789abc";
  assert.throws(() => assertLocalDatabase(config), /local-only Worker development/);
});

test("package exposes no remote deploy, setup, migration, or tail commands", () => {
  for (const key of ["setup", "deploy", "migrate:remote", "db:remote:apply", "tail"]) {
    assert.equal(Object.hasOwn(PACKAGE.scripts, key), false, key + " must be absent");
  }
  assert.deepEqual(Object.keys(PACKAGE.scripts).sort(), ["build", "db:local:apply", "dev", "test"]);
});
