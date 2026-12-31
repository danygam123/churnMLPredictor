export type Field = { key: string; label: string; kind: "number" | "boolean" | "category"; unit?: string | null; minimum?: number | null; maximum?: number | null; options?: string[] };
export type Entry = { value: string | number | boolean | null; status: string; origin: string };
export type Profile = Record<string, Entry>;
export type Card = {
  version?: string; test_rows?: number; training_rows?: number; validation_rows?: number;
  selected_candidate?: string; test_metrics?: Record<string, unknown>;
  permutation_importance_on_test?: { feature: string; mean_pr_auc_drop?: number; mean_mae_increase?: number }[];
  dataset?: { name?: string; source_url?: string; license?: string; attribution?: string; split_method?: string };
};
export type Task = {
  id: string; label: string; model_id: string | null; model_status: string; output_kind: "probability" | "regression" | "unavailable";
  min_observed_fields: number;
  dataset_name: string | null; target_definition: string | null; warnings: string[]; fields: Field[]; model_card: Card | null;
};
export type Industry = { id: string; name: string; analysis_tasks: Task[] };
export type Registry = { industries: Industry[] };
export type Result = {
  status: string; prediction?: string | null; probability?: number | null; prediction_value?: number | null;
  result_kind?: string; explanation?: string; warnings: string[]; model_version?: string | null;
  missing_data?: { fields: string[]; observed: number; expected: number };
  local_explanation?: { method: string; base_value: number; output_value: number; unit: string; attributions: { feature: string; value: number }[]; limitations: string } | null;
  feature_contributions?: { feature: string; delta_vs_reference: number; method: string }[];
};
export type DatasetProfile = {
  rows: number; columns: { name: string; type: string; missing: number; missing_rate: number; unique_values: number }[];
  duplicate_rows: number; missing_cells: number; target_candidates: string[]; suggested_mapping: Record<string, string>; warnings: string[];
};
export type Mapping = { target: string; group: string; target_positive_value: string; attributes: Record<string, string> };
export type Dataset = { name: string; csv: string; sample: boolean; profile: DatasetProfile; mapping: Mapping; source?: string; attribution?: string };
export type Scored = { row: number; value: number; profile: Profile };
export type Chart = { type: string; label: string; bars?: { label: string; value?: number; count?: number }[]; bins?: { from: number; to: number; count: number }[] };
export type Answer = { status: string; explanation: string; facts: Record<string, unknown>; chart: Chart | null; caveats: string[] };
export type Message = { id: string; role: "user" | "assistant"; text: string; kind?: "profile" | "result" | "dataset" | "answer" | "choices" | "scores" | "model" | "data_actions"; choices?: string[]; request?: string; answer?: Answer; result?: Result };
export type Session = { id: string; title: string; taskKey: string; messages: Message[]; profile: Profile; result: Result | null; dataset: Dataset | null; scores: Scored[] };
export const keyFor = (industry: string, task: string) => `${industry}/${task}`;
export const samples = [
  { key: "telecommunications/iranian_telecom_churn", title: "Telecom churn", industry: "Telecommunications", file: "telecom.csv", target: "churn", positive: "1", source: "UCI Iranian Churn", attribution: "Iranian Churn (2020), UCI Machine Learning Repository, CC BY 4.0", url: "https://doi.org/10.24432/C5JW3Z" },
  { key: "banking/term_deposit_adoption", title: "Deposit campaign uptake", industry: "Banking and financial services", file: "banking.csv", target: "y", positive: "yes", source: "UCI Bank Marketing", attribution: "Moro, Rita & Cortez (2014), Bank Marketing, UCI, CC BY 4.0", url: "https://doi.org/10.24432/C5K306" },
  { key: "retail/repeat_purchase_90d", title: "Retail repeat purchase", industry: "E-commerce and retail", file: "retail.csv", target: "repeat_purchase_next_90d", positive: "1", source: "UCI Online Retail", attribution: "Chen (2015), Online Retail, UCI, CC BY 4.0", url: "https://doi.org/10.24432/C5BW33" },
  { key: "retail/revenue_forecast_90d", title: "Retail 90-day revenue", industry: "E-commerce and retail", file: "retail.csv", target: "revenue_next_90d_gbp", positive: "", source: "UCI Online Retail", attribution: "Chen (2015), Online Retail, UCI, CC BY 4.0", url: "https://doi.org/10.24432/C5BW33" },
];
export const prompts = [
  { icon: "person", title: "Analyze a customer", text: "Analyze the churn risk of a customer." },
  { icon: "spark", title: "Explore churn factors", text: "What factors contribute most to telecom customer churn?" },
  { icon: "rank", title: "Prioritize customers", text: "Which customers should a business prioritize?" },
  { icon: "compare", title: "Compare segments", text: "Compare customer retention across different segments." },
  { icon: "explain", title: "Explain a prediction", text: "Explain how a customer's characteristics influence their prediction." },
  { icon: "file", title: "Analyze a dataset", text: "Help me analyze my customer dataset." },
];
export function findTask(registry: Registry | null, key: string) {
  const [industryId, taskId] = key.split("/");
  const industry = registry?.industries.find(item => item.id === industryId);
  return { industry, task: industry?.analysis_tasks.find(item => item.id === taskId), industryId, taskId };
}
