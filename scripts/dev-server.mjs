#!/usr/bin/env node
import { createServer } from "node:http";
import { readFile, realpath } from "node:fs/promises";
import { resolve, relative, sep, posix } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const PROJECT_ROOT = resolve(fileURLToPath(new URL("..", import.meta.url)));
const ROOT_FILES = new Set([
  "index.html", "styles.css", "script.js", "favicon.svg",
  "site.webmanifest", "robots.txt", "404.html"
]);
const EXACT_PUBLIC_FILES = new Set([
  "data/live-telemetry.json",
  "profile-3d-contrib/profile-fallen-silver.svg",
  "profile-3d-contrib/profile-languages.svg"
]);
const MIME_TYPES = new Map([
  [".css", "text/css; charset=utf-8"],
  [".html", "text/html; charset=utf-8"],
  [".js", "text/javascript; charset=utf-8"],
  [".json", "application/json; charset=utf-8"],
  [".svg", "image/svg+xml"],
  [".webmanifest", "application/manifest+json; charset=utf-8"],
  [".webp", "image/webp"],
  [".mp4", "video/mp4"],
  [".png", "image/png"],
  [".jpg", "image/jpeg"],
  [".jpeg", "image/jpeg"],
  [".ico", "image/x-icon"],
  [".txt", "text/plain; charset=utf-8"]
]);
const CONTENT_SECURITY_POLICY = [
  "default-src 'self'",
  "base-uri 'self'",
  "img-src 'self' data:",
  "script-src 'self'",
  "style-src 'self'",
  "font-src 'self'",
  "connect-src 'self'",
  "frame-src 'self'",
  "media-src 'self' data:",
  "object-src 'none'",
  "form-action 'self'",
  "frame-ancestors 'none'"
].join("; ");
const SVG_CONTENT_SECURITY_POLICY = CONTENT_SECURITY_POLICY
  .replace("frame-ancestors 'none'", "frame-ancestors 'self'")
  .replace("style-src 'self'", "style-src 'self' 'unsafe-inline'");

function isPublicSitePath(value) {
  const normalized = value.split(sep).join("/");
  if (ROOT_FILES.has(normalized) || EXACT_PUBLIC_FILES.has(normalized)) return true;
  if (!normalized.startsWith("assets/")) return false;
  return normalized.split("/").every((part) =>
    part && part !== "." && part !== ".." && !part.startsWith(".")
  );
}

function send(res, status, message) {
  const body = Buffer.from(message, "utf8");
  res.writeHead(status, {
    "Content-Type": "text/plain; charset=utf-8",
    "Content-Length": body.length,
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Content-Security-Policy": CONTENT_SECURITY_POLICY,
    "Cross-Origin-Resource-Policy": "same-origin"
  });
  res.end(body);
}

export function createSiteServer(options = {}) {
  const root = resolve(options.root || PROJECT_ROOT);

  return createServer(async (req, res) => {
    if (req.method !== "GET" && req.method !== "HEAD") {
      res.setHeader("Allow", "GET, HEAD");
      send(res, 405, "Method not allowed.");
      return;
    }

    let pathname;
    try {
      pathname = decodeURIComponent(String(req.url || "/").split("?", 1)[0]);
    } catch {
      send(res, 400, "Invalid request path.");
      return;
    }

    if (!pathname.startsWith("/") || pathname.includes("\\") || pathname.includes("\0")) {
      send(res, 400, "Invalid request path.");
      return;
    }

    const parts = pathname.split("/").filter(Boolean);
    if (parts.some((part) => part === "." || part === ".." || part.startsWith("."))) {
      send(res, 404, "Not found.");
      return;
    }

    let relativePath = posix.normalize(parts.join("/"));
    if (!relativePath || pathname.endsWith("/")) {
      relativePath = relativePath ? relativePath + "/index.html" : "index.html";
    }
    if (!isPublicSitePath(relativePath)) {
      send(res, 404, "Not found.");
      return;
    }

    try {
      const realRoot = await realpath(root);
      const realPath = await realpath(resolve(root, relativePath));
      const rel = relative(realRoot, realPath);
      if (!rel || rel === ".." || rel.startsWith(".." + sep) || rel.startsWith(sep) || !isPublicSitePath(rel)) {
        send(res, 404, "Not found.");
        return;
      }

      const body = await readFile(realPath);
      const extension = relativePath.slice(relativePath.lastIndexOf(".")).toLowerCase();
      const contentSecurityPolicy = extension === ".svg"
        ? SVG_CONTENT_SECURITY_POLICY
        : CONTENT_SECURITY_POLICY;
      res.writeHead(200, {
        "Content-Type": MIME_TYPES.get(extension) || "application/octet-stream",
        "Content-Length": body.length,
        "Cache-Control": "no-store",
        "X-Content-Type-Options": "nosniff",
        "Referrer-Policy": "strict-origin-when-cross-origin",
        "Content-Security-Policy": contentSecurityPolicy,
        "Cross-Origin-Resource-Policy": "same-origin"
      });
      res.end(req.method === "HEAD" ? undefined : body);
    } catch (error) {
      if (error && error.code === "ENOENT") {
        send(res, 404, "Not found.");
      } else {
        send(res, 500, "Unable to serve this resource.");
      }
    }
  });
}

const invokedDirectly = process.argv[1]
  && import.meta.url === pathToFileURL(resolve(process.argv[1])).href;

if (invokedDirectly) {
  const host = process.env.HOST || "127.0.0.1";
  const rawPort = process.env.PORT || "8000";
  const port = Number(rawPort);
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    process.stderr.write("PORT must be an integer between 1 and 65535.\n");
    process.exitCode = 2;
  } else {
    const server = createSiteServer();
    server.listen(port, host, () => {
      process.stdout.write("FLASH Origin System preview: http://" + host + ":" + port + "\n");
      process.stdout.write("Node.js / local flight-deck systems online. Press Ctrl+C to stop.\n");
    });
    const shutdown = () => server.close(() => process.exit(0));
    process.once("SIGINT", shutdown);
    process.once("SIGTERM", shutdown);
  }
}
