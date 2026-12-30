// E2E support proxy: one HTTP entry point for Playwright.
// /api/<name>  -> the matching Python endpoint server port
// everything else (pages, static assets) -> the Next.js server on :3000
import http from "http";
import readline from "node:readline";

const PY_PORTS = {
  "/api/score": 8600,
  "/api/explain": 8601,
  "/api/analyze": 8602,
  "/api/recommend": 8603,
  "/api/simulate": 8604,
  "/api/analyst": 8605,
  "/api/predict": 8606,
  "/api/monitor": 8607,
  "/api/health": 8608,
  "/api/intelligence": 8609,
};
const NEXT_PORT = 3000;
const LISTEN_PORT = 3100;
const SYNTHETIC_SAMPLE = [
  "Customer ID,Account length,International plan,Voice mail plan,Number vmail messages,Total day minutes,Total day calls,Total eve minutes,Total eve calls,Total night minutes,Total night calls,Total intl minutes,Total intl calls,Customer service calls,Churn",
  ...Array.from({ length: 80 }, (_, index) => {
    const id = index === 79 ? "C-0666" : `S-${String(index + 1).padStart(4, "0")}`;
    const values = [
      id,
      1 + ((index * 17) % 243),
      index % 3 === 0 ? "Yes" : "No",
      index % 2 === 0 ? "Yes" : "No",
      (index * 7) % 51,
      20 + ((index * 17) % 330),
      30 + ((index * 11) % 120),
      20 + ((index * 13) % 350),
      20 + ((index * 7) % 120),
      20 + ((index * 19) % 380),
      20 + ((index * 5) % 120),
      1 + ((index * 3) % 20),
      1 + ((index * 5) % 20),
      index % 10,
      index % 2 === 0 ? "True" : "False",
    ];
    return values.join(",");
  }),
].join("\n");

const server = http
  .createServer((req, res) => {
    const path = (req.url || "/").split("?")[0];
    if (req.method === "GET" && path === "/sample_customers.csv") {
      res.writeHead(200, {
        "Content-Type": "text/csv; charset=utf-8",
        "Cache-Control": "no-store",
        "Content-Length": Buffer.byteLength(SYNTHETIC_SAMPLE),
      });
      res.end(SYNTHETIC_SAMPLE);
      return;
    }
    const targetPort = PY_PORTS[path] ?? NEXT_PORT;
    const headers = { ...req.headers, host: `127.0.0.1:${targetPort}` };
    const upstream = http.request(
      { host: "127.0.0.1", port: targetPort, method: req.method, path: req.url, headers },
      (upstreamRes) => {
        res.writeHead(upstreamRes.statusCode || 502, upstreamRes.headers);
        upstreamRes.pipe(res);
      },
    );
    upstream.on("error", (error) => {
      res.writeHead(502, { "Content-Type": "application/json" });
      res.end(JSON.stringify({ error: `upstream ${targetPort} unavailable: ${error.message}` }));
    });
    if (req.method === "GET" || req.method === "HEAD") upstream.end();
    else req.pipe(upstream);
  });

server.listen(LISTEN_PORT, "127.0.0.1", () => console.log(`proxy ready on 127.0.0.1:${LISTEN_PORT}`));

const control = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
control.on("line", (line) => {
  if (line.trim() !== "CRAM_E2E_STOP") return;
  server.close(() => {
    control.close();
    console.log("proxy stopped");
  });
});
