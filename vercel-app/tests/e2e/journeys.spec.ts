// Playwright E2E — the 13 production-release journeys for C.R.A.M.
// The browser talks to the real built Next.js app with /api/* proxied to the
// real Python endpoint handlers, so these journeys exercise the actual
// production code paths (client shell + serverless engine).

import { expect, test } from "@playwright/test";

const SAMPLE_NOTE = "Sample data";
const COMPLETE_MARK = "Start a new customer";
const LOCAL_PROFILE = {
  "Account length": 128,
  "International plan": "No",
  "Voice mail plan": "Yes",
  "Number vmail messages": 25,
  "Total day minutes": 265.1,
  "Total day calls": 110,
  "Total eve minutes": 197.4,
  "Total eve calls": 99,
  "Total night minutes": 244.7,
  "Total night calls": 91,
  "Total intl minutes": 10,
  "Total intl calls": 3,
  "Customer service calls": 1,
};

function nav(page: import("@playwright/test").Page, name: string) {
  return page.locator(".nav-button", { hasText: name });
}

async function loadSample(page: import("@playwright/test").Page) {
  await page.goto("/");
  await nav(page, "Portfolio").click();
  await page.getByRole("button", { name: /Load the built-in sample/ }).click();
  await expect(page.locator(".dataset-banner")).toContainText(SAMPLE_NOTE, { timeout: 60_000 });
}

// ---------------------------------------------------------------------------
// 1. Guided interview completes and produces a score card
// ---------------------------------------------------------------------------
test("01 chat interview gathers a profile and scores it", async ({ page }) => {
  await page.goto("/");
  const composer = page.getByPlaceholder("Describe the customer in your own words…");
  await composer.fill(
    "They have been with the provider for about 5 months, no international plan, voicemail plan yes, " +
      "200 daytime minutes, 100 daytime calls, 150 evening minutes, 80 evening calls, " +
      "150 night minutes, 80 night calls, 10 international minutes, 4 international calls, 3 customer support calls.",
  );
  await page.keyboard.press("Enter");
  // Whatever the parser could not capture is filled with disclosed typical values.
  while (!(await page.getByText(COMPLETE_MARK).isVisible().catch(() => false))) {
    const helpButton = page.getByRole("button", { name: "Need a hand?" });
    if (await helpButton.isVisible().catch(() => false)) {
      await helpButton.click();
      await page.getByRole("button", { name: "Use a typical value" }).click();
    } else {
      await composer.fill("not sure");
      await page.keyboard.press("Enter");
    }
    await expect(page.getByText(COMPLETE_MARK).or(page.locator(".help-pop")).first()).toBeVisible({ timeout: 15_000 });
  }
  await expect(page.locator(".score-card")).toBeVisible({ timeout: 30_000 });
  await expect(page.locator(".score-card")).toContainText(/Likely to churn|Less likely to churn/);
  await expect(page.locator(".score-card")).toContainText(/risk/i);
});

// ---------------------------------------------------------------------------
// 2. “Not sure” is a valid answer and the estimate discloses imputation
// ---------------------------------------------------------------------------
test("02 unknown details are marked estimated and disclosed", async ({ page }) => {
  await page.goto("/");
  const composer = page.getByPlaceholder("Describe the customer in your own words…");
  await composer.fill("They have called customer support 5 times.");
  await page.keyboard.press("Enter");
  for (let i = 0; i < 13; i++) {
    if (await page.getByText(COMPLETE_MARK).isVisible().catch(() => false)) break;
    await page.getByRole("button", { name: "Need a hand?" }).click();
    await page.getByRole("button", { name: "Use a typical value" }).click();
  }
  await expect(page.getByText(COMPLETE_MARK)).toBeVisible();
  await expect(page.locator(".score-card")).toBeVisible({ timeout: 30_000 });
  await expect(page.locator(".score-card")).toContainText(/used typical values/i);
  await expect(page.locator(".score-card")).toContainText("Estimated details:");
});

// ---------------------------------------------------------------------------
// 3. Quick form produces a prediction
// ---------------------------------------------------------------------------
test("03 quick form predicts with an unknown detail marked", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Quick form/ }).click();
  await page.locator(".unknown-check").last().click(); // mark "Customer service calls" as unknown
  await page.getByRole("button", { name: "Estimate customer risk" }).click();
  await expect(page.locator(".score-card")).toBeVisible({ timeout: 30_000 });
  await expect(page.locator(".score-card")).toContainText(/Estimated details:/);
});

// ---------------------------------------------------------------------------
// 4. SHAP explanation computes on demand
// ---------------------------------------------------------------------------
test("04 SHAP explanation loads from the engine", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: /Quick form/ }).click();
  await page.getByRole("button", { name: "Estimate customer risk" }).click();
  await expect(page.locator(".score-card")).toBeVisible({ timeout: 30_000 });
  await page.getByRole("button", { name: /Why this score\? Show the breakdown/ }).click();
  await expect(page.getByText(/How much each detail pushed the score up or down/i)).toBeVisible({ timeout: 60_000 });
});

// ---------------------------------------------------------------------------
// 5. Built-in sample dataset loads and reports headline metrics
// ---------------------------------------------------------------------------
test("05 sample dataset loads with headline metrics", async ({ page }) => {
  await loadSample(page);
  await expect(page.locator(".metric-card", { hasText: "Customers analyzed" })).toContainText("80");
  await expect(page.getByText("Risk-band distribution")).toBeVisible();
  await expect(page.getByText("Customer patterns")).toBeVisible();
});

// ---------------------------------------------------------------------------
// 6. A rejected upload never replaces the working dataset
// ---------------------------------------------------------------------------
test("06 invalid upload is rejected and the working dataset survives", async ({ page }) => {
  await loadSample(page);
  await nav(page, "Project info").click();
  const badCsv = Buffer.from("Customer ID,Wrong Column\nC-1,1\n", "utf-8");
  await page.locator("#settings input[type=file]").setInputFiles({
    name: "bad-upload.csv",
    mimeType: "text/csv",
    buffer: badCsv,
  });
  await expect(page.getByText(/missing required model input columns/i)).toBeVisible({ timeout: 30_000 });
  await expect(page.locator(".side-dataset-card")).toContainText(SAMPLE_NOTE);
});

// ---------------------------------------------------------------------------
// 7. Customer table: search, filter, and CSV export of the filtered view
// ---------------------------------------------------------------------------
test("07 customers view filters and exports the selection", async ({ page }) => {
  await loadSample(page);
  await nav(page, "Customers").click();
  await expect(page.locator(".data-table tbody tr").first()).toBeVisible();
  await expect(page.getByText(/of 80 customers shown/)).toBeVisible();

  await page.locator("#customer-search").fill("C-0666");
  await expect(page.getByText(/1 of 80 customers shown/)).toBeVisible();
  await page.locator("#customer-search").fill("");
  await page.getByRole("button", { name: "High", exact: true }).click();
  await expect(page.getByText(/filters active/)).toBeVisible();

  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("button", { name: /Export these customers/ }).click(),
  ]);
  expect(download.suggestedFilename()).toBe("churn_customer_predictions.csv");
});

// ---------------------------------------------------------------------------
// 8. Customer detail with SHAP, suggestions, and the Simulation Lab hand-off
// ---------------------------------------------------------------------------
test("08 customer detail explains and hands off to the Simulation Lab", async ({ page }) => {
  await loadSample(page);
  await nav(page, "Customers").click();
  await page.locator(".data-table tbody tr").first().click();
  await expect(page.locator(".customer-detail")).toBeVisible();
  await expect(page.locator(".customer-detail")).toContainText(/SHAP/i, { timeout: 60_000 });
  await page.getByRole("button", { name: /Use in Simulation Lab/ }).click();
  await expect(page.getByText(/Baseline · Customer/)).toBeVisible();
});

// ---------------------------------------------------------------------------
// 9. Retention strategies render rule-based suggestions
// ---------------------------------------------------------------------------
test("09 retention view shows rule groups for the sample data", async ({ page }) => {
  await loadSample(page);
  await nav(page, "Retention Strategies").click();
  await expect(page.getByText(/review suggestions/i).first()).toBeVisible({ timeout: 60_000 });
  await expect(page.locator(".retention-layout").getByText(/rule match/i)).toBeVisible();
  await expect(page.locator(".retention-layout").getByText(/not proven fixes/i)).toBeVisible();
});

// ---------------------------------------------------------------------------
// 10. Simulation Lab compares a baseline with a scenario
// ---------------------------------------------------------------------------
test("10 simulation compares baseline with a what-if scenario", async ({ page }) => {
  await loadSample(page);
  await nav(page, "Simulation Lab").click();
  await page.locator("#sim-customer").selectOption({ index: 1 });
  await expect(page.getByText(/Baseline · Customer/)).toBeVisible();
  await page.locator('[id="sim-value-Scenario A"]').fill("300");
  await page.getByRole("button", { name: "Run comparison" }).click();
  await expect(page.locator(".data-table th", { hasText: "Churn probability" })).toBeVisible({ timeout: 60_000 });
  await expect(page.locator(".data-table tbody tr").first()).toContainText("Baseline");
  await expect(page.locator(".data-table tbody tr", { hasText: "Scenario A" })).toBeVisible();
});

// ---------------------------------------------------------------------------
// 11. AI Analyst answers with computed facts (facts-only mode without a key)
// ---------------------------------------------------------------------------
test("11 AI analyst returns grounded computed facts", async ({ page }) => {
  await loadSample(page);
  await nav(page, "AI Analyst").click();
  await page.locator(".quick-chip").first().click();
  await expect(page.locator(".message").last()).toContainText(/ANSWERED · GROUNDED|COMPUTED FACTS/, { timeout: 60_000 });
  await expect(page.getByText("Computed fact").first()).toBeVisible();
  await expect(page.locator(".snapshot")).toContainText("Restricted by design");
  await expect(page.locator(".snapshot")).toContainText(/never leave this app/);
});

// ---------------------------------------------------------------------------
// 12. Model performance documents both operating points; 0.0773 is labeled
//     as an evaluated operating point, never as the production cutoff
// ---------------------------------------------------------------------------
test("12 model performance shows the V2 evaluation record", async ({ page }) => {
  await page.goto("/");
  await nav(page, "Model performance").click();
  await expect(page.getByText("Upgraded model (V2) — test results")).toBeVisible();
  await expect(page.getByText("50% cutoff (in use)")).toBeVisible();
  await expect(page.getByText("Lower cutoff (comparison)")).toBeVisible();
  await expect(page.getByText("Probability calibration")).toBeVisible();
  await expect(page.getByText(/What the model learned overall/i)).toBeVisible();
  await expect(page.locator(".page-title")).toContainText(/How the model performs/);
});

// ---------------------------------------------------------------------------
// 13. Settings: risk bands are session-adjustable; clearing resets everything
// ---------------------------------------------------------------------------
test("13 settings adjust bands and clear the session", async ({ page }) => {
  await loadSample(page);
  await nav(page, "Project info").click();
  await expect(page.locator("#settings")).toBeVisible();
  await expect(page.getByText(/facts-only mode|language-model key is configured/i)).toBeVisible();

  await page.locator("#band-medium").fill("0.2");
  await page.locator("#band-high").fill("0.6");
  await page.getByRole("button", { name: "Apply bands" }).click();
  await expect(page.locator(".side-dataset-card")).toContainText("Med ≥ 0.20");
  await expect(page.locator(".side-dataset-card")).toContainText("High ≥ 0.60");

  await page.getByRole("button", { name: "Reset to defaults" }).click();
  await expect(page.locator(".side-dataset-card")).toContainText("Med ≥ 0.08");

  await page.locator("#settings").getByRole("button", { name: /Clear session data/ }).click();
  await expect(page.locator(".side-dataset-card")).toHaveCount(0);
  await expect(page.getByText("No dataset is loaded.")).toBeVisible();
});

// 14. V3 monitoring uses the real Python handler and reports data signals.
test("14 monitoring reports data quality, drift, and labeled performance", async ({ page }) => {
  await loadSample(page);
  await nav(page, "Monitoring & quality").click();
  await expect(page.getByText("Dataset and model signals")).toBeVisible();
  await expect(page.locator(".metric-card", { hasText: "Missing inputs" })).toContainText("0", { timeout: 60_000 });
  await expect(page.getByText("Feature drift screen")).toBeVisible();
  await expect(page.getByText("Labeled performance")).toBeVisible();
  await expect(page.getByText(/rows with both churn outcomes present/)).toBeVisible();
});

// 15. Local mode traverses the Vercel handler proxy into authenticated FastAPI.
test("15 local FastAPI proxy keeps credentials server-side and checks auth/batch", async ({ page }) => {
  await page.goto("/");
  const browserApiHeaders: Record<string, string>[] = [];
  page.on("request", (request) => {
    if (request.url().endsWith("/api/score")) browserApiHeaders.push(request.headers());
  });

  const browserScore = await page.evaluate(async (profile) => {
    const response = await fetch("/api/score", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ profile }),
    });
    return { status: response.status, body: await response.json() };
  }, LOCAL_PROFILE);
  expect(browserScore.status).toBe(200);
  expect(browserScore.body.score).toBeGreaterThanOrEqual(0);
  expect(browserApiHeaders.some((headers) => "authorization" in headers)).toBe(false);

  const health = await page.evaluate(async () => {
    const response = await fetch("/api/health");
    return { status: response.status, body: await response.json() };
  });
  expect(health.status).toBe(200);
  expect(health.body.status).toBe("ready");

  const invalid = await page.evaluate(async () => {
    const response = await fetch("/api/score", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ profile: { "private-customer-marker": "synthetic-private-marker" } }),
    });
    return { status: response.status, text: await response.text() };
  });
  expect(invalid.status).toBe(422);
  expect(invalid.text).not.toContain("synthetic-private-marker");

  const base = process.env.CRAM_E2E_FASTAPI_URL!;
  const token = process.env.CRAM_API_TOKEN!;
  const anonymous = await fetch(`${base}/predict/batch`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ profiles: [LOCAL_PROFILE] }),
  });
  expect(anonymous.status).toBe(401);
  const batch = await fetch(`${base}/predict/batch`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Authorization: `Bearer ${token}` },
    body: JSON.stringify({ profiles: [LOCAL_PROFILE, { "Customer service calls": 4 }] }),
  });
  expect(batch.status).toBe(200);
  const batchBody = await batch.json();
  expect(batchBody.predictions).toHaveLength(2);
});

// 16. V4 individual-customer flow selects an industry, reviews fields, and
//     invokes the actual UCI banking model through the Python handler.
test("16 industry studio scores a reviewed banking campaign profile", async ({ page }) => {
  await page.goto("/");
  await nav(page, "Industry studio").click();
  await expect(page.getByLabel("Task")).toHaveValue("iranian_telecom_churn");
  await page.getByLabel("Industry").selectOption("banking");
  await page.getByLabel("Task").selectOption("term_deposit_adoption");
  await page.getByLabel("Customer description").fill("A customer with a recorded campaign contact history.");
  await page.getByRole("button", { name: "Extract structured profile" }).click();
  await expect(page.getByRole("spinbutton", { name: "Campaign contact day of month" })).toBeVisible();

  await page.getByLabel("Campaign contact channel").selectOption("cellular");
  await page.getByLabel("Campaign contact month").selectOption("may");
  await page.getByRole("spinbutton", { name: "Campaign contact day of month" }).fill("15");
  await page.getByRole("spinbutton", { name: "Contacts in current campaign" }).fill("2");
  await page.getByRole("spinbutton", { name: "Days since previous campaign contact" }).fill("-1");
  await page.getByRole("spinbutton", { name: "Prior campaign contacts" }).fill("0");
  await page.getByLabel("Previous campaign outcome").selectOption("unknown");

  await page.getByRole("button", { name: "Run industry analysis" }).click();
  const result = page.locator(".studio-result");
  await expect(result).toContainText("term deposit adoption", { timeout: 30_000 });
  await expect(result).toContainText("% probability");
  await expect(result).toContainText(/not a credit|not a lending/i);
  await expect(result).toContainText("Held-out test context");
});

// 17. V4 uploads a non-sensitive fixture and renders group-rate results from
//     the real bounded dataset-analysis operation.
test("17 industry studio computes mapped rates from an uploaded CSV", async ({ page }) => {
  await page.goto("/");
  await nav(page, "Industry studio").click();
  await page.getByLabel("Analysis").selectOption("dataset");
  const csv = [
    "Plan,Churn,Spend",
    "Monthly,Yes,10",
    "Monthly,Yes,20",
    "Monthly,Yes,30",
    "Annual,No,40",
    "Annual,No,50",
    "Annual,No,60",
  ].join("\n");
  await page.locator("#industry-csv").setInputFiles({
    name: "synthetic-segment-check.csv",
    mimeType: "text/csv",
    buffer: Buffer.from(csv, "utf-8"),
  });
  await expect(page.getByText("synthetic-segment-check.csv")).toBeVisible();
  await page.getByLabel("Outcome / target column").selectOption("Churn");
  await page.getByLabel("Segment / comparison column").selectOption("Plan");
  await page.getByLabel("Positive target value (optional)").fill("Yes");
  await page.getByLabel("Question").fill("Which groups have the highest churn?");
  await page.getByRole("button", { name: "Run approved analysis" }).click();

  const result = page.locator(".studio-result");
  await expect(result).toContainText("compare_target_rate_by_group", { timeout: 30_000 });
  await expect(result).toContainText("Monthly");
  await expect(result).toContainText("100.0%");
  await expect(result).toContainText("Annual");
  await expect(result).toContainText("0.0%");
  await page.getByLabel("Question").fill("What about the lowest?");
  await page.getByRole("button", { name: "Run approved analysis" }).click();
  await expect(page.locator(".studio-chat")).toContainText("follow-up to the previous question");
  await expect(page.locator(".studio-result")).toContainText("lowest positive outcome rates");
});

test("18 telecom and bank research tasks score and explain synthetic profiles", async ({ page }) => {
  await page.goto("/");
  await nav(page, "Industry studio").click();
  await page.getByLabel("Customer description").fill("Call failures 2. Subscription tenure 24 months. Call frequency 70. Tariff plan contract.");
  await page.getByRole("button", { name: "Extract structured profile" }).click();
  await page.getByRole("button", { name: "Run industry analysis" }).click();
  await expect(page.locator(".studio-result")).toContainText("iranian telecom churn", { timeout: 60_000 });
  await page.getByLabel("Follow-up or correction").fill("Why is the score high?");
  await page.getByRole("button", { name: "Ask follow-up" }).click();
  await expect(page.locator(".studio-chat")).toContainText("approximate Shapley contributions");
  await page.getByLabel("Industry").selectOption("banking");
  await expect(page.getByLabel("Task")).toHaveValue("credit_card_attrition");
  await page.getByLabel("Customer description").fill("Card category Blue. Months on book 24. Inactive months 2. Service contacts 3.");
  await page.getByRole("button", { name: "Extract structured profile" }).click();
  await page.getByRole("button", { name: "Run industry analysis" }).click();
  await expect(page.locator(".studio-result")).toContainText(/Historical (?:attrition|existing-customer) label/, { timeout: 60_000 });
  await page.getByLabel("Follow-up or correction").fill("Set inactive months to 4");
  await page.getByRole("button", { name: "Ask follow-up" }).click();
  await expect(page.locator(".studio-chat")).toContainText("recomputed the selected model");
});

test("19 retail revenue and SaaS descriptive workflows disclose their scope", async ({ page }) => {
  await page.goto("/");
  await nav(page, "Industry studio").click();
  await page.getByLabel("Industry").selectOption("retail");
  await page.getByLabel("Task").selectOption("revenue_forecast_90d");
  await page.getByLabel("Customer description").fill("Days since last purchase 30. Orders in prior 180 days 4. Spend in prior 180 days 190.");
  await page.getByRole("button", { name: "Extract structured profile" }).click();
  await page.getByRole("button", { name: "Run industry analysis" }).click();
  await expect(page.locator(".studio-result")).toContainText("90-day estimate", { timeout: 60_000 });
  await expect(page.locator(".studio-result")).toContainText("lifetime value");
  await page.getByLabel("Industry").selectOption("saas");
  await page.getByLabel("Customer description").fill("Subscription tenure 12 months and monthly recurring revenue 199.");
  await page.getByRole("button", { name: "Extract structured profile" }).click();
  await page.getByRole("button", { name: "Run industry analysis" }).click();
  await expect(page.locator(".studio-result")).toContainText("unavailable");
});
