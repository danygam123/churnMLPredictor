"use client";

import { ChangeEvent, FormEvent, useEffect, useRef, useState } from "react";
import { postJson } from "@/lib/portfolio";
import { Answer, Chart, Dataset, DatasetProfile, Entry, Field, findTask, keyFor, Message, Profile, prompts, Registry, Result, samples, Scored, Session, Task } from "@/lib/workspace";
import { WorkspaceBackdrop } from "./WorkspaceBackdrop";

const paths: Record<string, string> = {
  spark: "M12 2l2.2 6.8L21 11l-6.8 2.2L12 20l-2.2-6.8L3 11l6.8-2.2L12 2z",
  person: "M16 8a4 4 0 1 1-8 0 4 4 0 0 1 8 0z M4 21c0-5 3-8 8-8s8 3 8 8",
  rank: "M4 19h4V12H4z M10 19h4V8h-4z M16 19h4V4h-4z",
  compare: "M4 8h15m-4-4 4 4-4 4 M20 16H5m4-4-4 4 4 4",
  explain: "M4 5h16v11H9l-5 4V5z M8 9h8 M8 12h5",
  file: "M6 3h8l5 5v13H6z M14 3v6h5 M9 13h7 M9 17h7",
  plus: "M12 4v16 M4 12h16",
  chat: "M4 4h16v12H9l-5 4z",
  grid: "M4 4h7v7H4z M14 4h6v7h-6z M4 14h7v6H4z M14 14h6v6h-6z",
  upload: "M12 16V4m-5 5 5-5 5 5 M4 16v4h16v-4",
  send: "M12 20V4m-6 6 6-6 6 6",
  menu: "M4 6h16 M4 12h16 M4 18h16",
  close: "M5 5l14 14 M19 5 5 19",
  sliders: "M4 7h16 M4 17h16 M8 4v6 M16 14v6",
  chart: "M4 20h16 M6 16l4-5 4 3 6-9",
};
function Icon({ name, size = 20 }: { name: string; size?: number }) {
  return <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={paths[name] || paths.spark} /></svg>;
}
function Mark() {
  return <svg className="cr-mark" viewBox="0 0 40 40" aria-hidden="true"><rect width="40" height="40" rx="12" fill="#55e2b5"/><path d="M9 24l7-8 6 5 9-12M9 30h22" fill="none" stroke="#123c32" strokeWidth="3.2" strokeLinecap="round" strokeLinejoin="round"/><circle cx="30" cy="10" r="2.5" fill="#123c32"/></svg>;
}
const uid = () => Math.random().toString(36).slice(2) + Date.now().toString(36);
const message = (role: Message["role"], text: string, extra: Partial<Message> = {}): Message => ({ id: uid(), role, text, ...extra });
const fresh = (): Session => ({ id: uid(), title: "New conversation", taskKey: "", messages: [], profile: {}, result: null, dataset: null, scores: [] });
const splitKey = (key: string) => { const [industry, task_id] = key.split("/"); return { industry, task_id }; };
const label = (task: Task | undefined, key: string) => task?.fields.find(f => f.key === key)?.label || key.replaceAll("_", " ");
const format = (value: number, kind: string) => kind === "regression" ? "£" + value.toLocaleString(undefined, { maximumFractionDigits: 2 }) : (value * 100).toFixed(1) + "%";

function WorkspaceHero({ registry }: { registry: Registry | null }) {
  const featured = findTask(registry, "telecommunications/iranian_telecom_churn").task;
  const metric = featured?.model_card?.test_metrics?.pr_auc;
  const validMetric = typeof metric === "number" && Number.isFinite(metric);
  return <section className="cr-hero" aria-labelledby="workspace-title">
    <WorkspaceBackdrop/>
    <div className="cr-hero-inner">
      <div className="cr-hero-copy">
        <div className="cr-eyebrow"><span/> ANALYST WORKSPACE</div>
        <h1 id="workspace-title">Customer intelligence,<br className="cr-break"/> in focus.</h1>
        <p>Explore customer behavior, predictions, and the factors behind them.</p>
      </div>
      {validMetric && <div className="cr-hero-metric">
        <div className="cr-metric-label"><span className="cr-live-dot"/> FEATURED BENCHMARK</div>
        <strong>{metric.toFixed(3)}</strong>
        <span>Telecom churn · PR-AUC</span>
        <div className="cr-metric-track" aria-hidden="true"><i style={{ width: Math.min(100, Math.max(0, metric * 100)) + "%" }}/></div>
        <small>Held-out research result</small>
      </div>}
    </div>
  </section>;
}

function ProfileEditor({ task, profile, onChange, onScore, busy }: { task: Task; profile: Profile; onChange: (p: Profile) => void; onScore: () => void; busy: boolean }) {
  const [expanded, setExpanded] = useState(true);
  const change = (field: Field, value: Entry["value"]) => onChange({ ...profile, [field.key]: { value, status: value === null ? "unknown" : "explicit", origin: "user_reviewed" } });
  const missing = task.fields.filter(f => profile[f.key]?.value == null).length;
  return <section className="cr-card">
    <button className="cr-card-toggle" onClick={() => setExpanded(!expanded)} aria-expanded={expanded}><span><Icon name="sliders" /> Customer profile</span><small>{task.fields.length - missing}/{task.fields.length} provided {expanded ? "−" : "+"}</small></button>
    {expanded && <><p className="cr-muted">Review extracted details. Unknown values stay marked as missing.</p>
      <div className="cr-fields">{task.fields.map(field => {
        const value = profile[field.key]?.value;
        return <label className="cr-field" key={field.key}><span>{field.label}</span>
          {field.kind === "boolean" || (field.kind === "category" && !!field.options?.length)
            ? <select value={value == null ? "" : String(value)} onChange={e => change(field, e.target.value === "" ? null : field.kind === "boolean" ? e.target.value === "true" : e.target.value)}>
              <option value="">Unknown</option>{(field.kind === "boolean" ? ["true", "false"] : field.options || []).map(v => <option key={v} value={v}>{v === "true" ? "Yes" : v === "false" ? "No" : v}</option>)}
            </select>
            : <input type={field.kind === "number" ? "number" : "text"} min={field.minimum ?? undefined} max={field.maximum ?? undefined} step="any" value={value == null ? "" : String(value)} placeholder="Unknown" onChange={e => change(field, e.target.value === "" ? null : field.kind === "number" ? Number(e.target.value) : e.target.value)} />}
          <small>{field.unit || (profile[field.key]?.status === "approximate" ? "Approximate" : " ")}</small>
        </label>;
      })}</div>
      <button className="cr-primary" disabled={busy || !task.model_id} onClick={onScore}>Run prediction <Icon name="send" size={16}/></button>
    </>}
  </section>;
}
function ResultCard({ result, task }: { result: Result; task?: Task }) {
  const local = result.local_explanation;
  const value = result.result_kind === "regression" ? result.prediction_value : result.probability;
  const scale = result.result_kind === "regression" ? 1 : 100;
  const max = Math.max(0.0001, ...(local?.attributions.map(a => Math.abs(a.value)) || []));
  return <section className="cr-card cr-result">
    {result.status === "scored" && value != null && <div className="cr-result-lead">
      <span>MODEL OUTPUT</span><strong>{format(value, result.result_kind || "")}</strong>
    </div>}
    <div className="cr-card-heading"><span className="cr-icon-box"><Icon name="chart"/></span><div><h3>{task?.label || "Customer prediction"}</h3></div></div>
    {result.status === "scored" && value != null ? <>
      <p className="cr-muted">{result.prediction} · {result.missing_data?.observed}/{result.missing_data?.expected} fields provided</p>
      {local && <details className="cr-details"><summary>Local feature contributions</summary>
        <p className="cr-muted">Fixed reference {format(local.base_value, result.result_kind || "")}. Approximate Shapley values from 16 feature orders.</p>
        {local.attributions.map(a => <div className="cr-bar-row" key={a.feature}><span>{label(task, a.feature)}</span><i><b className={a.value < 0 ? "negative" : ""} style={{ width: Math.max(2, Math.abs(a.value) / max * 100) + "%" }}/></i><strong>{a.value > 0 ? "+" : ""}{(a.value * scale).toFixed(1)}{scale === 100 ? " pt" : " £"}</strong></div>)}
        <p className="cr-muted">{local.limitations}</p>
      </details>}
      {!!result.feature_contributions?.length && <details className="cr-details"><summary>One-at-a-time sensitivities</summary>
        <p className="cr-muted">Each value compares one changed feature with the fixed reference. These values do not add up to the prediction.</p>
        {result.feature_contributions.map(a => <p className="cr-muted" key={a.feature}>{label(task, a.feature)} · {a.delta_vs_reference > 0 ? "+" : ""}{(a.delta_vs_reference * scale).toFixed(2)}{scale === 100 ? " pt" : " £"}</p>)}
      </details>}
      <details className="cr-details"><summary>Model limitations</summary>{result.warnings.map((w, i) => <p className="cr-muted" key={i}>{w}</p>)}</details>
    </> : <p>{result.explanation || "More valid customer details are needed before scoring."}</p>}
  </section>;
}
function ChartCard({ chart }: { chart: Chart | null }) {
  if (!chart) return null;
  const bars = chart.bars || chart.bins?.map(b => ({ label: b.from + "–" + b.to, value: b.count })) || [];
  if (!bars.length) return null;
  const max = Math.max(1e-9, ...bars.map(b => Math.abs(b.value || 0)));
  return <div className="cr-card"><h3>{chart.label}</h3>{bars.slice(0, 20).map((b, i) => <div className="cr-bar-row" key={i}><span>{b.label}</span><i><b style={{ width: Math.abs(b.value || 0) / max * 100 + "%" }}/></i><strong>{Number((b.value || 0).toFixed(3)).toLocaleString()}</strong></div>)}</div>;
}
function predictionDistribution(rows: Scored[], regression: boolean): Chart {
  const max = regression ? Math.max(1, ...rows.map(r => r.value)) : 1;
  const counts = Array.from({ length: 10 }, () => 0);
  rows.forEach(r => { const index = Math.min(9, Math.max(0, Math.floor(r.value / max * 10))); counts[index]++; });
  return { type: "histogram", label: regression ? "Forecast distribution · customers per GBP band" : "Prediction distribution · customers per probability band",
    bars: counts.map((count, i) => ({ label: regression
      ? "£" + Math.round(i * max / 10).toLocaleString() + "–" + Math.round((i + 1) * max / 10).toLocaleString()
      : Math.round(i * 10) + "–" + Math.round((i + 1) * 10) + "%", value: count })) };
}
function ModelCard({ task }: { task: Task }) {
  const card = task.model_card;
  if (!card) return <section className="cr-card"><h3>Historical model information</h3><p>{task.warnings.join(" ")}</p></section>;
  const importance = card.permutation_importance_on_test || [];
  const values = importance.slice(0, 8).map(i => ({ label: label(task, i.feature), value: i.mean_pr_auc_drop ?? i.mean_mae_increase ?? 0 }));
  const max = Math.max(1e-9, ...values.map(i => Math.abs(i.value)));
  const metrics = card.test_metrics || {};
  const performance = task.output_kind === "regression"
    ? [{ label: "Model MAE (GBP)", value: Number(metrics.mae) }, { label: "Baseline MAE (GBP)", value: Number(metrics.median_baseline_mae) }]
    : [{ label: "PR-AUC", value: Number(metrics.pr_auc) }, { label: "ROC-AUC", value: Number(metrics.roc_auc) }, { label: "Positive rate", value: Number(metrics.positive_rate) }];
  return <section className="cr-card"><div className="cr-card-heading"><span className="cr-icon-box"><Icon name="rank"/></span><div><small>MODEL INFORMATION</small><h3>{task.label}</h3></div></div>
    <p>{task.target_definition}</p><p className="cr-muted">{card.dataset?.attribution || task.dataset_name} · {card.test_rows?.toLocaleString()} test rows</p>
    {performance.every(p => Number.isFinite(p.value)) && <ChartCard chart={{ type: "performance", label: "Held-out model performance", bars: performance }}/>}
    {!!values.length && <><h4>Global permutation importance</h4><p className="cr-muted">Change in held-out {task.output_kind === "regression" ? "mean absolute error" : "PR-AUC"} when a feature is shuffled. This describes model behavior.</p>
      {values.map(v => <div className="cr-bar-row" key={v.label}><span>{v.label}</span><i><b style={{ width: Math.abs(v.value) / max * 100 + "%" }}/></i><strong>{v.value.toFixed(3)}</strong></div>)}</>}
    <details className="cr-details"><summary>Evaluation metrics and limitations</summary>
      {Object.entries(card.test_metrics || {}).filter(([,v]) => typeof v === "number").map(([k,v]) => <p key={k}>{k.replaceAll("_", " ")} · {Number(v).toFixed(3)}</p>)}
      {task.warnings.map((w,i) => <p className="cr-muted" key={i}>{w}</p>)}
    </details>
  </section>;
}

export default function AnalystWorkspace() {
  const [registry, setRegistry] = useState<Registry | null>(null);
  const [sessions, setSessions] = useState<Session[]>(() => [fresh()]);
  const [active, setActive] = useState(() => sessions[0].id);
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [modal, setModal] = useState<"samples" | "import" | null>(null);
  const [importKey, setImportKey] = useState(samples[0].key);
  const [pendingFile, setPendingFile] = useState<File | null>(null);
  const [panel, setPanel] = useState<"overview" | "mapping" | "explore" | "customers" | "model" | null>(null);
  const [mobileNav, setMobileNav] = useState(false);
  const [selectedRow, setSelectedRow] = useState(1);
  const [exploreColumn, setExploreColumn] = useState("");
  const [lastRequest, setLastRequest] = useState("");
  const bottom = useRef<HTMLDivElement>(null);
  const composer = useRef<HTMLTextAreaElement>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const dialogRef = useRef<HTMLElement>(null);
  const session = sessions.find(s => s.id === active) || sessions[0];
  const { task, industry } = findTask(registry, session.taskKey);
  const allTasks = (registry?.industries || []).flatMap(i => i.analysis_tasks.filter(t => t.model_id).map(t => ({ key: keyFor(i.id, t.id), task: t, industry: i.name })));
  const update = (id: string, fn: (s: Session) => Session) => setSessions(old => old.map(s => s.id === id ? fn(s) : s));
  const add = (id: string, m: Message) => update(id, s => ({ ...s, messages: [...s.messages, m] }));
  useEffect(() => { void postJson<Registry>("/api/intelligence", { action: "registry" }).then(setRegistry).catch(() => setError("Could not load the model catalog. Refresh to retry.")); }, []);
  useEffect(() => { if (session.messages.length) bottom.current?.scrollIntoView({ behavior: "smooth", block: "end" }); }, [session.messages.length, busy, session.id]);
  useEffect(() => { const close = (e: KeyboardEvent) => { if (e.key === "Escape") { setModal(null); setMobileNav(false); setPanel(null); } }; window.addEventListener("keydown", close); return () => window.removeEventListener("keydown", close); }, []);
  useEffect(() => {
    if (!modal) return;
    const previous = document.activeElement as HTMLElement | null;
    const root = dialogRef.current;
    const focusable = () => Array.from(root?.querySelectorAll<HTMLElement>("button:not(:disabled), select, input, textarea, a[href]") || []);
    focusable()[0]?.focus();
    const trap = (event: KeyboardEvent) => {
      if (event.key !== "Tab") return;
      const nodes = focusable();
      if (!nodes.length) return;
      if (event.shiftKey && document.activeElement === nodes[0]) { event.preventDefault(); nodes[nodes.length - 1].focus(); }
      else if (!event.shiftKey && document.activeElement === nodes[nodes.length - 1]) { event.preventDefault(); nodes[0].focus(); }
    };
    document.addEventListener("keydown", trap);
    return () => { document.removeEventListener("keydown", trap); previous?.focus(); };
  }, [modal]);
  const newSession = () => { const s = fresh(); setSessions(old => [s, ...old]); setActive(s.id); setDraft(""); setError(""); setPanel(null); setMobileNav(false); };
  const chooseSession = (id: string) => { setActive(id); setDraft(""); setError(""); setPanel(null); setMobileNav(false); };
  const history = (s: Session) => s.messages.filter(m => m.kind !== "choices").slice(-8).map(m => ({ role: m.role, content: m.text.slice(0, 500) }));
  const run = async (action: string, key: string, body: object = {}) => postJson<unknown>("/api/intelligence", { action, ...splitKey(key), ...body });
  const score = async (id: string, key: string, profile: Profile) => {
    const result = await run("predict", key, { profile }) as Result;
    update(id, s => ({ ...s, result, profile, messages: [...s.messages, message("assistant", result.status === "scored" ? "Here is the model-backed prediction for the reviewed profile." : result.explanation || "Please review the profile.", { kind: "result", result })] }));
  };
  const loadData = async (key: string, csv: string, name: string, sample?: typeof samples[number]) => {
    const id = session.id;
    const profile = await run("dataset_profile", key, { csv }) as DatasetProfile;
    const mapping = { target: sample?.target || profile.target_candidates[0] || "", group: "", target_positive_value: sample?.positive || "", attributes: profile.suggested_mapping };
    const dataset: Dataset = { name, csv, sample: !!sample, profile, mapping, source: sample?.source, attribution: sample?.attribution };
    const intro = message("assistant", sample ? "Sample research data loaded. You can ask about the dataset or open the analytical tools." : "Your CSV is ready. Review the column mapping before running predictions.", { kind: "dataset" });
    if (session.messages.length) {
      const next = { ...fresh(), taskKey: key, title: name, dataset, messages: [intro] };
      setSessions(old => [next, ...old]); setActive(next.id);
    } else update(id, s => ({ ...s, taskKey: key, title: name, dataset, profile: {}, result: null, scores: [], messages: [intro] }));
    setModal(null); setPendingFile(null); setPanel("overview");
  };
  const selectSample = async (sample: typeof samples[number]) => {
    setBusy(true); setError("");
    try { const response = await fetch("/samples/" + sample.file); if (!response.ok) throw new Error("Sample could not be loaded."); await loadData(sample.key, await response.text(), sample.title, sample); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not load sample."); }
    finally { setBusy(false); }
  };
  const importData = async () => {
    if (!pendingFile || !importKey) return;
    setBusy(true); setError("");
    try { await loadData(importKey, await pendingFile.text(), pendingFile.name); }
    catch (e) { setError(e instanceof Error ? e.message : "Could not read the CSV."); }
    finally { setBusy(false); }
  };
  const fileChosen = (e: ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0]; e.target.value = "";
    if (!f) return;
    if (!f.name.toLowerCase().endsWith(".csv") || f.size > 3800000) { setError("Choose a CSV file of 3.8 MB or smaller."); return; }
    setPendingFile(f); setImportKey(session.taskKey || samples[0].key); setError(""); setModal("import");
  };
  const datasetScores = async (s: Session) => {
    if (!s.dataset) return;
    const response = await run("dataset_predict", s.taskKey, { csv: s.dataset.csv, mapping: s.dataset.mapping }) as { rows: Scored[]; note: string; skipped: number };
    update(s.id, old => ({ ...old, scores: response.rows, messages: [...old.messages, message("assistant", "Scored " + response.rows.length + " compatible rows. " + response.skipped + " skipped. " + response.note, { kind: "scores" })] }));
    setSelectedRow(response.rows[0]?.row || 1); setPanel("customers");
  };
  const execute = async (text: string, chosenKey?: string, append = true) => {
    if (!text.trim() || busy) return;
    if (!registry) { setError("The model catalog is still loading. Please try again."); return; }
    const id = session.id; const s = session; let key = chosenKey || s.taskKey;
    if (append) update(id, old => ({ ...old, title: old.messages.length ? old.title : text.slice(0, 42), messages: [...old.messages, message("user", text)] }));
    setDraft(""); setError(""); setBusy(true); setLastRequest(text);
    try {
      if (!s.dataset && /help me analy[sz]e.*dataset|compare.*segments|which customers.*prioritiz/.test(text.toLowerCase())) {
        add(id, message("assistant", "Load a research sample or import a CSV to explore customer segments and rank compatible predictions.", { kind: "data_actions" }));
        return;
      }
      if (!key) {
        const route = await postJson<{ candidates: { industry: string; task_id: string }[]; message: string }>("/api/intelligence", { action: "route", description: text });
        const matched = route.candidates.map(c => keyFor(c.industry, c.task_id));
        const choices = matched.filter(k => !!findTask(registry, k).task?.model_id);
        if (matched.length && !choices.length) {
          add(id, message("assistant", findTask(registry, matched[0]).task?.warnings.join(" ") || "This historical task is unavailable."));
          return;
        }
        if (choices.length === 1) key = choices[0];
        else {
          add(id, message("assistant", choices.length ? "Which outcome should I analyze?" : "Choose a research task or load a sample to get started.", { kind: "choices", choices: choices.length ? choices : allTasks.map(t => t.key), request: text }));
          return;
        }
      }
      const current = findTask(registry, key).task;
      if (!current?.model_id) { add(id, message("assistant", "This historical task is unavailable for prediction.")); return; }
      update(id, old => ({ ...old, taskKey: key }));
      const lower = text.toLowerCase();
      if (s.dataset && /highest.*(?:risk|predict)|priorit|rank.*customer|customer.*predict|prediction distribution/.test(lower)) { await datasetScores(s); return; }
      if (s.dataset && /(?:explain|prediction).*customer\s*#?\s*\d+/.test(lower)) {
        const row = Number(lower.match(/customer\s*#?\s*(\d+)/)?.[1]);
        let rows = s.scores;
        if (!rows.length) { const r = await run("dataset_predict", key, { csv: s.dataset.csv, mapping: s.dataset.mapping }) as { rows: Scored[] }; rows = r.rows; update(id, old => ({ ...old, scores: rows })); }
        const found = rows.find(r => r.row === row);
        if (!found) throw new Error("That row has no compatible prediction. Choose a scored row in Customer predictions.");
        update(id, old => ({ ...old, profile: found.profile })); await score(id, key, found.profile); return;
      }
      if (s.dataset && /summary|summari|quality|missing|segment|group|compare|distribution|correlat|associat|percentage|what percent|churn rate|outcome rate|pattern/.test(lower)) {
        const answer = await run("dataset_query", key, { csv: s.dataset.csv, mapping: s.dataset.mapping, question: text, history: history(s) }) as Answer;
        add(id, message("assistant", answer.explanation, { kind: "answer", answer })); return;
      }
      if (/strongest|most.*(?:factor|predictor)|factors.*(?:most|churn)|feature importance|model performance|model information/.test(lower) && !/this customer|their prediction/.test(lower)) {
        add(id, message("assistant", "Here are the held-out model results and global feature importance for the selected task.", { kind: "model" })); return;
      }
      if (s.profile && Object.values(s.profile).some(v => v.value != null) && !chosenKey) {
        const response = await run("customer_followup", key, { profile: s.profile, question: text, history: history(s) }) as { message: string; updated_profile?: Profile; result: Result; status: string };
        update(id, old => ({ ...old, profile: response.updated_profile || old.profile, result: response.result, messages: [...old.messages, message("assistant", response.message, response.status === "scenario_updated" ? { kind: "result", result: response.result } : {})] }));
        return;
      }
      const extracted = await run("extract", key, { description: text }) as { profile: Profile; clarifying_questions: string[] };
      const hasValues = Object.values(extracted.profile).some(v => v.value != null || v.status === "contradictory" || v.status === "invalid");
      if (!hasValues) {
        add(id, message("assistant", "For " + current.label + ", describe the customer’s known attributes or open the profile to enter them."));
        update(id, old => ({ ...old, profile: extracted.profile, messages: [...old.messages, message("assistant", "You can enter and review the fields here.", { kind: "profile" })] }));
        return;
      }
      update(id, old => ({ ...old, profile: extracted.profile, messages: [...old.messages, message("assistant", "I extracted the following details. Review any missing or approximate fields." + (extracted.clarifying_questions.length ? " You can add details such as " + extracted.clarifying_questions.join(" ") : ""), { kind: "profile" })] }));
      await score(id, key, extracted.profile);
    } catch (e) { setError(e instanceof Error ? e.message : "The analysis could not be completed."); }
    finally { setBusy(false); }
  };
  const selectChoice = (key: string, request?: string) => {
    update(session.id, s => ({ ...s, taskKey: key, profile: {}, result: null, dataset: null, scores: [] }));
    if (request) void execute(request, key, false);
  };
  const scoreEdited = async () => {
    setBusy(true); setError("");
    try { await score(session.id, session.taskKey, session.profile); }
    catch (e) { setError(e instanceof Error ? e.message : "Prediction failed."); }
    finally { setBusy(false); }
  };
  const editMapping = (mapping: Dataset["mapping"]) => update(session.id, s => ({ ...s, dataset: s.dataset ? { ...s.dataset, mapping } : null, scores: [] }));
  const inspectRow = (row: Scored) => {
    setBusy(true); setError("");
    update(session.id, s => ({ ...s, profile: row.profile, messages: [...s.messages, message("assistant", "Inspecting dataset row " + row.row + ".", { kind: "profile" })] }));
    void score(session.id, session.taskKey, row.profile).catch(e => setError(e instanceof Error ? e.message : "Prediction failed.")).finally(() => { setBusy(false); setPanel(null); });
  };
  const openSamples = () => { setModal("samples"); setError(""); setMobileNav(false); };
  const compatibleMapping = !!session.dataset && !!task?.model_id && Object.keys(session.dataset.mapping.attributes).length >= task.min_observed_fields;
  const panelButtons: ("overview" | "mapping" | "explore" | "customers" | "model")[] = session.dataset
    ? ["overview", "mapping", "explore", ...(compatibleMapping ? ["customers"] as const : []), ...(task?.model_id ? ["model"] as const : [])] : [];
  const landing = !session.messages.length;
  const composerBox = (
    <div className={"cr-composer-wrap " + (landing ? "landing-composer" : "")}>
            {error && <div className="cr-error" role="alert">{error} <button onClick={() => { setError(""); if (lastRequest && !modal) void execute(lastRequest, undefined, false); }}>Retry</button></div>}
            <form className="cr-composer" onSubmit={(e: FormEvent) => { e.preventDefault(); void execute(draft); }}>
              <textarea ref={composer} value={draft} onChange={e => setDraft(e.target.value)} placeholder="Ask C.R.A.M. about a customer or dataset…" rows={2} maxLength={3000} aria-label="Ask C.R.A.M." onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); void execute(draft); } }}/>
              <div className="cr-composer-tools"><div><button type="button" title="Import CSV" aria-label="Import CSV" onClick={() => fileInput.current?.click()}><Icon name="upload" size={17}/></button><button type="button" title="Explore samples" aria-label="Explore samples" onClick={openSamples}><Icon name="grid" size={17}/></button></div>
                <button className="cr-send" type="submit" disabled={!draft.trim() || busy} aria-label="Send message"><Icon name="send" size={19}/></button></div>
            </form>
            <p className="cr-footnote">Research estimates require review. Avoid uploading confidential or sensitive customer data.</p>
          </div>
  );
  return <div className="cr-app">
    {mobileNav && <button className="cr-scrim" aria-label="Close navigation" onClick={() => setMobileNav(false)}/>}
    <aside className={"cr-sidebar " + (mobileNav ? "is-open" : "")}>
      <div className="cr-brand"><Mark/><div><strong>C.R.A.M.</strong><span>Customer intelligence</span></div></div>
      <button className="cr-new" onClick={newSession}><Icon name="plus" size={18}/> New conversation</button>
      <div className="cr-side-label">WORKSPACE</div>
      <button className="cr-side-link active" onClick={() => { setPanel(null); setMobileNav(false); composer.current?.focus(); }}><Icon name="chat" size={18}/> Analyst chat</button>
      <button className="cr-side-link" onClick={openSamples}><Icon name="grid" size={18}/> Sample datasets</button>
      <button className="cr-side-link" onClick={() => { setPendingFile(null); fileInput.current?.click(); setMobileNav(false); }}><Icon name="upload" size={18}/> Import CSV</button>
      <div className="cr-side-label cr-history-label">CONVERSATIONS</div>
      <div className="cr-history">{sessions.filter(s => s.messages.length).map(s => <button key={s.id} className={"cr-history-item " + (s.id === active ? "selected" : "")} onClick={() => chooseSession(s.id)}><Icon name="chat" size={15}/><span>{s.title}</span></button>)}
        {!sessions.some(s => s.messages.length) && <p className="cr-history-empty">Your conversations will appear here.</p>}</div>
      <div className="cr-side-footer"><span className="cr-avatar">C</span><div><strong>Research workspace</strong><small>Session only</small></div></div>
    </aside>
    <div className="cr-main">
      <header className="cr-top"><div className="cr-top-left"><button className="cr-mobile-menu" aria-label="Open navigation" onClick={() => setMobileNav(true)}><Icon name="menu"/></button><span>Workspace</span><b>/</b><strong>Analyst chat</strong></div>
        <div className="cr-top-actions">{session.dataset && <button className="cr-top-action" onClick={() => setPanel(panel ? null : "overview")}><Icon name="sliders" size={16}/> <span>Dataset tools</span></button>}
          <button className="cr-top-action" onClick={openSamples}><Icon name="grid" size={16}/> <span>Explore samples</span></button></div>
      </header>
      <div className={"cr-body " + (panel ? "has-panel" : "")}>
        <main className="cr-chat">
          {landing ? <div className="cr-landing">
            <WorkspaceHero registry={registry}/>
            <div className="cr-landing-content">
            <div className="cr-section-heading"><div className="cr-section-icon"><Icon name="spark" size={20}/></div><div><h2>Ask the analyst</h2><p>Start with a question or explore a workflow.</p></div></div>
            {composerBox}
            <div className="cr-prompt-label">Explore a starting point</div>
            <div className="cr-prompts">{prompts.map(p => <button key={p.title} onClick={() => void execute(p.text)}><span className="cr-prompt-icon"><Icon name={p.icon} size={20}/></span><span>{p.title}</span><b>↗</b></button>)}</div>
            <div className="cr-landing-actions"><button onClick={openSamples}><Icon name="grid" size={16}/> Explore sample data</button><span>·</span><button onClick={() => fileInput.current?.click()}><Icon name="upload" size={16}/> Import a CSV</button></div>
            </div>
          </div> : <div className="cr-transcript" aria-live="polite">
            {session.taskKey && <div className="cr-context"><span className="cr-dot"/>{industry?.name} <b>·</b> {task?.label}</div>}
            {session.messages.map(m => <div className={"cr-message " + m.role} key={m.id}>
              {m.role === "assistant" && <span className="cr-bot-avatar"><Icon name="spark" size={18}/></span>}
              <div className="cr-message-content"><div className="cr-message-name">{m.role === "assistant" ? "C.R.A.M. Analyst" : "You"}</div><p>{m.text}</p>
                {m.kind === "choices" && <div className="cr-choice-list">{m.choices?.map(k => <button key={k} disabled={busy} onClick={() => selectChoice(k, m.request)}>{findTask(registry, k).task?.label || k}</button>)}</div>}
                {m.kind === "profile" && task && <ProfileEditor task={task} profile={session.profile} onChange={p => update(session.id, s => ({ ...s, profile: p, result: null }))} onScore={() => void scoreEdited()} busy={busy}/>}
                {m.kind === "result" && m.result && <ResultCard result={m.result} task={task}/>}
                {m.kind === "dataset" && session.dataset && <div className="cr-card"><h3>{session.dataset.name}</h3><p className="cr-muted">{session.dataset.sample ? "Sample research data" : "Imported CSV"} · {session.dataset.profile.rows.toLocaleString()} rows · {session.dataset.profile.columns.length} columns</p><button className="cr-secondary" onClick={() => setPanel("overview")}>Open dataset workspace</button></div>}
                {m.kind === "answer" && m.answer && <><ChartCard chart={m.answer.chart}/><details className="cr-details"><summary>Analysis details</summary><pre>{JSON.stringify(m.answer.facts, null, 2)}</pre>{m.answer.caveats.map((c,i) => <p className="cr-muted" key={i}>{c}</p>)}</details></>}
                {m.kind === "model" && task && <ModelCard task={task}/>}
                {m.kind === "data_actions" && <div className="cr-choice-list"><button onClick={openSamples}>Explore samples</button><button onClick={() => fileInput.current?.click()}>Import CSV</button></div>}
                {m.kind === "scores" && <button className="cr-secondary" onClick={() => setPanel("customers")}>Inspect scored customers</button>}
              </div>
            </div>)}
            {session.dataset && session.messages.length === 1 && <div className="cr-followup-starters"><span>Ask about this dataset</span><div className="cr-choice-list">
              {["Summarize the dataset and its data quality", task?.output_kind === "regression" ? "Summarize mean observed revenue" : "What percentage of customers have the target outcome?", "Which features are associated with the target?"].map(q => <button key={q} disabled={busy} onClick={() => void execute(q)}>{q}</button>)}
            </div></div>}
            {busy && <div className="cr-working"><span/> Analyst is working…</div>}
            <div ref={bottom}/>
          </div>}
          {!landing && composerBox}
        </main>
        {panel && <aside className="cr-panel">
          <div className="cr-panel-head"><div><small>ANALYTICAL WORKSPACE</small><h2>Dataset tools</h2></div><button aria-label="Close dataset tools" onClick={() => setPanel(null)}><Icon name="close" size={18}/></button></div>
          {session.dataset && <><div className="cr-panel-tabs">{panelButtons.map(p => <button key={p} className={panel === p ? "active" : ""} onClick={() => setPanel(p)}>{({ overview: "Overview", mapping: "Mapping", explore: "Explore", customers: "Customers", model: "Model" })[p]}</button>)}</div>
            {panel === "overview" && <><h3>{session.dataset.name}</h3><p className="cr-muted">{session.dataset.sample ? "Sample research data" : "Imported CSV"} · {session.dataset.source || "Your file"}</p><div className="cr-stats"><div><strong>{session.dataset.profile.rows.toLocaleString()}</strong><span>Rows</span></div><div><strong>{session.dataset.profile.columns.length}</strong><span>Columns</span></div><div><strong>{session.dataset.profile.missing_cells}</strong><span>Missing cells</span></div><div><strong>{session.dataset.profile.duplicate_rows}</strong><span>Duplicates</span></div></div>
              {session.dataset.attribution && <p className="cr-muted">{session.dataset.attribution} · <a href={samples.find(s => s.key === session.taskKey)?.url} target="_blank" rel="noreferrer">Source ↗</a></p>}<p className="cr-muted">{task?.target_definition}</p>
              <h4>Column quality</h4>{session.dataset.profile.columns.map(c => <div className="cr-column" key={c.name}><span>{c.name}</span><small>{c.missing} missing</small></div>)}
            </>}
            {panel === "explore" && <><h3>Explore dataset</h3><p className="cr-muted">Ask the analyst for calculated summaries, outcome rates and comparisons.</p>
              <div className="cr-tool-list">
                <button disabled={busy} onClick={() => void execute("Summarize the dataset and its data quality")}>Dataset summary &amp; quality <span>→</span></button>
                <button disabled={busy} onClick={() => void execute(task?.output_kind === "regression" ? "Summarize mean observed revenue" : "What percentage of customers have the target outcome?")}>{task?.output_kind === "regression" ? "Mean observed revenue" : "Outcome rate"} &rarr;</button>
                <button disabled={busy} onClick={() => void execute("Which features are most associated with the target?")}>Feature associations <span>→</span></button>
              </div>
              <label className="cr-field"><span>Segment column</span><select value={session.dataset.mapping.group} onChange={e => editMapping({ ...session.dataset!.mapping, group: e.target.value })}><option value="">Choose a column</option>{session.dataset.profile.columns.filter(c => c.name !== session.dataset!.mapping.target).map(c => <option key={c.name}>{c.name}</option>)}</select></label>
              <button className="cr-secondary" disabled={busy || !session.dataset.mapping.group} onClick={() => void execute("Compare outcome rates across segments")}>Compare segments</button>
              <label className="cr-field"><span>Distribution column</span><select value={exploreColumn} onChange={e => setExploreColumn(e.target.value)}><option value="">Choose a column</option>{session.dataset.profile.columns.map(c => <option key={c.name}>{c.name}</option>)}</select></label>
              <button className="cr-secondary" disabled={busy || !exploreColumn} onClick={() => void execute("Show distribution of " + exploreColumn)}>Show distribution</button>
            </>}
            {panel === "mapping" && task && <><h3>Column mapping</h3><p className="cr-muted">Match your columns to the selected model schema.</p>
              {(["target", "group"] as const).map(k => <label className="cr-field" key={k}><span>{k === "target" ? "Observed outcome" : "Segment column"}</span><select value={session.dataset!.mapping[k]} onChange={e => editMapping({ ...session.dataset!.mapping, [k]: e.target.value })}><option value="">None</option>{session.dataset!.profile.columns.map(c => <option key={c.name}>{c.name}</option>)}</select></label>)}
              {task.output_kind !== "regression" && <label className="cr-field"><span>Positive outcome value</span><input value={session.dataset.mapping.target_positive_value} onChange={e => editMapping({ ...session.dataset!.mapping, target_positive_value: e.target.value })}/></label>}
              {task.fields.map(f => <label className="cr-field" key={f.key}><span>{f.label}</span><select value={session.dataset!.mapping.attributes[f.key] || ""} onChange={e => { const attributes = { ...session.dataset!.mapping.attributes }; if (e.target.value) attributes[f.key] = e.target.value; else delete attributes[f.key]; editMapping({ ...session.dataset!.mapping, attributes }); }}><option value="">Unmapped</option>{session.dataset!.profile.columns.map(c => <option key={c.name}>{c.name}</option>)}</select></label>)}
            </>}
            {panel === "customers" && <><h3>Customer predictions</h3><p className="cr-muted">Score compatible rows using the selected task. Select a row for local explanations.</p>
              <button className="cr-primary" disabled={busy} onClick={() => { setBusy(true); setError(""); void datasetScores(session).catch(e => setError(e instanceof Error ? e.message : "Scoring failed.")).finally(() => setBusy(false)); }}>Score dataset</button>
              {!!session.scores.length && <><label className="cr-field"><span>Customer row</span><select value={selectedRow} onChange={e => setSelectedRow(Number(e.target.value))}>{[...session.scores].sort((a,b) => b.value-a.value).map(r => <option key={r.row} value={r.row}>Row {r.row} · {format(r.value, task?.output_kind || "")}</option>)}</select></label>
                <button className="cr-secondary" onClick={() => { const row = session.scores.find(r => r.row === selectedRow); if (row) inspectRow(row); }}>Explain selected row</button>
                <ChartCard chart={predictionDistribution(session.scores, task?.output_kind === "regression")}/></>}
            </>}
            {panel === "model" && task && <ModelCard task={task}/>}
          </>}
        </aside>}
      </div>
    </div>
    <input ref={fileInput} type="file" accept=".csv,text/csv" hidden onChange={fileChosen}/>
    {modal && <div className="cr-modal-backdrop" onMouseDown={e => { if (e.target === e.currentTarget) setModal(null); }}><section ref={dialogRef} className="cr-modal" role="dialog" aria-modal="true" aria-label={modal === "samples" ? "Sample datasets" : "Import CSV"}>
      <div className="cr-modal-head"><div><div className="cr-eyebrow">DATA WORKSPACE</div><h2>{modal === "samples" ? "Explore sample datasets" : "Import a customer CSV"}</h2></div><button aria-label="Close dialog" onClick={() => setModal(null)}><Icon name="close"/></button></div>
            {modal === "samples" ? <><p className="cr-muted">Choose a documented research sample and its matching analytical task.</p><div className="cr-sample-list">{samples.map(sample => <button key={sample.key} disabled={busy} onClick={() => void selectSample(sample)}><span className="cr-prompt-icon"><Icon name="file"/></span><span><strong>{sample.title}</strong><small>{sample.industry} · {sample.source}</small><small>{sample.attribution}</small></span><b>→</b></button>)}</div></>
      : <><p className="cr-muted">{pendingFile?.name} · Choose the task matching your file. Avoid confidential or sensitive customer data.</p><label className="cr-field"><span>Analytical task</span><select value={importKey} onChange={e => setImportKey(e.target.value)}>{allTasks.map(t => <option key={t.key} value={t.key}>{t.industry} · {t.task.label}</option>)}</select></label><button className="cr-primary" disabled={busy || !pendingFile} onClick={() => void importData()}>Load dataset</button></>}
      {error && <p className="cr-error" role="alert">{error}</p>}
    </section></div>}
  </div>;
}
