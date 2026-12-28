# V3.5 Playwright Teardown Report

**Result:** Windows Playwright test assertions pass and the revised npm test command now exits cleanly.

## Root cause

The installed Playwright 1.65.1 `webServer` cleanup on Windows synchronously invokes `taskkill /pid ... /T /F` to stop managed server processes. A direct reproduction in this managed Windows environment returned `ERROR: The user name or password is incorrect.` and status 1. Node synchronous-I/O tracing showed the test runner blocked at that `spawnSync` call after assertions had finished. The issue was therefore the Windows process-tree termination path used by the test harness, rather than a remaining application request or a live browser process.

References: [Playwright webServer configuration](https://playwright.dev/docs/test-webserver), [Node child-process behavior on Windows](https://nodejs.org/api/child_process.html).

## Fix

`npm run test:e2e` now uses `tests/e2e/run-e2e.mjs`, which owns Python, Next.js, browser proxy, and Playwright as direct child processes. The harness starts services without a shell, waits for endpoints, then sends a documented stdin stop signal to each server and awaits process close. Python closes its threaded HTTP servers; the proxy closes its HTTP server; the Next harness closes the HTTP listener and Next app. The Playwright config disables its `webServer` manager only when this wrapper sets `CRAM_E2E_EXTERNAL_SERVERS=1`.

The production Next startup and production deployment remain unchanged; the custom Next server is used only in the test harness. Cleanup has a bounded timeout and reports failure without attempting a force kill.

## Verification record

- Earlier baseline: all 14 browser journeys passed, but the Playwright CLI did not exit cleanly on Windows.
- First run with the supervisor: 14/14 passed in 22.5 seconds, npm exited 0; all three owned services logged a clean stop.
- Repeatability run: 14/14 passed in 23.0 seconds; npm exited 0 and proxy, Next, and Python services each reported clean shutdown.
- Earlier FastAPI-backed runs before the synthetic sample override: 15/15 passed in 23.8 and 22.8 seconds; all four owned services stopped cleanly; npm exited 0.
- Final synthetic-data run 1: 15/15 passed in 24.6 seconds; FastAPI, Vercel handler adapters, Next, and browser proxy all stopped cleanly; npm exited 0.
- Final synthetic-data repeat: 15/15 passed in 26.9 seconds; all four owned services stopped cleanly; npm exited 0.
- Base-commit Ubuntu GitHub Actions run: succeeded, but that workflow snapshot predates the current smoke-test and local-MLflow jobs. The release handoff records current workflow results on the exact release commit.

## Procedure

From `vercel-app/`, ensure the production build exists and Chromium is installed, then run `npm run test:e2e`. A valid result requires all assertions to pass, every owned process to report stopped, and the npm command itself to exit 0. Record the OS, Node/Playwright versions, result count, elapsed time, and shutdown lines.
