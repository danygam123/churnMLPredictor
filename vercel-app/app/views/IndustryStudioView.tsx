"use client";

import { ChangeEvent, FormEvent, useEffect, useMemo, useState } from "react";
import { postJson } from "@/lib/portfolio";

type Field = {
  key: string;
  label: string;
  kind: "number" | "boolean" | "category";
  unit?: string | null;
  minimum?: number | null;
  maximum?: number | null;
  options?: string[];
};
type Industry = {
  id: string;
  name: string;
  description: string;
  supported_tasks: string[];
  model_status: string;
  model_id: string | null;
  model_version: string | null;
  dataset_name: string | null;
  target_definition: string | null;
  min_observed_fields: number;
  warnings: string[];
  fields: Field[];
  analysis_tasks?: AnalysisTask[];
  model_card?: {
    version?: string;
    training_date_utc?: string;
    training_rows?: number;
    validation_rows?: number;
    test_rows?: number;
    selected_candidate?: string;
    output_kind?: string;
    candidate_validation_pr_auc?: Record<string, number>;
    candidate_validation_mae?: Record<string, number>;
    test_metrics?: Record<string, unknown>;
    majority_prior_baseline_test_metrics?: Record<string, unknown>;
    permutation_importance_on_test?: { feature: string; mean_pr_auc_drop?: number; mean_mae_increase?: number }[];
    artifact_sha256?: string;
    dataset?: { name?: string; original_publisher?: string; source_url?: string; doi?: string; license?: string; version?: string; target_definition?: string; file_sha256?: string };
  } | null;
};
type AnalysisTask = {
  id: string;
  label: string;
  model_status: string;
  model_id: string | null;
  model_version: string | null;
  dataset_name: string | null;
  target_definition: string | null;
  min_observed_fields: number;
  warnings: string[];
  output_kind: "probability" | "regression" | "unavailable";
  fields: Field[];
  model_card?: Industry["model_card"];
};
type Entry = { value: number | boolean | string | null; status: string; origin: string };
type Column = { name: string; type: string; missing: number; missing_rate: number; unique_values: number; possible_identifier: boolean };
type DatasetProfile = {
  rows: number;
  columns: Column[];
  duplicate_rows: number;
  missing_cells: number;
  target_candidates: string[];
  suggested_mapping: Record<string, string>;
  industry_fields: Field[];
  warnings: string[];
};
type CustomerResult = {
  status: string;
  task: string;
  prediction: string | null;
  probability: number | null;
  prediction_value?: number | null;
  result_kind?: "probability" | "regression" | "unavailable";
  probability_semantics?: string;
  explanation?: string;
  feature_contributions?: { feature: string; delta_vs_reference: number; method: string }[];
  local_explanation?: {
    method: string; base_value: number; output_value: number; unit: string;
    attributions: { feature: string; value: number }[]; limitations: string;
  } | null;
  recommendations?: { title: string; basis: string; action: string }[];
  missing_data?: { fields: string[]; observed: number; expected: number; completeness: number };
  warnings: string[];
  model_version: string | null;
  dataset_version: string | null;
  evaluation_metadata?: Record<string, unknown>;
};
type DatasetAnswer = {
  status: string;
  function?: string;
  explanation: string;
  facts: Record<string, unknown>;
  chart: null | { type: string; label: string; bars?: { label: string; value?: number; count?: number }[]; bins?: { from: number; to: number; count: number }[] };
  caveats: string[];
};
type ChatTurn = { role: "user" | "assistant"; content: string };
type FollowupResponse = { status: string; message: string; updated_profile?: Record<string, Entry>; result: CustomerResult };

const INDUSTRY_FALLBACK = [
  { id: "telecommunications", name: "Telecommunications" },
  { id: "banking", name: "Banking and financial services" },
  { id: "retail", name: "E-commerce and retail" },
  { id: "saas", name: "Software as a Service" },
];

export default function IndustryStudioView() {
  const [registry, setRegistry] = useState<Industry[]>([]);
  const [industryId, setIndustryId] = useState("telecommunications");
  const [taskId, setTaskId] = useState("");
  const [routeText, setRouteText] = useState("");
  const [routeSuggestion, setRouteSuggestion] = useState<{ message: string; candidates: { industry: string; task_id: string }[] } | null>(null);
  const [mode, setMode] = useState<"customer" | "dataset">("customer");
  const [description, setDescription] = useState("");
  const [profile, setProfile] = useState<Record<string, Entry>>({});
  const [questions, setQuestions] = useState<string[]>([]);
  const [customerResult, setCustomerResult] = useState<CustomerResult | null>(null);
  const [datasetText, setDatasetText] = useState("");
  const [datasetName, setDatasetName] = useState("");
  const [datasetProfile, setDatasetProfile] = useState<DatasetProfile | null>(null);
  const [mapping, setMapping] = useState<{ target: string; group: string; target_positive_value: string; attributes: Record<string, string> }>({ target: "", group: "", target_positive_value: "", attributes: {} });
  const [question, setQuestion] = useState("");
  const [datasetAnswer, setDatasetAnswer] = useState<DatasetAnswer | null>(null);
  const [customerTurns, setCustomerTurns] = useState<ChatTurn[]>([]);
  const [customerFollowupDraft, setCustomerFollowupDraft] = useState("");
  const [datasetTurns, setDatasetTurns] = useState<ChatTurn[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    void postJson<{ industries: Industry[] }>("/api/intelligence", { action: "registry" })
      .then((body) => { if (active) setRegistry(body.industries); })
      .catch((cause) => { if (active) setError(cause instanceof Error ? cause.message : "Industry information could not be loaded."); });
    return () => { active = false; };
  }, []);

  const selectedIndustry = registry.find((item) => item.id === industryId);
  const selectedTask = selectedIndustry?.analysis_tasks?.find((item) => item.id === taskId) ?? selectedIndustry?.analysis_tasks?.[0];
  const activeTaskId = selectedTask?.id ?? taskId;
  const fieldList = selectedTask?.fields ?? selectedIndustry?.fields ?? [];
  const columns = datasetProfile?.columns ?? [];

  useEffect(() => {
    if (!taskId && registry.length) {
      const initial = registry.find((item) => item.id === industryId)?.analysis_tasks?.[0];
      if (initial) setTaskId(initial.id);
    }
  }, [industryId, registry, taskId]);

  const resetAnalysisState = () => {
    setProfile({}); setQuestions([]); setCustomerResult(null); setDescription("");
    setDatasetText(""); setDatasetName(""); setDatasetProfile(null); setDatasetAnswer(null);
    setMapping({ target: "", group: "", target_positive_value: "", attributes: {} });
    setCustomerTurns([]); setCustomerFollowupDraft(""); setDatasetTurns([]);
  };

  const changeIndustry = (nextId: string) => {
    setIndustryId(nextId);
    setTaskId(registry.find((item) => item.id === nextId)?.analysis_tasks?.[0]?.id ?? "");
    resetAnalysisState();
    setError("");
  };

  const changeTask = (nextId: string) => {
    setTaskId(nextId);
    resetAnalysisState();
    setError("");
  };

  const findTask = async (event: FormEvent) => {
    event.preventDefault();
    if (!routeText.trim()) return;
    setBusy(true); setError("");
    try {
      const suggestion = await postJson<{ message: string; candidates: { industry: string; task_id: string }[] }>("/api/intelligence", { action: "route", description: routeText });
      setRouteSuggestion(suggestion);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The request could not be matched to a task.");
    } finally { setBusy(false); }
  };

  const applySuggestion = (industry: string, task: string) => {
    setIndustryId(industry); setTaskId(task); resetAnalysisState();
    setRouteSuggestion(null); setRouteText(""); setError("");
  };

  const extract = async (event: FormEvent) => {
    event.preventDefault(); setBusy(true); setError(""); setCustomerResult(null);
    try {
      const response = await postJson<{ profile: Record<string, Entry>; clarifying_questions: string[] }>("/api/intelligence", { action: "extract", industry: industryId, task_id: activeTaskId, description });
      setProfile(response.profile); setQuestions(response.clarifying_questions);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The profile could not be extracted.");
    } finally { setBusy(false); }
  };

  const updateEntry = (field: Field, value: Entry["value"], status = "explicit") => {
    setProfile((current) => ({ ...current, [field.key]: { value, status, origin: "user_reviewed" } }));
    setCustomerResult(null);
  };

  const runCustomerAnalysis = async () => {
    setBusy(true); setError(""); setCustomerResult(null);
    try {
      const result = await postJson<CustomerResult>("/api/intelligence", { action: "predict", industry: industryId, task_id: activeTaskId, profile });
      setCustomerResult(result);
      setCustomerTurns([]);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Customer analysis could not be completed.");
    } finally { setBusy(false); }
  };

  const askCustomerFollowup = async (event: FormEvent) => {
    event.preventDefault();
    const text = customerFollowupDraft.trim();
    if (!text) return;
    setBusy(true); setError("");
    try {
      const response = await postJson<FollowupResponse>("/api/intelligence", {
        action: "customer_followup", industry: industryId, task_id: activeTaskId,
        profile, question: text, history: customerTurns.slice(-8),
      });
      if (response.updated_profile) setProfile(response.updated_profile);
      setCustomerResult(response.result);
      setCustomerTurns((current) => [...current.slice(-6), { role: "user", content: text }, { role: "assistant", content: response.message }]);
      setCustomerFollowupDraft("");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The customer follow-up could not be answered.");
    } finally { setBusy(false); }
  };

  const uploadDataset = async (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    if (!file.name.toLowerCase().endsWith(".csv")) { setError("Choose a CSV file."); return; }
    if (file.size > 3_800_000) { setError("CSV files must be 3.8 MB or smaller."); return; }
    setBusy(true); setError(""); setDatasetAnswer(null);
    try {
      const text = await file.text();
      const summary = await postJson<DatasetProfile>("/api/intelligence", { action: "dataset_profile", industry: industryId, task_id: activeTaskId, csv: text });
      setDatasetText(text); setDatasetName(file.name); setDatasetProfile(summary);
      setDatasetTurns([]);
      setMapping({
        target: summary.target_candidates[0] ?? "",
        group: "",
        target_positive_value: "",
        attributes: summary.suggested_mapping,
      });
      setQuestion("Summarize the dataset and its data quality");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "This file could not be profiled.");
      setDatasetText(""); setDatasetName(""); setDatasetProfile(null);
    } finally { setBusy(false); }
  };

  const askDataset = async (event: FormEvent) => {
    event.preventDefault();
    if (!datasetText) return;
    setBusy(true); setError("");
    try {
      const text = question.trim();
      const response = await postJson<DatasetAnswer>("/api/intelligence", { action: "dataset_query", industry: industryId, task_id: activeTaskId, csv: datasetText, mapping, question: text, history: datasetTurns.slice(-8) });
      setDatasetAnswer(response);
      setDatasetTurns((current) => [...current.slice(-6), { role: "user", content: text }, { role: "assistant", content: response.explanation }]);
      setQuestion("");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "The dataset operation failed.");
    } finally { setBusy(false); }
  };

  const updateAttribute = (key: string, column: string) => {
    setMapping((current) => {
      const attributes = { ...current.attributes };
      if (column) attributes[key] = column;
      else delete attributes[key];
      return { ...current, attributes };
    });
    setDatasetAnswer(null);
  };

  const targetOptions = useMemo(() => columns.filter((item) => item.name !== mapping.group), [columns, mapping.group]);

  return <div className="studio-layout">
    <section className="surface panel studio-setup">
      <div className="studio-heading"><div><p className="eyebrow">UNIFIED CUSTOMER INTELLIGENCE</p><h2 className="subhead">Choose an industry and analysis</h2><p className="section-copy">Each industry keeps its own customer fields and model task.</p></div><span className="snapshot-mark">◎</span></div>
      <details className="studio-model-card"><summary>Find a task from a description</summary>
        <form onSubmit={(event) => void findTask(event)}>
          <div className="field studio-description"><label htmlFor="task-description">What would you like to analyze?</label><textarea id="task-description" rows={2} maxLength={3000} value={routeText} onChange={(event) => { setRouteText(event.target.value); setRouteSuggestion(null); }} placeholder="For example, credit card customer attrition" /></div>
          <div className="action-row"><button className="outline-button" type="submit" disabled={busy || !routeText.trim()}>Find matching tasks</button></div>
        </form>
        {routeSuggestion && <div className="studio-questions"><span>{routeSuggestion.message}</span>{routeSuggestion.candidates.map((candidate) => <button className="quick-chip" type="button" key={`${candidate.industry}-${candidate.task_id}`} onClick={() => applySuggestion(candidate.industry, candidate.task_id)}>{registry.find((item) => item.id === candidate.industry)?.analysis_tasks?.find((item) => item.id === candidate.task_id)?.label ?? candidate.task_id.replaceAll("_", " ")}</button>)}</div>}
      </details>
      <div className="studio-controls">
        <div className="field"><label htmlFor="studio-industry">Industry</label><select id="studio-industry" value={industryId} onChange={(event) => changeIndustry(event.target.value)}>
          {(registry.length ? registry : INDUSTRY_FALLBACK).map((item) => <option value={item.id} key={item.id}>{item.name}</option>)}
        </select></div>
        <div className="field"><label htmlFor="studio-mode">Analysis</label><select id="studio-mode" value={mode} onChange={(event) => { setMode(event.target.value as "customer" | "dataset"); setError(""); }}><option value="customer">Individual customer</option><option value="dataset">Uploaded dataset</option></select></div>
      </div>
      {selectedIndustry?.analysis_tasks && <div className="field"><label htmlFor="studio-task">Task</label><select id="studio-task" value={activeTaskId} onChange={(event) => changeTask(event.target.value)}>{selectedIndustry.analysis_tasks.map((task) => <option key={task.id} value={task.id}>{task.label}</option>)}</select></div>}
      {selectedIndustry && <div className="studio-model-note"><strong>{selectedTask ? selectedTask.model_status.replaceAll("_", " ") : selectedIndustry.model_status.replaceAll("_", " ")}</strong><span>{selectedIndustry.description}</span><span>{selectedTask?.target_definition ?? selectedIndustry.target_definition ?? selectedTask?.warnings[0] ?? selectedIndustry.warnings[0]}</span></div>}
      {(selectedTask?.model_card ?? selectedIndustry?.model_card) && <RegistryModelCard card={(selectedTask?.model_card ?? selectedIndustry?.model_card)!} />}
    </section>

    {mode === "customer" ? <div className="studio-columns">
      <section className="surface panel">
        <div className="section-heading">Describe a customer</div>
        <p className="section-copy">Values are parsed into the selected industry schema. You can review and edit every field before analysis.</p>
        <form onSubmit={(event) => void extract(event)}>
          <div className="field studio-description"><label htmlFor="customer-description">Customer description</label><textarea id="customer-description" rows={4} value={description} maxLength={3000} onChange={(event) => setDescription(event.target.value)} placeholder={industryId === "telecommunications" ? "They have about 120 daytime minutes a month and have called customer support 3 times." : "Describe known account, product, usage, or transaction details."} /></div>
          <div className="action-row"><button className="outline-button" type="submit" disabled={busy || !description.trim()}>{busy ? "Reading details…" : "Extract structured profile"}</button></div>
        </form>
        {questions.length > 0 && <div className="studio-questions"><strong>Clarify or add these details</strong>{questions.map((item) => <span key={item}>{item}</span>)}</div>}
        <div className="form-section">Review and edit profile</div>
        <div className="studio-fields">
          {fieldList.map((field) => {
            const entry = profile[field.key] ?? { value: null, status: "unknown", origin: "not_supplied" };
            const value = entry.value;
            return <div className="studio-field" key={field.key}>
              <div className="studio-field-title"><label htmlFor={`profile-${field.key}`}>{field.label}</label><span>{entry.status.replaceAll("_", " ")}</span></div>
              {field.kind === "boolean" ? <select id={`profile-${field.key}`} value={value === true ? "true" : value === false ? "false" : ""} onChange={(event) => updateEntry(field, event.target.value === "" ? null : event.target.value === "true")}><option value="">Unknown / not supplied</option><option value="true">Yes</option><option value="false">No</option></select>
                : field.kind === "category" && field.options?.length ? <select id={`profile-${field.key}`} value={typeof value === "string" ? value : ""} onChange={(event) => updateEntry(field, event.target.value || null)}><option value="">Unknown / not supplied</option>{field.options.map((item) => <option key={item} value={item}>{item}</option>)}</select>
                  : <input id={`profile-${field.key}`} type={field.kind === "number" ? "number" : "text"} min={field.minimum ?? undefined} max={field.maximum ?? undefined} step="any" value={value === null || value === undefined ? "" : String(value)} placeholder={field.unit || "Not supplied"} onChange={(event) => updateEntry(field, event.target.value === "" ? null : field.kind === "number" ? Number(event.target.value) : event.target.value)} />}
              {field.unit && <small>{field.unit}{field.minimum !== null && field.minimum !== undefined ? ` · allowed range ${field.minimum} to ${field.maximum}` : ""}</small>}
              {field.kind === "number" && <select aria-label={`${field.label} source status`} value={entry.status === "unknown" ? "unknown" : entry.status} onChange={(event) => { const nextStatus = event.target.value; updateEntry(field, nextStatus === "unknown" ? null : value, nextStatus); }}><option value="explicit">Provided</option><option value="approximate">Approximate</option><option value="estimated">Estimated</option><option value="unknown">Unknown</option></select>}
            </div>;
          })}
        </div>
        {fieldList.length > 0 && <div className="action-row"><button className="primary-button" type="button" onClick={() => void runCustomerAnalysis()} disabled={busy || !Object.keys(profile).length}>{busy ? "Analyzing…" : "Run industry analysis"}</button></div>}
        {error && <div className="error">{error}</div>}
        {customerResult && <>
          <CustomerResultCard result={customerResult} fields={fieldList} />
          <div className="form-section">Continue this customer analysis</div>
          <div className="studio-chat" aria-live="polite">{customerTurns.map((turn, index) => <div className={`studio-chat-turn ${turn.role}`} key={`${index}-${turn.role}`}><strong>{turn.role === "user" ? "You" : "Analyst"}</strong><span>{turn.content}</span></div>)}</div>
          <form onSubmit={(event) => void askCustomerFollowup(event)}>
            <div className="field"><label htmlFor="customer-followup">Follow-up or correction</label><input id="customer-followup" value={customerFollowupDraft} maxLength={500} onChange={(event) => setCustomerFollowupDraft(event.target.value)} placeholder="Why is this score high? or Set tenure to 12 months" /></div>
            <div className="action-row"><button className="outline-button" type="submit" disabled={busy || !customerFollowupDraft.trim()}>{busy ? "Checking…" : "Ask follow-up"}</button></div>
          </form>
        </>}
      </section>
      <aside className="surface panel">
        <div className="section-heading">How this result is produced</div>
        <div className="studio-help-list">
          <p><strong>Schema checked:</strong> each value is checked against this industry’s field type and range before scoring.</p>
          <p><strong>Missingness kept visible:</strong> unknown and approximate inputs stay marked in the result.</p>
          <p><strong>Result type:</strong> a model probability is separate from data completeness and evaluation performance.</p>
          <p><strong>Context stays temporary:</strong> this profile lives in browser memory and is sent only when you request analysis.</p>
        </div>
        {(selectedTask?.warnings ?? selectedIndustry?.warnings ?? []).map((warning) => <div className="note-card" key={warning} style={{ marginTop: 12 }}>{warning}</div>)}
      </aside>
    </div> : <div className="studio-columns">
      <section className="surface panel">
        <div className="section-heading">Upload and map a dataset</div>
        <p className="section-copy">CSV only · 3.8 MB maximum · 10,000 rows · 100 columns. Data is processed for this request and not written to an app database.</p>
        <div className="upload-box"><label htmlFor="industry-csv">Choose a CSV</label><input id="industry-csv" className="file-input" type="file" accept=".csv,text/csv" onChange={(event) => void uploadDataset(event)} /><span className="section-copy">{datasetName || "No file selected"}</span></div>
        {datasetProfile && <>
          <div className="metric-grid studio-metrics"><Metric label="Rows" value={datasetProfile.rows.toLocaleString()} /><Metric label="Columns" value={datasetProfile.columns.length.toLocaleString()} /><Metric label="Missing cells" value={datasetProfile.missing_cells.toLocaleString()} /><Metric label="Exact duplicate rows" value={datasetProfile.duplicate_rows.toLocaleString()} /></div>
          {datasetProfile.warnings.map((warning) => <div className="note-card" key={warning} style={{ marginBottom: 10 }}>{warning}</div>)}
          <div className="form-section">Map dataset fields to the industry schema</div>
          <div className="studio-mapping">
            {fieldList.map((field) => <label className="studio-map-row" key={field.key}><span>{field.label}</span><select aria-label={`Map ${field.label}`} value={mapping.attributes[field.key] ?? ""} onChange={(event) => updateAttribute(field.key, event.target.value)}><option value="">Not mapped</option>{columns.map((column) => <option key={column.name} value={column.name}>{column.name}{column.possible_identifier ? " · possible ID" : ""}</option>)}</select></label>)}
          </div>
          <div className="form-grid studio-target-grid">
            <div className="field"><label htmlFor="dataset-target">Outcome / target column</label><select id="dataset-target" value={mapping.target} onChange={(event) => { setMapping((current) => ({ ...current, target: event.target.value, target_positive_value: "" })); setDatasetAnswer(null); }}><option value="">Not mapped</option>{targetOptions.map((column) => <option key={column.name} value={column.name}>{column.name}{column.possible_identifier ? " · possible ID" : ""}</option>)}</select></div>
            <div className="field"><label htmlFor="dataset-group">Segment / comparison column</label><select id="dataset-group" value={mapping.group} onChange={(event) => { setMapping((current) => ({ ...current, group: event.target.value })); setDatasetAnswer(null); }}><option value="">Not mapped</option>{columns.filter((item) => item.name !== mapping.target).map((column) => <option key={column.name} value={column.name}>{column.name}{column.possible_identifier ? " · possible ID" : ""}</option>)}</select></div>
            <div className="field"><label htmlFor="positive-target">Positive target value (optional)</label><input id="positive-target" value={mapping.target_positive_value} onChange={(event) => { setMapping((current) => ({ ...current, target_positive_value: event.target.value })); setDatasetAnswer(null); }} placeholder="Example: Yes or Churned" /></div>
          </div>
          <div className="form-section">Ask the computed analyst</div>
          <form onSubmit={(event) => void askDataset(event)}>
            <div className="field"><label htmlFor="dataset-question">Question</label><input id="dataset-question" value={question} maxLength={500} onChange={(event) => setQuestion(event.target.value)} placeholder="Which groups have the highest churn?" /></div>
            <div className="quick-row studio-suggestions">{["Summarize the dataset and its data quality", "Which groups have the highest churn?", "Which features are most strongly associated with churn?", "Show the distribution of a column"].map((text) => <button type="button" className="quick-chip" key={text} onClick={() => setQuestion(text)}>{text}</button>)}</div>
            <div className="action-row"><button className="primary-button" type="submit" disabled={busy || !question.trim()}>{busy ? "Computing…" : "Run approved analysis"}</button></div>
          </form>
          {datasetTurns.length > 0 && <div className="studio-chat" aria-live="polite">{datasetTurns.map((turn, index) => <div className={`studio-chat-turn ${turn.role}`} key={`${index}-${turn.role}`}><strong>{turn.role === "user" ? "You" : "Analyst"}</strong><span>{turn.content}</span></div>)}</div>}
          {datasetAnswer && <DatasetAnswerCard answer={datasetAnswer} />}
          <div className="table-wrap studio-table"><table className="data-table"><thead><tr><th style={{ textAlign: "left" }}>Column</th><th>Detected type</th><th>Missing</th><th>Distinct</th><th>Review</th></tr></thead><tbody>{datasetProfile.columns.map((column) => <tr key={column.name}><td style={{ textAlign: "left" }}>{column.name}</td><td>{column.type}</td><td>{column.missing.toLocaleString()}</td><td>{column.unique_values.toLocaleString()}</td><td>{column.possible_identifier ? "Possible ID" : "—"}</td></tr>)}</tbody></table></div>
        </>}
        {error && <div className="error">{error}</div>}
      </section>
      <aside className="surface panel">
        <div className="section-heading">Safe analysis tools</div>
        <div className="studio-help-list">
          <p><strong>Actual calculations:</strong> summaries, group rates, distributions, and associations run in Python against the uploaded CSV.</p>
          <p><strong>No arbitrary code:</strong> the question router only calls the approved operations shown in the result.</p>
          <p><strong>Target labels:</strong> map the outcome and, when needed, type its positive label to avoid guessing what “churn” means.</p>
          <p><strong>Identifier review:</strong> columns with near-unique values are flagged. They are not treated as model features.</p>
          <p><strong>Session privacy:</strong> the selected CSV remains in this browser view; API requests process it in memory and do not write it to a customer database.</p>
        </div>
      </aside>
    </div>}
  </div>;
}

function CustomerResultCard({ result, fields }: { result: CustomerResult; fields: Field[] }) {
  const labels = useMemo(() => Object.fromEntries(fields.map((field) => [field.key, field.label])), [fields]);
  const evaluation = result.evaluation_metadata ?? {};
  return <section className="studio-result" aria-live="polite">
    <div className="studio-result-head"><div><div className="section-heading">Analysis result · {result.task.replaceAll("_", " ")}</div><div className="studio-result-prediction">{result.prediction ?? result.status.replaceAll("_", " ")}</div></div>{result.probability !== null ? <div className="studio-probability">{(result.probability * 100).toFixed(1)}<small>% probability</small></div> : result.result_kind === "regression" && typeof result.prediction_value === "number" ? <div className="studio-probability">£{result.prediction_value.toFixed(2)}<small>90-day estimate</small></div> : null}</div>
    {result.probability_semantics && <p className="section-copy">{result.probability_semantics}</p>}
    {result.explanation && <p className="section-copy">{result.explanation}</p>}
    {result.missing_data && <div className="studio-completeness"><strong>Data completeness</strong><span>{result.missing_data.observed} of {result.missing_data.expected} registered fields · {(result.missing_data.completeness * 100).toFixed(0)}%</span><span>{result.missing_data.fields.length ? `Missing: ${result.missing_data.fields.map((key) => labels[key] ?? key).join(", ")}` : "No registered fields missing."}</span></div>}
    {result.local_explanation && <details className="studio-model-card">
      <summary>Individual explanation · approximate Shapley contributions</summary>
      <p className="section-copy">{result.local_explanation.method}. {result.local_explanation.limitations}</p>
      <div className="studio-completeness"><strong>Reference output</strong><span>{result.result_kind === "regression" ? `£${result.local_explanation.base_value.toFixed(2)}` : `${(result.local_explanation.base_value * 100).toFixed(1)}%`}</span></div>
      <div className="bar-chart">{result.local_explanation.attributions.map((item) => <div className="bar-item" key={item.feature}><span>{labels[item.feature] ?? item.feature}</span><strong>{item.value > 0 ? "+" : ""}{result.result_kind === "regression" ? `£${item.value.toFixed(2)}` : `${(item.value * 100).toFixed(1)} pt`}</strong></div>)}</div>
    </details>}
    {result.feature_contributions && result.feature_contributions.length > 0 && <><div className="form-section">One-at-a-time model sensitivities</div><div className="bar-chart">{result.feature_contributions.map((item) => <div className="bar-item" key={item.feature}><span>{labels[item.feature] ?? item.feature}</span><div className="bar-track"><span style={{ width: `${Math.max(2, Math.min(100, Math.abs(item.delta_vs_reference) * (result.result_kind === "regression" ? 0.05 : 400)))}%` }} /></div><strong>{item.delta_vs_reference > 0 ? "+" : ""}{result.result_kind === "regression" ? `£${item.delta_vs_reference.toFixed(2)}` : `${(item.delta_vs_reference * 100).toFixed(1)} pt`}</strong></div>)}</div></>}
    {Object.keys(evaluation).length > 0 && <div className="studio-evaluation"><strong>Held-out test context</strong>{(result.result_kind === "regression" ? ["mae", "rmse", "r2", "median_baseline_mae"] : ["pr_auc", "roc_auc", "precision", "recall", "f1", "balanced_accuracy"]).filter((key) => typeof evaluation[key] === "number").map((key) => <span key={key}>{key.replaceAll("_", " ")}: {result.result_kind === "regression" && key !== "r2" ? `£${Number(evaluation[key]).toFixed(2)}` : result.result_kind === "regression" ? Number(evaluation[key]).toFixed(3) : `${(Number(evaluation[key]) * 100).toFixed(1)}%`}</span>)}<small>{result.result_kind === "regression" ? "These metrics describe held-out customers and compare prediction error with the median baseline." : "These metrics describe the source dataset's test split, not this customer's confidence."}</small></div>}
    {result.recommendations?.map((item) => <div className="note-card" key={item.title} style={{ marginTop: 12 }}><strong>{item.title}</strong><div>{item.basis}</div><div>{item.action}</div></div>)}
    {result.warnings.map((warning) => <div className="studio-warning" key={warning}>{warning}</div>)}
    <div className="studio-meta">Model: {result.model_version ?? "unavailable"} · Dataset: {result.dataset_version ?? "not validated"}</div>
  </section>;
}

function DatasetAnswerCard({ answer }: { answer: DatasetAnswer }) {
  const bars: { label: string; value?: number; count?: number }[] = answer.chart?.bars ?? answer.chart?.bins?.map((bin) => ({ label: `${bin.from.toFixed(1)}–${bin.to.toFixed(1)}`, count: bin.count })) ?? [];
  const max = Math.max(1, ...bars.map((item) => item.value ?? item.count ?? 0));
  return <section className="studio-result" aria-live="polite">
    <div className="section-heading">{answer.status === "cannot_answer" ? "Question needs a mapping or supported operation" : "Computed answer · " + (answer.function ?? "analysis")}</div>
    <p className="section-copy">{answer.explanation}</p>
    {answer.chart && bars.length > 0 && <><div className="form-section">{answer.chart.label}</div><div className="bar-chart">{bars.map((item, index) => <div className="bar-item" key={`${item.label}-${index}`}><span>{item.label}</span><div className="bar-track"><span style={{ width: `${Math.max(2, ((item.value ?? item.count ?? 0) / max) * 100)}%` }} /></div><strong>{item.value !== undefined ? `${(item.value * 100).toFixed(1)}%` : (item.count ?? 0).toLocaleString()}</strong></div>)}</div></>}
    <div className="studio-facts"><strong>Computed facts</strong><Facts value={answer.facts} /></div>
    {answer.caveats.map((caveat) => <div className="studio-warning" key={caveat}>{caveat}</div>)}
  </section>;
}

function Facts({ value, prefix = "", depth = 0 }: { value: unknown; prefix?: string; depth?: number }) {
  if (depth > 3) return null;
  const rows: [string, unknown][] = [];
  const walk = (current: unknown, name: string) => {
    if (Array.isArray(current)) {
      if (current.length > 12) rows.push([name, `${current.length} computed items`]);
      else current.forEach((item, index) => walk(item, `${name}[${index + 1}]`));
    } else if (current && typeof current === "object") {
      for (const [key, item] of Object.entries(current)) walk(item, name ? `${name} · ${key}` : key);
    } else rows.push([name, current]);
  };
  walk(value, prefix);
  return <div className="studio-fact-list">{rows.slice(0, 28).map(([name, item]) => <div key={name}><span>{name}</span><strong>{typeof item === "number" ? (Number.isInteger(item) ? item.toLocaleString() : item.toFixed(4)) : item === null ? "Unavailable" : String(item)}</strong></div>)}</div>;
}

function Metric({ label, value }: { label: string; value: string }) {
  return <div className="metric-card"><div className="metric-label">{label}</div><div className="metric-value">{value}</div></div>;
}

function RegistryModelCard({ card }: { card: NonNullable<Industry["model_card"]> }) {
  const metrics = card.test_metrics ?? {};
  const baseline = card.majority_prior_baseline_test_metrics ?? {};
  const regression = card.output_kind === "regression" || typeof metrics.mae === "number";
  return <details className="studio-model-card">
    <summary>Model card, dataset provenance, and held-out evaluation</summary>
    <div className="studio-card-grid">
      <div><span>Model version</span><strong>{card.version ?? "unavailable"}</strong></div>
      <div><span>Training / validation / test rows</span><strong>{card.training_rows ?? "—"} / {card.validation_rows ?? "—"} / {card.test_rows ?? "—"}</strong></div>
      <div><span>{regression ? "Selected on validation MAE" : "Selected on validation PR-AUC"}</span><strong>{card.selected_candidate ?? "unavailable"}</strong></div>
      <div><span>{regression ? "Test MAE" : "Test PR-AUC"}</span><strong>{regression && typeof metrics.mae === "number" ? `£${metrics.mae.toFixed(2)}` : typeof metrics.pr_auc === "number" ? `${(metrics.pr_auc * 100).toFixed(1)}%` : "unavailable"}</strong></div>
      <div><span>{regression ? "Median baseline MAE / test R²" : "Test recall / precision / F1"}</span><strong>{regression ? `${typeof metrics.median_baseline_mae === "number" ? `£${metrics.median_baseline_mae.toFixed(2)}` : "unavailable"} / ${typeof metrics.r2 === "number" ? metrics.r2.toFixed(3) : "unavailable"}` : ["recall", "precision", "f1"].map((key) => typeof metrics[key] === "number" ? `${key} ${(Number(metrics[key]) * 100).toFixed(1)}%` : "").filter(Boolean).join(" · ") || "unavailable"}</strong></div>
      {!regression && <div><span>Prior-only baseline PR-AUC</span><strong>{typeof baseline.pr_auc === "number" ? `${(baseline.pr_auc * 100).toFixed(1)}%` : "unavailable"}</strong></div>}
    </div>
    {card.dataset && <div className="studio-card-source"><strong>{card.dataset.name}</strong><span>{card.dataset.original_publisher}</span><span>License: {card.dataset.license} · {card.dataset.version}</span><span>Target: {card.dataset.target_definition}</span>{card.dataset.source_url && <a href={card.dataset.source_url} target="_blank" rel="noreferrer">Open original dataset record ↗</a>}</div>}
    {card.permutation_importance_on_test?.length ? <div className="studio-card-source"><strong>Permutation importance on held-out test data</strong><span>{card.permutation_importance_on_test.slice(0, 4).map((item) => regression ? `${item.feature} (${typeof item.mean_mae_increase === "number" ? `£${item.mean_mae_increase.toFixed(2)} MAE increase` : "no error increase"})` : `${item.feature} (${typeof item.mean_pr_auc_drop === "number" ? `${(item.mean_pr_auc_drop * 100).toFixed(2)} pt PR-AUC drop` : "no PR-AUC drop"})`).join(" · ")}</span><small>Permutation importance describes this model and dataset; it does not show cause.</small></div> : null}
    <div className="studio-meta">Artifact SHA-256: {card.artifact_sha256 ?? "unavailable"} · test metrics are separate from customer probability.</div>
  </details>;
}
