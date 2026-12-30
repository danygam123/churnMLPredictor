import { afterEach, describe, expect, it, vi } from "vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import IndustryStudioView from "./IndustryStudioView";

const bankingFields = [
  { key: "contact", label: "Campaign contact channel", kind: "category" as const, options: ["cellular", "telephone", "unknown"] },
  { key: "month", label: "Campaign contact month", kind: "category" as const, options: ["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec", "unknown"] },
  { key: "day", label: "Campaign contact day of month", kind: "number" as const, minimum: 1, maximum: 31, unit: "day" },
  { key: "campaign", label: "Contacts in current campaign", kind: "number" as const, minimum: 1, maximum: 63 },
  { key: "pdays", label: "Days since previous campaign contact", kind: "number" as const, minimum: -1, maximum: 999 },
  { key: "previous", label: "Prior campaign contacts", kind: "number" as const, minimum: 0, maximum: 275 },
  { key: "poutcome", label: "Previous campaign outcome", kind: "category" as const, options: ["success", "failure", "other", "unknown"] },
];

const registry = { industries: [
  { id: "telecommunications", name: "Telecommunications", description: "Preserved existing telecom champion.", supported_tasks: ["customer_churn"], model_status: "preserved_existing_champion_rights_unresolved", model_id: "telecom_v2_champion", model_version: "current", dataset_name: "Existing telecom champion", target_definition: "Existing churn research", min_observed_fields: 4, warnings: ["Dataset lineage and rights remain unresolved."], fields: [] },
  { id: "banking", name: "Banking and financial services", description: "Campaign-based term-deposit adoption research.", supported_tasks: ["term_deposit_adoption"], model_status: "validated_research_model", model_id: "banking_term_deposit_adoption", model_version: "1.0.0", dataset_name: "UCI Bank Marketing", target_definition: "Term-deposit subscription in the source campaign population.", min_observed_fields: 3, warnings: ["Not a credit or lending model."], fields: bankingFields },
  { id: "retail", name: "E-commerce and retail", description: "Repeat purchase research.", supported_tasks: ["repeat_purchase_90d"], model_status: "validated_research_model", model_id: "retail_repeat_purchase_90d", model_version: "1.0.0", dataset_name: "UCI Online Retail", target_definition: "Any purchase in the next 90 days.", min_observed_fields: 3, warnings: ["Not lifetime value."], fields: [] },
  { id: "saas", name: "Software as a Service", description: "Subscription research schema.", supported_tasks: ["subscription_churn"], model_status: "unavailable_pending_dataset", model_id: null, model_version: null, dataset_name: null, target_definition: null, min_observed_fields: 3, warnings: ["A suitable rights-cleared model dataset has not passed evaluation."], fields: [
    { key: "subscription_tenure_months", label: "Subscription tenure", kind: "number", minimum: 0, maximum: 600, unit: "months" },
    { key: "plan", label: "Current subscription plan", kind: "category" },
    { key: "monthly_recurring_revenue", label: "Monthly recurring revenue", kind: "number", minimum: 0, maximum: 100000000 },
  ] },
] };

function jsonResponse(body: unknown) {
  return new Response(JSON.stringify(body), { status: 200, headers: { "Content-Type": "application/json" } });
}

afterEach(() => { cleanup(); vi.unstubAllGlobals(); });

describe("IndustryStudioView", () => {
  it("loads an industry schema, preserves review edits, and renders the model result contract", async () => {
    const user = userEvent.setup();
    const fetchMock = vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
      const request = JSON.parse(String(init?.body)) as { action: string; profile?: Record<string, { value: unknown }> };
      if (request.action === "registry") return jsonResponse(registry);
      if (request.action === "extract") return jsonResponse({
        profile: {
          contact: { value: "cellular", status: "explicit", origin: "customer_description" },
          month: { value: "may", status: "explicit", origin: "customer_description" },
          day: { value: 15, status: "explicit", origin: "customer_description" },
          campaign: { value: 2, status: "explicit", origin: "customer_description" },
          pdays: { value: -1, status: "explicit", origin: "customer_description" },
          previous: { value: 0, status: "explicit", origin: "customer_description" },
          poutcome: { value: "unknown", status: "explicit", origin: "customer_description" },
        },
        clarifying_questions: [],
      });
      return jsonResponse({
        status: "scored", task: "term_deposit_adoption", prediction: "Higher relative uptake score", probability: 0.381,
        probability_semantics: "Model probability for term-deposit adoption; not customer confidence.",
        explanation: "Computed from the registered research model.", feature_contributions: [],
        recommendations: [{ title: "Review the campaign context", basis: "Historical product uptake score.", action: "Use as a research signal only." }],
        missing_data: { fields: [], observed: 7, expected: 7, completeness: 1 },
        warnings: ["This is not a credit or lending model."], model_version: "1.0.0", dataset_version: "UCI Bank Marketing",
        evaluation_metadata: { pr_auc: 0.379858, recall: 0.181474 },
      });
    });
    vi.stubGlobal("fetch", fetchMock);

    render(<IndustryStudioView />);
    await waitFor(() => expect(screen.getByRole("option", { name: "Banking and financial services" })).toBeInTheDocument());
    await user.selectOptions(screen.getByLabelText("Industry"), "banking");
    await user.type(screen.getByLabelText("Customer description"), "A campaign customer with some recorded contact history.");
    await user.click(screen.getByRole("button", { name: "Extract structured profile" }));
    const campaign = await screen.findByLabelText("Contacts in current campaign");
    await user.clear(campaign);
    await user.type(campaign, "4");
    await user.click(screen.getByRole("button", { name: "Run industry analysis" }));

    expect(await screen.findByText("Analysis result · term deposit adoption")).toBeInTheDocument();
    expect(screen.getByText("38.1")).toBeInTheDocument();
    expect(screen.getAllByText(/not a credit or lending model/i).length).toBeGreaterThan(0);
    await waitFor(() => {
      const predictCall = fetchMock.mock.calls.find((call) => JSON.parse(String(call[1]?.body)).action === "predict");
      expect(predictCall).toBeTruthy();
      expect(JSON.parse(String(predictCall?.[1]?.body)).profile.campaign.value).toBe(4);
    });
  });

  it("discloses that SaaS scoring is unavailable when no model is registered", async () => {
    const user = userEvent.setup();
    vi.stubGlobal("fetch", vi.fn(async (_input: RequestInfo | URL, init?: RequestInit) => {
      const request = JSON.parse(String(init?.body)) as { action: string };
      if (request.action === "registry") return jsonResponse(registry);
      if (request.action === "extract") return jsonResponse({ profile: {
        subscription_tenure_months: { value: null, status: "unknown", origin: "not_supplied" },
        plan: { value: null, status: "unknown", origin: "not_supplied" },
        monthly_recurring_revenue: { value: null, status: "unknown", origin: "not_supplied" },
      }, clarifying_questions: ["What plan is used?"] });
      return jsonResponse({ status: "unavailable", task: "subscription_churn", prediction: null, probability: null, explanation: "A suitable real-world, rights-cleared dataset has not passed independent evaluation.", missing_data: { fields: [], observed: 0, expected: 10, completeness: 0 }, warnings: ["No registered SaaS model is available."], model_version: null, dataset_version: null });
    }));

    render(<IndustryStudioView />);
    await waitFor(() => expect(screen.getByRole("option", { name: "Software as a Service" })).toBeInTheDocument());
    await user.selectOptions(screen.getByLabelText("Industry"), "saas");
    await user.type(screen.getByLabelText("Customer description"), "A subscription account.");
    await user.click(screen.getByRole("button", { name: "Extract structured profile" }));
    await user.click(await screen.findByRole("button", { name: "Run industry analysis" }));

    expect(await screen.findByText("Analysis result · subscription churn")).toBeInTheDocument();
    expect(screen.queryByText(/% probability/)).not.toBeInTheDocument();
    expect(screen.getByText(/no registered saas model is available/i)).toBeInTheDocument();
  });
});
