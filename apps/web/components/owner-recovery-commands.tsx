"use client";

import { useCallback, useEffect, useState } from "react";
import styles from "./owner-recovery-commands.module.css";

type Command = {
  command_id: string;
  action: string;
  status: "pending" | "delivered" | "executed" | "failed" | "expired";
  push_state: string;
  failure_code?: string | null;
  created_at: string;
  expires_at: string;
  delivered_at?: string | null;
  completed_at?: string | null;
};

function time(value?: string | null) {
  if (!value) return "—";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? "Time unavailable" : parsed.toLocaleString();
}

export default function OwnerRecoveryCommands({ deviceId, platform }: { deviceId: string; platform: string }) {
  const [items, setItems] = useState<Command[]>([]);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const android = platform.toLowerCase() === "android";

  const refresh = useCallback(async () => {
    if (!deviceId) return;
    try {
      const response = await fetch(`/api/remote-commands?device_id=${encodeURIComponent(deviceId)}&limit=30`, { cache: "no-store" });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || data.detail?.message || data.detail || "Could not load command status.");
      setItems(Array.isArray(data.items) ? data.items : []);
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Could not load command status.");
    }
  }, [deviceId]);

  useEffect(() => {
    void refresh();
    const timer = setInterval(() => { if (document.visibilityState === "visible") void refresh(); }, 30_000);
    return () => clearInterval(timer);
  }, [refresh]);

  const send = async (action: string) => {
    const sensitive = action !== "ring" && action !== "stop_ringing";
    const confirmText = action === "complete_recovery"
      ? "Confirm recovery is complete? The enrolled Android app must acknowledge this before the server closes open recovery cases."
      : action.startsWith("lost_mode_")
        ? "Send this app-level Lost Mode request? It will not lock Android or control power/reset."
        : action === "request_location"
          ? "Ask the enrolled app for an updated location? Consent and OS permission are checked again on the phone."
          : action === "lost_contact_message"
            ? "Send this short recovery message to the enrolled app?"
            : `Send ${action.replaceAll("_", " ")}?`;
    if ((sensitive && !window.confirm(confirmText)) || !sensitive && !window.confirm(confirmText)) return;
    setBusy(true); setError("");
    try {
      const response = await fetch(`/api/remote-commands?device_id=${encodeURIComponent(deviceId)}`, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ action, ...(action === "lost_contact_message" ? { message } : {}), expires_in_seconds: action === "ring" || action === "stop_ringing" ? 60 : 300, idempotency_key: crypto.randomUUID() }),
        cache: "no-store",
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error || data.detail?.message || data.detail || "The command was not accepted.");
      if (action === "lost_contact_message") setMessage("");
      await refresh();
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The command was not accepted.");
    } finally { setBusy(false); }
  };

  return <section className={styles.panel} aria-labelledby="remote-command-heading">
    <div className={styles.heading}>
      <div><h2 id="remote-command-heading">Remote recovery</h2><p>Commands expire and are not reported as complete until this phone signs an acknowledgement.</p></div>
      <button type="button" onClick={() => void refresh()} disabled={busy}>Refresh status</button>
    </div>
    {!android ? <div className={styles.note} role="status">Remote commands are disabled for this platform build. iOS command execution has not been integrated or verified.</div> : <>
      <div className={styles.notice}>Android app controls only. Ring posts a notification alert; Android notification settings or Do Not Disturb can silence it, and it is not a continuous ringtone. Stop ringing can dismiss that notification, not undo sound already played. Lost Mode cannot override Android’s lock screen, force shutdown, or factory reset. If push is unavailable, the phone may not receive a request before it expires.</div>
      <div className={styles.actions}>
        <button type="button" onClick={() => void send("request_location")} disabled={busy}>Request location</button>
        <button type="button" onClick={() => void send("ring")} disabled={busy}>Ring device</button>
        <button type="button" onClick={() => void send("stop_ringing")} disabled={busy}>Stop ringing</button>
        <button type="button" onClick={() => void send("lost_mode_enable")} disabled={busy}>Enable Lost Mode</button>
        <button type="button" onClick={() => void send("lost_mode_disable")} disabled={busy}>Disable Lost Mode</button>
        <button type="button" onClick={() => void send("complete_recovery")} disabled={busy}>Complete recovery</button>
      </div>
      <div className={styles.messageForm}>
        <label htmlFor="recovery-contact-message">Lost-device contact message</label>
        <div><input id="recovery-contact-message" value={message} maxLength={160} onChange={(event) => setMessage(event.target.value)} placeholder="How should someone contact you?" /><button type="button" disabled={busy || !message.trim()} onClick={() => void send("lost_contact_message")}>Send message</button></div>
        <small>Shown inside TraceBack on the enrolled phone after it receives the command. Do not include sensitive account details.</small>
      </div>
    </>}
    {error && <p className={styles.error} role="alert">{error}{error.includes("MFA") || error.includes("Recent authentication") ? " Sign in again or complete MFA, then retry." : ""}</p>}
    <div className={styles.listHeading}><h3>Command history</h3><span>{items.length} recent</span></div>
    {items.length === 0 ? <p className={styles.empty}>No remote commands have been requested for this device.</p> : <ul className={styles.list}>{items.map((item) => <li key={item.command_id}>
      <div><strong>{item.action.replaceAll("_", " ")}</strong><span>Requested {time(item.created_at)} · expires {time(item.expires_at)}</span>{item.delivered_at && <span>Phone fetched command {time(item.delivered_at)}</span>}{item.completed_at && <span>Phone acknowledgement {time(item.completed_at)}</span>}{item.failure_code && <span>Failure: {item.failure_code}</span>}</div>
      <div className={styles.state}><b data-status={item.status}>{item.status.replaceAll("_", " ")}</b><span>Push hint: {item.push_state.replaceAll("_", " ")}</span></div>
    </li>)}</ul>}
    <p className={styles.caption}>“Delivered” means the enrolled app fetched the command. A push provider accepting a wake hint is not delivery or execution.</p>
  </section>;
}
