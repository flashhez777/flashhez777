import { build } from "esbuild";
import JavaScriptObfuscator from "javascript-obfuscator";
import { createHash } from "node:crypto";
import { mkdir, writeFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const OUTPUT_DIR = path.join(ROOT, "dist");
const OUTPUT_FILE = path.join(OUTPUT_DIR, "worker.js");
const seed = Number(process.env.OBFUSCATION_SEED || "20261129");

if (!Number.isSafeInteger(seed) || seed < 0) {
  throw new Error("OBFUSCATION_SEED must be a non-negative safe integer.");
}

const bundled = await build({
  entryPoints: [path.join(ROOT, "src/index.js")],
  bundle: true,
  write: false,
  platform: "browser",
  format: "esm",
  target: ["es2022"],
  conditions: ["workerd", "browser"],
  treeShaking: true,
  sourcemap: false,
  legalComments: "none",
  logLevel: "warning"
});

if (bundled.outputFiles.length !== 1) {
  throw new Error("Expected exactly one bundled Worker output.");
}

const source = bundled.outputFiles[0].text;
const result = JavaScriptObfuscator.obfuscate(source, {
  target: "browser-no-eval",
  compact: true,
  identifierNamesGenerator: "hexadecimal",
  renameGlobals: false,
  stringArray: true,
  stringArrayEncoding: ["base64"],
  stringArrayThreshold: 0.65,
  stringArrayRotate: true,
  stringArrayShuffle: true,
  stringArrayIndexShift: true,
  transformObjectKeys: false,
  unicodeEscapeSequence: false,
  controlFlowFlattening: false,
  deadCodeInjection: false,
  debugProtection: false,
  disableConsoleOutput: false,
  selfDefending: false,
  numbersToExpressions: false,
  simplify: true,
  sourceMap: false,
  seed
});

const output = result.getObfuscatedCode();
if (!output || output.length < 1000) {
  throw new Error("Obfuscator output is unexpectedly small.");
}

await mkdir(OUTPUT_DIR, { recursive: true });
await writeFile(OUTPUT_FILE, output + "\n", { encoding: "utf8", mode: 0o600 });
const hash = createHash("sha256").update(output).digest("hex");
console.log("FLASH Worker bundle: dist/worker.js");
console.log("First-party source: bundled and obfuscated");
console.log("Source maps: disabled");
console.log("Build seed: " + seed);
console.log("Bundle bytes: " + Buffer.byteLength(output, "utf8"));
console.log("SHA-256: " + hash);
