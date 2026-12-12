"use client";
import { useState, FormEvent } from "react";

export default function AdminOverview() {
  const [code, setCode] = useState("");
  const [counts, setCounts] = useState<{registered_accounts: number; accounts_with_valid_sessions: number}>();
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  async function refresh(event: FormEvent) {
    event.preventDefault();
    setBusy(true); setMessage(""); setCounts(undefined);
    try {
      const verified = await fetch("/api/admin/verify", { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify({ code }) });
      setCode("");
      if (!verified.ok) throw new Error("Verification failed. Check the authenticator code and your session.");
      const response = await fetch("/api/admin/overview", { cache: "no-store" });
      if (!response.ok) throw new Error("Administrative counts are unavailable.");
      const data = await response.json();
      if (!Number.isSafeInteger(data.registered_accounts) || !Number.isSafeInteger(data.accounts_with_valid_sessions))
        throw new Error("The service returned an invalid count.");
      setCounts(data);
    } catch (error) { setMessage(error instanceof Error ? error.message : "Service unavailable."); }
    finally { setBusy(false); }
  }
  return <section className="panel"><h2>Account activity</h2>
    <form onSubmit={refresh}><label>Authenticator code <input value={code} inputMode="numeric" autoComplete="one-time-code"
      pattern="[0-9]{6}" required maxLength={6} onChange={e => setCode(e.target.value)}/></label>
      <button className="button" disabled={busy}>Verify and view counts</button></form>
    {message && <p role="alert">{message}</p>}
    {counts && <dl><dt>Registered accounts</dt><dd>{counts.registered_accounts}</dd>
      <dt>Accounts with an unexpired sign-in session</dt><dd>{counts.accounts_with_valid_sessions}</dd></dl>}
  </section>;
}
