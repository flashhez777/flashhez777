#!/usr/bin/env node
import { spawnSync } from "node:child_process";
import { chmod, readFile, unlink, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const CONFIG_PATH = path.join(ROOT, "wrangler.jsonc");
const TEMPLATE_PATH = path.join(ROOT, "wrangler.template.jsonc");
export const LOCAL_D1_ID = "00000000-0000-0000-0000-000000000000";
const DEFAULT_DATABASE_NAME = "flash-live-telemetry";
const DEFAULT_WORKER_NAME = "flash-live-telemetry";

export function validateResourceName(value, label = "Resource name") {
  if (
    typeof value !== "string" ||
    value.length < 1 ||
    value.length > 63 ||
    !/^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$/.test(value)
  ) {
    throw new Error(
      label + " must be 1–63 lowercase letters, numbers, or hyphens and must start and end with a letter or number."
    );
  }
  return value;
}

export function requireRemoteDatabase(config) {
  const database = Array.isArray(config && config.d1_databases)
    ? config.d1_databases.find(item => item && item.binding === "DB")
    : null;
  const id = database && database.database_id;
  if (
    typeof id !== "string" ||
    id === LOCAL_D1_ID ||
    !/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id)
  ) {
    throw new Error(
      "A valid remote D1 database ID is required for deployment or remote migrations. Run npm run setup first."
    );
  }
  return database;
}

export function createLocalConfig(templateText, options = {}) {
  let config;
  try {
    config = JSON.parse(templateText);
  } catch (error) {
    throw new Error("wrangler.template.jsonc must contain valid JSON: " + error.message);
  }

  if (!config || typeof config !== "object" || Array.isArray(config)) {
    throw new Error("Wrangler template must be a JSON object.");
  }

  const databaseName = validateResourceName(
    options.databaseName || DEFAULT_DATABASE_NAME,
    "D1 database name"
  );
  const workerName = validateResourceName(
    options.workerName || DEFAULT_WORKER_NAME,
    "Worker name"
  );

  config.name = workerName;
  if (!Array.isArray(config.d1_databases)) {
    throw new Error("Wrangler template is missing its d1_databases array.");
  }
  const database = config.d1_databases.find(item => item && item.binding === "DB");
  if (!database) {
    throw new Error("Wrangler template is missing the DB database binding.");
  }
  database.database_name = databaseName;
  database.database_id = LOCAL_D1_ID;
  database.migrations_dir = database.migrations_dir || "migrations";
  return config;
}

async function ensureConfig() {
  let config;
  try {
    const source = await readFile(CONFIG_PATH, "utf8");
    config = JSON.parse(source);
  } catch (error) {
    if (error.code !== "ENOENT") {
      throw new Error(
        "Cannot read worker/wrangler.jsonc. Keep it valid JSON or rerun the deployment bootstrap: " +
        error.message
      );
    }
    const template = await readFile(TEMPLATE_PATH, "utf8");
    config = createLocalConfig(template, {
      databaseName: process.env.D1_DATABASE_NAME || DEFAULT_DATABASE_NAME,
      workerName: process.env.WORKER_NAME || DEFAULT_WORKER_NAME
    });
    await writeFile(CONFIG_PATH, JSON.stringify(config, null, 2) + "\n", {
      encoding: "utf8",
      mode: 0o600
    });
    try {
      await chmod(CONFIG_PATH, 0o600);
    } catch (chmodError) {
      await unlink(CONFIG_PATH).catch(() => {});
      throw new Error("Could not restrict permissions on generated Wrangler config: " + chmodError.message);
    }
    console.log("Created local-only worker/wrangler.jsonc from the committed template.");
  }

  if (!config || typeof config !== "object" || Array.isArray(config)) {
    throw new Error("worker/wrangler.jsonc must contain a JSON object.");
  }
  const database = Array.isArray(config.d1_databases)
    ? config.d1_databases.find(item => item && item.binding === "DB")
    : null;
  if (!database || typeof database.database_name !== "string" || !database.database_id) {
    throw new Error("Wrangler config must define the DB D1 binding with a name and database_id.");
  }

  const databaseName = validateResourceName(
    process.env.D1_DATABASE_NAME || database.database_name,
    "D1 database name"
  );
  if (databaseName !== database.database_name) {
    throw new Error(
      "D1_DATABASE_NAME does not match worker/wrangler.jsonc. Rerun the setup script or remove the ignored local config before changing databases."
    );
  }
  return { config, databaseName };
}

async function wranglerEntry() {
  const packageRoot = path.join(ROOT, "node_modules", "wrangler");
  const metadata = JSON.parse(await readFile(path.join(packageRoot, "package.json"), "utf8"));
  const bin = typeof metadata.bin === "string" ? metadata.bin : metadata.bin && metadata.bin.wrangler;
  if (typeof bin !== "string" || !bin) {
    throw new Error("The installed Wrangler package does not expose a CLI entry point. Run npm install in worker/ first.");
  }
  const entry = path.resolve(packageRoot, bin);
  const relative = path.relative(packageRoot, entry);
  if (relative.startsWith("..") || path.isAbsolute(relative)) {
    throw new Error("Wrangler CLI entry point resolved outside node_modules/wrangler.");
  }
  return entry;
}

async function runWrangler(args) {
  const result = spawnSync(process.execPath, [await wranglerEntry(), ...args], {
    cwd: ROOT,
    stdio: "inherit",
    windowsHide: true
  });
  if (result.error) throw result.error;
  if (result.status !== 0) {
    throw new Error("Wrangler exited with status " + String(result.status));
  }
}

function buildWorker() {
  const result = spawnSync(process.execPath, ["build.mjs"], {
    cwd: ROOT,
    stdio: "inherit",
    windowsHide: true
  });
  if (result.error) throw result.error;
  if (result.status !== 0) {
    throw new Error("FLASH Worker build failed with status " + String(result.status));
  }
}

export async function runLocalCommand(command) {
  const { databaseName } = await ensureConfig();
  const configArg = ["--config", CONFIG_PATH];

  if (command === "migrate:local") {
    await runWrangler(["d1", "migrations", "apply", databaseName, "--local", ...configArg]);
    return;
  }
  if (command === "migrate:remote") {
    const source = await readFile(CONFIG_PATH, "utf8");
    const config = JSON.parse(source);
    requireRemoteDatabase(config);
    await runWrangler(["d1", "migrations", "apply", databaseName, "--remote", ...configArg]);
    return;
  }
  if (command === "deploy") {
    const source = await readFile(CONFIG_PATH, "utf8");
    const config = JSON.parse(source);
    requireRemoteDatabase(config);
    buildWorker();
    await runWrangler(["deploy", ...configArg]);
    return;
  }
  if (command === "tail") {
    const source = await readFile(CONFIG_PATH, "utf8");
    const config = JSON.parse(source);
    requireRemoteDatabase(config);
    await runWrangler(["tail", ...configArg]);
    return;
  }
  if (command === "dev") {
    buildWorker();
    await runWrangler(["dev", "--persist-to", ".wrangler/state", ...configArg]);
    return;
  }
  throw new Error("Supported commands: dev, migrate:local, migrate:remote, deploy, tail.");
}

if (process.argv[1] && import.meta.url === pathToFileURL(path.resolve(process.argv[1])).href) {
  runLocalCommand(process.argv[2] || "")
    .catch(error => {
      console.error("FLASH local Worker command failed: " + (error && error.message ? error.message : String(error)));
      process.exitCode = 1;
    });
}
