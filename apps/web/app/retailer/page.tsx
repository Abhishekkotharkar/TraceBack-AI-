"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { Icon } from "../../components/icons";

type Account = { status: string; business_name?: string | null; external_verification?: string };
type CheckResult = {
  match?: boolean;
  status?: string;
  message?: string;
  owner_identity_disclosed?: boolean;
  location_disclosed?: boolean;
  clean_title_claimed?: boolean;
  referral_id?: string | null;
};

async function readResult(response: Response) {
  const body = await response.json().catch(() => ({}));
  if (!response.ok) throw new Error(body.detail ?? body.error ?? "The request could not be completed.");
  return body;
}

export default function RetailerPortal() {
  const [account, setAccount] = useState<Account | null>(null);
  const [businessName, setBusinessName] = useState("");
  const [token, setToken] = useState("");
  const [imei, setImei] = useState("");
  const [escalate, setEscalate] = useState(false);
  const [check, setCheck] = useState<CheckResult | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);

  async function loadAccount() {
    setLoading(true);
    try { setAccount(await readResult(await fetch("/api/retailer/account", { cache: "no-store" }))); }
    catch (err) { setError(err instanceof Error ? err.message : "Retailer account status is unavailable."); }
    finally { setLoading(false); }
  }

  useEffect(() => { void loadAccount(); }, []);

  async function apply(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const result = await readResult(await fetch("/api/retailer/account", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ business_name: businessName }) }));
      setAccount({ status: result.status, business_name: result.business_name, external_verification: result.external_verification });
    } catch (err) { setError(err instanceof Error ? err.message : "Application could not be submitted."); }
    finally { setBusy(false); }
  }

  async function runCheck(event: FormEvent) {
    event.preventDefault(); setBusy(true); setError(""); setCheck(null);
    try {
      const result = await readResult(await fetch("/api/retailer/device-checks", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ token, imei, escalate }) }));
      setCheck(result); setToken(""); setImei("");
    } catch (err) { setError(err instanceof Error ? err.message : "Device status is unavailable."); }
    finally { setBusy(false); }
  }

  return <div className="app-shell">
    <aside className="sidebar">
      <div className="brand"><span className="brand-icon"><Icon.Shield size={19}/></span><span className="brand-name">traceback<span>•</span></span></div>
      <div className="workspace-label">RETAILER PORTAL</div>
      <div className="nav-list"><div className="nav-item active"><Icon.ShieldCheck className="nav-icon"/><span>Owner-authorized checks</span></div><div className="nav-item"><Icon.FileCheck2 className="nav-icon"/><span>Verification status</span></div></div>
      <div className="sidebar-bottom"><div className="safety-card"><p className="safety-title">Privacy boundary</p><p className="safety-copy">Checks never show an owner&apos;s identity or location.</p></div></div>
    </aside>
    <main className="main-area">
      <header className="topbar"><div className="crumb">Portal / <b>Device safety check</b></div><span className="pill">LIVE API STATUS</span></header>
      <div className="content">
        <div className="page-head"><div><div className="eyebrow">MERCHANT WORKSPACE</div><h1 className="page-title">Owner-authorized device check</h1><p className="page-subtitle">A single-use seller token checks one IMEI against the device record.</p></div><Icon.ShieldCheck color="#3980f7" size={22}/></div>
        {error && <div className="security-banner" role="alert"><div className="security-icon"><Icon.AlertTriangle size={17}/></div><div className="security-copy"><strong>Request unavailable</strong><p>{error}</p>{error === "Sign in required." && <Link className="button" href="/login">Sign in</Link>}</div></div>}
        {loading ? <section className="panel" aria-live="polite">Loading retailer verification status…</section> : error === "Sign in required." ? null : <div className="content-grid">
          <section className="panel">
            <div className="panel-head"><div><h2 className="panel-title">Retailer verification</h2><div className="panel-sub">Current account status: <strong>{account?.status ?? "unavailable"}</strong></div></div><Icon.FileCheck2 color="#3980f7" size={18}/></div>
            {!account || account.status === "not_registered" ? <form onSubmit={apply}>
              <label className="info-label" htmlFor="business-name">Business name</label><input id="business-name" autoComplete="organization" maxLength={120} required value={businessName} onChange={event => setBusinessName(event.target.value)} style={{display:"block",width:"100%",padding:12,margin:"8px 0 12px",border:"1px solid var(--line)",borderRadius:9,background:"var(--surface)",color:"var(--text)"}}/>
              <button className="button button-primary" disabled={busy}><Icon.Send size={14}/>{busy ? "Submitting…" : "Submit for manual review"}</button>
              <p className="panel-sub" style={{marginTop:12}}>Submission does not verify a business automatically. An administrator must review it.</p>
            </form> : <div className="settings-row"><div className="settings-icon"><Icon.ShieldCheck size={15}/></div><div className="settings-main"><div className="settings-title">{account.business_name ?? "Retailer account"}</div><div className="settings-desc">{account.status === "verified" ? "Manual review complete. Status checks are enabled." : account.status === "pending" ? "Checks remain disabled until manual review is complete." : "This account cannot perform status checks."}</div></div></div>}
          </section>
          <section className="panel">
            <div className="panel-head"><div><h2 className="panel-title">Device safety check</h2><div className="panel-sub">Available to verified retailer accounts only</div></div><Icon.Search color="#3980f7" size={18}/></div>
            <form onSubmit={runCheck}>
              <label className="info-label" htmlFor="seller-token">Single-use seller token</label><input id="seller-token" autoComplete="off" minLength={40} maxLength={128} required value={token} onChange={event => setToken(event.target.value.trim())} style={{display:"block",width:"100%",padding:12,margin:"8px 0 12px",border:"1px solid var(--line)",borderRadius:9,background:"var(--surface)",color:"var(--text)"}}/>
              <label className="info-label" htmlFor="imei">IMEI (15 digits)</label><input id="imei" inputMode="numeric" autoComplete="off" maxLength={15} minLength={15} pattern="[0-9]{15}" required value={imei} onChange={event => setImei(event.target.value.replace(/\D/g, "").slice(0, 15))} style={{display:"block",width:"100%",padding:12,margin:"8px 0 12px",border:"1px solid var(--line)",borderRadius:9,background:"var(--surface)",color:"var(--text)"}}/>
              <label className="settings-row"><input type="checkbox" checked={escalate} onChange={event => setEscalate(event.target.checked)}/><span className="settings-main"><span className="settings-title">Refer a flagged result for manual review</span><span className="settings-desc">This does not establish theft or legal ownership.</span></span></label>
              <button className="button button-primary" disabled={busy}><Icon.Search size={14}/>{busy ? "Checking…" : "Check status"}</button>
            </form>
            {check && <div className="security-banner" role="status" style={{marginTop:16}}><div className="security-icon">{check.status === "review_required" ? <Icon.AlertTriangle size={17}/> : <Icon.HelpCircle size={17}/>}</div><div className="security-copy"><strong>{check.status === "review_required" ? "Human review required" : check.status === "no_report_recorded" ? "No report recorded" : "No matching record"}</strong><p>{check.message}</p>{check.referral_id && <p>Referral reference: {check.referral_id}</p>}</div></div>}
            <p className="panel-sub" style={{marginTop:14}}>A missing report is not proof of clean title. No owner name, contact detail, location, or exact recovery history is returned. The owner token expires after ten minutes and can be used once.</p>
          </section>
        </div>}
      </div>
    </main>
  </div>;
}
