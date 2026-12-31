import { expect, test } from "@playwright/test";
import { mkdir } from "node:fs/promises";
import path from "node:path";

async function capture(page: import("@playwright/test").Page, name: string) {
  if (process.env.CRAM_CAPTURE_SCREENSHOTS !== "1") return;
  const dir = path.resolve(process.cwd(), "../docs/images");
  await mkdir(dir, { recursive: true });
  await page.screenshot({ path: path.join(dir, name), fullPage: true });
}

test("chat-first landing presents the composer and documented samples", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /Customer intelligence, in focus/ })).toBeVisible();
  await expect(page.getByText("Telecom churn · PR-AUC")).toBeVisible();
  await expect(page.getByRole("textbox", { name: "Ask C.R.A.M." })).toBeVisible();
  await expect(page.getByRole("button", { name: /Analyze a customer/ })).toBeVisible();
  await capture(page, "v4-illuminated-workspace.png");
  await page.getByRole("button", { name: "Explore samples" }).first().click();
  await expect(page.getByRole("dialog")).toContainText("UCI Iranian Churn");
  await expect(page.getByRole("dialog").getByRole("button")).toHaveCount(5);
});

test("sample workspace supports quality, comparisons, scoring and local explanations", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("button", { name: "Explore samples" }).first().click();
  await page.getByRole("dialog").getByRole("button", { name: /Telecom churn/ }).click();
  await expect(page.getByRole("heading", { name: "Dataset tools" })).toBeVisible();
  await page.setViewportSize({ width: 1440, height: 900 });
  await capture(page, "v4-glass-dataset.png");
  await expect(page.getByText("Sample research data", { exact: false }).first()).toBeVisible();
  await page.getByRole("button", { name: "Explore", exact: true }).click();
  await page.getByRole("button", { name: /Dataset summary/ }).click();
  await expect(page.getByText(/Profiled 100 rows/)).toBeVisible({ timeout: 60000 });
  await page.getByLabel("Segment column").selectOption("tariff_plan");
  await page.getByRole("button", { name: "Compare segments" }).click();
  await expect(page.getByText(/positive outcome rates/)).toBeVisible();
  await page.getByRole("button", { name: "Customers", exact: true }).click();
  await page.getByRole("button", { name: "Score dataset" }).click();
  await expect(page.getByLabel("Customer row")).toBeVisible({ timeout: 60000 });
  await page.getByRole("button", { name: "Explain selected row" }).click();
  await expect(page.getByText("MODEL OUTPUT", { exact: true })).toBeVisible({ timeout: 60000 });
  await page.getByText("Local feature contributions").click();
  await expect(page.getByText(/Approximate Shapley values from 16/)).toBeVisible();
});

test("individual analysis routes, edits and follows up on the same task", async ({ page }) => {
  await page.goto("/");
  const composer = page.getByRole("textbox", { name: "Ask C.R.A.M." });
  await composer.fill("Telecom customer: 3 call failures, 24 months subscription tenure, 70 call frequency, contract tariff.");
  await composer.press("Enter");
  await expect(page.getByText("Customer profile", { exact: false }).first()).toBeVisible({ timeout: 60000 });
  await expect(page.getByText("MODEL OUTPUT", { exact: true })).toBeVisible({ timeout: 60000 });
  await page.getByLabel("Call failures", { exact: false }).fill("5");
  await page.getByRole("button", { name: /Run prediction/ }).click();
  await expect(page.getByText("MODEL OUTPUT", { exact: true })).toHaveCount(2, { timeout: 60000 });
  await composer.fill("Why is this prediction different?");
  await composer.press("Enter");
  await expect(page.getByText(/largest approximate Shapley contributions/)).toBeVisible({ timeout: 60000 });
});

test("banking and retail sample tasks retain distinct outcomes", async ({ page }) => {
  for (const title of ["Deposit campaign uptake", "Retail repeat purchase", "Retail 90-day revenue"]) {
    await page.goto("/");
    await page.getByRole("button", { name: "Explore samples" }).first().click();
    await page.getByRole("dialog").getByRole("button", { name: new RegExp(title) }).click();
    await expect(page.getByRole("main").getByRole("heading", { name: title, exact: true })).toBeVisible({ timeout: 60000 });
    await page.getByRole("button", { name: "Model", exact: true }).click();
    await expect(page.getByText("MODEL INFORMATION")).toBeVisible();
  }
});

test("mobile layout keeps chat and navigation available", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await expect(page.getByRole("textbox", { name: "Ask C.R.A.M." })).toBeVisible();
  await capture(page, "v4-illuminated-mobile.png");
  await page.getByRole("button", { name: "Open navigation" }).click();
  await expect(page.getByRole("button", { name: "New conversation", exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Close navigation" }).click();
  await expect(page.getByRole("button", { name: /Compare segments/ })).toBeVisible();
});

test("CSV import requires an explicit task and supports mapped predictions", async ({ page }) => {
  await page.goto("/");
  await page.locator('input[type="file"]').setInputFiles({
    name: "retail-example.csv", mimeType: "text/csv",
    buffer: Buffer.from("recency_days,orders_180d,spend_180d,segment,repeat_purchase_next_90d\n20,3,120,Returning,1\n80,1,30,New,0\n"),
  });
  await page.getByLabel("Analytical task").selectOption("retail/repeat_purchase_90d");
  await page.getByRole("button", { name: "Load dataset" }).click();
  await expect(page.getByRole("heading", { name: "Dataset tools" })).toBeVisible();
  await page.getByRole("button", { name: "Customers", exact: true }).click();
  await page.getByRole("button", { name: "Score dataset" }).click();
  await expect(page.getByLabel("Customer row")).toBeVisible({ timeout: 60000 });
  await page.getByRole("button", { name: "Explain selected row" }).click();
  await expect(page.getByText("MODEL OUTPUT", { exact: true })).toBeVisible({ timeout: 60000 });
});
