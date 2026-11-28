// Test-only programmatic Next.js server with a stdin shutdown channel. This
// keeps production Next/Vercel configuration unchanged while allowing the
// test supervisor to close the listener and Next app without taskkill.
import http from "node:http";
import readline from "node:readline";
import next from "next";

const hostname = "127.0.0.1";
const port = 3000;
const app = next({ dev: false, hostname, port });
await app.prepare();

const server = http.createServer(app.getRequestHandler());
await new Promise((resolve, reject) => {
  server.once("error", reject);
  server.listen(port, hostname, resolve);
});
console.log(`Next test server ready on http://${hostname}:${port}`);

const control = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
let stopping;
async function stop() {
  if (stopping) return stopping;
  stopping = (async () => {
    control.close();
    await new Promise((resolve, reject) => server.close((error) => error ? reject(error) : resolve()));
    await app.close();
    console.log("Next test server stopped");
  })();
  return stopping;
}

control.on("line", (line) => {
  if (line.trim() === "CRAM_E2E_STOP") void stop().catch((error) => {
    console.error("Next test server shutdown failed:", error);
    process.exitCode = 1;
  });
});
