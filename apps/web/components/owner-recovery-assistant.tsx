"use client";

import { FormEvent, useState } from "react";
import styles from "./owner-recovery-assistant.module.css";

type AssistantResult = {
  answer: string;
  provider_used: string;
  provider_note?: string | null;
  facts: { label: string; value: string }[];
  estimates: { label: string; value: string }[];
  recommendations: string[];
  incident_report?: Record<string, unknown> | null;
};

export default function OwnerRecoveryAssistant({ deviceId }: { deviceId: string }) {
  const [question, setQuestion] = useState("");
  const [useLocalOllama, setUseLocalOllama] = useState(false);
  const [result, setResult] = useState<AssistantResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  async function ask(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true); setError(""); setResult(null);
    try {
      const response = await fetch(`/api/recovery-assistant?device_id=${encodeURIComponent(deviceId)}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question, use_local_ollama: useLocalOllama }), cache: "no-store",
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || data.detail?.message || data.detail || "The recovery assistant is unavailable.");
      setResult(data as AssistantResult);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The recovery assistant is unavailable.");
    } finally { setBusy(false); }
  }

  function saveReport(report: Record<string, unknown>) {
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url; link.download = "traceback-recovery-incident-summary.json";
    document.body.appendChild(link); link.click(); link.remove(); URL.revokeObjectURL(url);
  }

  async function generateReport() {
    setBusy(true); setError("");
    try {
      const response = await fetch(`/api/recovery-assistant?device_id=${encodeURIComponent(deviceId)}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: "Prepare a recovery incident report from the authorized server records.", include_incident_report: true }), cache: "no-store",
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || data.detail?.message || data.detail || "Could not prepare the recovery report.");
      if (!data.incident_report) throw new Error("No report was returned by the recovery service.");
      saveReport(data.incident_report as Record<string, unknown>);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not prepare the recovery report.");
    } finally { setBusy(false); }
  }

  return <section className={styles.panel} aria-labelledby="recovery-assistant-heading">
    <div className={styles.heading}><div><h2 id="recovery-assistant-heading">Recovery assistant</h2><p>Ask about this device’s saved reports, status or safe next steps.</p></div></div>
    <p className={styles.privacy}>Answers use the current owner’s authorized server records and local rules. Optional Ollama receives only your question and classifies its intent on a configured local service; it does not receive device details or coordinates. No external AI provider is used.</p>
    <form onSubmit={ask} className={styles.form}>
      <label htmlFor="recovery-question">Recovery question</label>
      <textarea id="recovery-question" value={question} onChange={(event) => setQuestion(event.target.value)} minLength={2} maxLength={800} required placeholder="For example: When did this phone last report, and what does the accuracy mean?" />
      <label className={styles.checkbox}><input type="checkbox" checked={useLocalOllama} onChange={(event) => setUseLocalOllama(event.target.checked)} /> Use local Ollama for question classification when configured</label>
      <button type="submit" disabled={busy || question.trim().length < 2}>{busy ? "Preparing answer…" : "Ask assistant"}</button>
    </form>
    {error && <p role="alert" className={styles.error}>{error}</p>}
    {result && <div className={styles.result} aria-live="polite">
      <div className={styles.answer}><h3>Answer</h3><p>{result.answer}</p><small>Classifier: {result.provider_used.replaceAll("_", " ")}. Facts below come from the authorized server response.</small>{result.provider_note && <small>{result.provider_note}</small>}</div>
      <div className={styles.columns}>
        <section><h3>Verified facts</h3><dl>{result.facts.map((fact) => <div key={fact.label}><dt>{fact.label}</dt><dd>{fact.value}</dd></div>)}</dl></section>
        {result.estimates.length > 0 && <section><h3>Uncertainty</h3><ul>{result.estimates.map((item) => <li key={item.label}><strong>{item.label}:</strong> {item.value}</li>)}</ul></section>}
        <section><h3>Suggested next steps</h3><ul>{result.recommendations.map((item) => <li key={item}>{item}</li>)}</ul></section>
      </div>
      <div className={styles.report}><div><h3>Recovery incident summary</h3><p>Generate and download an owner-held summary of server evidence. It may include the saved coordinates when location access is active. It is not submitted to police or another service.</p></div><button type="button" onClick={() => void generateReport()} disabled={busy}>{busy ? "Preparing…" : "Generate & download JSON"}</button></div>
    </div>}
    <p className={styles.footer}>The assistant cannot identify a person, search CCTV, contact authorities or execute Ring, Lost Mode or other sensitive commands. Location is never described as live.</p>
  </section>;
}
