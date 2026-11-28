"use client";

import { useCallback, useEffect, useState } from "react";
import { MonitoringReport, Portfolio, postJson } from "@/lib/portfolio";

export default function MonitoringView({ portfolio }: { portfolio: Portfolio | null }) {
  const [report, setReport] = useState<MonitoringReport | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  const refresh = useCallback(async () => {
    if (!portfolio) return;
    setBusy(true);
    setError("");
    try {
      const next = await postJson<MonitoringReport>("/api/monitor", {
        rows: portfolio.rows,
        thresholds: portfolio.thresholds,
      });
      setReport(next);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Monitoring could not analyze this dataset.");
    } finally {
      setBusy(false);
    }
  }, [portfolio]);

  useEffect(() => { void refresh(); }, [refresh]);

  if (!portfolio) {
    return <section className="surface panel empty-state">
      <div className="project-icon">⌁</div>
      <h2 className="subhead">Load a portfolio to review data quality</h2>
      <p className="muted">Monitoring runs on the active dataset in your browser session. Start with the sample on the Portfolio page or upload a CSV.</p>
    </section>;
  }

  return <div className="portfolio-layout">
    <section className="surface panel">
      <div className="results-head">
        <div>
          <h2 className="subhead">Dataset and model signals</h2>
          <p className="section-copy">Computed from {report?.portfolio_rows.toLocaleString() ?? portfolio.rows.length.toLocaleString()} active rows · model {portfolio.modelVersion ?? "V2 champion"}</p>
        </div>
        <button className="outline-button" onClick={() => void refresh()} disabled={busy}>{busy ? "Checking…" : "Refresh report"}</button>
      </div>
      {error && <div className="error" role="alert">{error}</div>}
      {busy && !report ? <p className="loading">Checking input quality and distributions…</p> : report && <>
        <div className="metric-grid" style={{ marginTop: 14 }}>
          <Metric label="Missing inputs" value={report.data_quality.missing_cells} note="Blank feature cells in this batch" />
          <Metric label="Invalid inputs" value={report.data_quality.invalid_cells} note="Non-numeric or outside accepted ranges" />
          <Metric label="Duplicate feature rows" value={report.data_quality.duplicate_feature_rows} note="Exact duplicate model-input rows" />
          <Metric label="Predicted churners" value={report.prediction_distribution.predicted_churners_at_50_percent} note="At the production 50% cutoff" />
        </div>
        {portfolio.datasetFingerprint && <p className="section-copy" style={{ marginTop: 12, overflowWrap: "anywhere" }}>Dataset SHA-256: {portfolio.datasetFingerprint}</p>}
        <div className="form-section" style={{ marginTop: 20 }}>Feature drift screen</div>
        <p className="section-copy">Population Stability Index (PSI) compares this upload with the bundled 80-customer benchmark sample. Values ≥ {report.drift_thresholds.watch_psi.toFixed(2)} are marked for review; ≥ {report.drift_thresholds.alert_psi.toFixed(2)} are elevated.</p>
        <div className="bar-chart" style={{ marginTop: 12 }}>{report.feature_drift.slice(0, 8).map((item) => <div className="bar-item" key={item.feature}>
          <span>{item.feature}</span><div className="bar-track"><span style={{ width: `${Math.max(2, Math.min(100, item.psi / report.drift_thresholds.alert_psi * 100))}%`, background: item.status === "alert" ? "var(--red)" : item.status === "watch" ? "var(--amber)" : "var(--green)" }} /></div><span>{item.psi.toFixed(3)} · {item.status}</span>
        </div>)}</div>
        <div className="form-section" style={{ marginTop: 18 }}>Prediction distribution</div>
        <div className="profile-list">
          <div className="profile-item"><div className="profile-label">Mean predicted probability</div><div className="profile-value">{(report.prediction_distribution.mean_probability * 100).toFixed(1)}%</div></div>
          <div className="profile-item"><div className="profile-label">Median predicted probability</div><div className="profile-value">{(report.prediction_distribution.median_probability * 100).toFixed(1)}%</div></div>
          <div className="profile-item"><div className="profile-label">PSI vs benchmark predictions</div><div className="profile-value">{report.prediction_distribution.psi_vs_reference_sample?.toFixed(3) ?? "Unavailable"}</div></div>
        </div>
        <div className="note-card" style={{ marginTop: 14 }}>{report.reference_note} These screens describe distribution changes, not model accuracy decline.</div>
      </>}
    </section>

    <section className="surface panel">
      <h2 className="subhead">Labeled performance</h2>
      {report?.labeled_performance.available && report.labeled_performance.metrics ? <>
        <p className="section-copy">Calculated from {report.labeled_performance.labeled_rows.toLocaleString()} rows with both churn outcomes present.</p>
        <div className="metric-grid" style={{ marginTop: 12 }}>
          <Metric label="Precision" value={`${(Number(report.labeled_performance.metrics.precision) * 100).toFixed(1)}%`} note="At 50% cutoff" />
          <Metric label="Recall" value={`${(Number(report.labeled_performance.metrics.recall) * 100).toFixed(1)}%`} note="At 50% cutoff" />
          <Metric label="F1" value={`${(Number(report.labeled_performance.metrics.f1) * 100).toFixed(1)}%`} note="At 50% cutoff" />
          <Metric label="PR-AUC" value={`${(Number(report.labeled_performance.metrics.pr_auc) * 100).toFixed(1)}%`} note="Average precision" />
        </div>
        <p className="section-copy" style={{ marginTop: 12 }}>{report.labeled_performance.note}</p>
      </> : <p className="muted">No performance score is shown until the active dataset contains valid labels from both classes. {report?.labeled_performance.note}</p>}
    </section>
  </div>;
}

function Metric({ label, value, note }: { label: string; value: string | number; note: string }) {
  return <div className="metric-card"><div className="metric-label">{label}</div><div className="metric-value">{typeof value === "number" ? value.toLocaleString() : value}</div><div className="metric-note">{note}</div></div>;
}
