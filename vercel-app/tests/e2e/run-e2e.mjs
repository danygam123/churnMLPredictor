// Start owned E2E services as direct child processes, run Playwright, then
// close each service through its stdin control channel and wait for exit.
// This deliberately avoids Playwright's Windows taskkill-based webServer stop.
import { spawn } from "node:child_process";
import { setTimeout as delay } from "node:timers/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const appDir = path.resolve(here, "../..");
const python = process.env.PYTHON ?? (process.platform === "win32"
  ? path.resolve(appDir, "..", "venv", "Scripts", "python.exe")
  : "python3");
const children = [];
const env = { ...process.env, CRAM_E2E_EXTERNAL_SERVERS: "1", PYTHONUNBUFFERED: "1" };
const localToken = "cram-local-e2e-only-token";
const fastapiEnv = {
  ...env,
  CRAM_REQUIRE_AUTH: "true",
  CRAM_API_TOKEN: localToken,
  CRAM_RATE_LIMIT_PER_MINUTE: "10000",
  CRAM_FASTAPI_UPSTREAM_URL: "http://127.0.0.1:8000",
  CRAM_FASTAPI_TOKEN: localToken,
  CRAM_FASTAPI_TIMEOUT_SECONDS: "10",
};
let testExitCode = 1;
let cleanupError;

function launch(name, command, args, childEnv = env) {
  const child = spawn(command, args, {
    cwd: appDir,
    env: childEnv,
    shell: false,
    windowsHide: true,
    stdio: ["pipe", "inherit", "inherit"],
  });
  const record = { name, child, exited: false, exitCode: null };
  child.stdin.on("error", () => {});
  child.once("error", (error) => {
    record.startError = error;
  });
  child.once("close", (code) => {
    record.exited = true;
    record.exitCode = code;
  });
  children.push(record);
  console.log(`[e2e] started ${name} pid=${child.pid ?? "pending"}`);
  return record;
}

async function waitUntilReady(record, url, timeoutMs) {
  const deadline = Date.now() + timeoutMs;
  let lastError;
  while (Date.now() < deadline) {
    if (record.startError) throw new Error(`${record.name} failed to start: ${record.startError.message}`);
    if (record.exited) throw new Error(`${record.name} exited before becoming ready (code ${record.exitCode}).`);
    try {
      const response = await fetch(url, { signal: AbortSignal.timeout(1500) });
      if (response.status < 500) return;
      lastError = new Error(`HTTP ${response.status}`);
    } catch (error) {
      lastError = error;
    }
    await delay(250);
  }
  throw new Error(`${record.name} did not become ready at ${url}: ${lastError?.message ?? "timeout"}`);
}

async function stop(record) {
  if (record.exited) return;
  const closed = new Promise((resolve) => record.child.once("close", resolve));
  record.child.stdin.write("CRAM_E2E_STOP\n");
  record.child.stdin.end();
  let timeoutId;
  const timeout = new Promise((_, reject) => {
    timeoutId = setTimeout(() => reject(new Error(`${record.name} pid=${record.child.pid} did not exit after graceful shutdown.`)), 20_000);
  });
  try {
    await Promise.race([closed, timeout]);
  } finally {
    clearTimeout(timeoutId);
  }
  console.log(`[e2e] stopped ${record.name} pid=${record.child.pid}`);
}

try {
  const fastapi = launch("local FastAPI", python, [path.join("tests", "e2e", "fastapi_server.py")], fastapiEnv);
  await waitUntilReady(fastapi, "http://127.0.0.1:8000/health", 60_000);

  const pythonServer = launch("Vercel handler proxy", python, [path.join("tests", "e2e", "pyserver.py")], fastapiEnv);
  await waitUntilReady(pythonServer, "http://127.0.0.1:8609/api/intelligence", 60_000);
  await waitUntilReady(pythonServer, "http://127.0.0.1:8609/api/intelligence", 10_000);

  const nextServer = launch("Next.js", process.execPath, [path.join("tests", "e2e", "next-server.mjs")]);
  await waitUntilReady(nextServer, "http://127.0.0.1:3000/", 240_000);

  const proxy = launch("browser proxy", process.execPath, [path.join("tests", "e2e", "proxy.mjs")]);
  await waitUntilReady(proxy, "http://127.0.0.1:3100/api/intelligence", 30_000);

  const playwright = launch("Playwright", process.execPath, [
    path.resolve(appDir, "node_modules", "playwright", "cli.js"),
    "test",
    ...process.argv.slice(2),
  ], { ...fastapiEnv, CRAM_E2E_FASTAPI_URL: "http://127.0.0.1:8000" });
  const [code] = await new Promise((resolve, reject) => {
    playwright.child.once("error", reject);
    playwright.child.once("close", (exitCode, signal) => {
      if (signal) console.error(`[e2e] Playwright closed on ${signal}`);
      resolve([exitCode ?? 1]);
    });
  });
  testExitCode = code;
} catch (error) {
  console.error(`[e2e] ${error.stack ?? error}`);
  testExitCode = 1;
} finally {
  for (const child of [...children].reverse()) {
    try {
      await stop(child);
    } catch (error) {
      cleanupError ??= error;
      console.error(`[e2e] cleanup error: ${error.message}`);
    }
  }
}

if (cleanupError) {
  console.error("[e2e] one or more owned services failed graceful shutdown; no force-kill was attempted.");
  testExitCode = 1;
}
process.exitCode = testExitCode;
