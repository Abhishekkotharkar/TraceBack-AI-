"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import styles from "./page.module.css";

type Mode = "login" | "register" | "otp";
type Challenge = { challenge_id: string; development_code?: string };

export default function LoginForm({ allowLocalQa }: { allowLocalQa: boolean }) {
  const [mode, setMode] = useState<Mode>("login");
  const [guestMode, setGuestMode] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [otpPhone, setOtpPhone] = useState("");
  const [otp, setOtp] = useState("");
  const [challenge, setChallenge] = useState<Challenge | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    const params = new URLSearchParams(window.location.search);
    setGuestMode(params.get("guest") === "1");
    if (params.get("register") === "1") setMode("register");
  }, []);

  async function recoveryDestination() {
    if (allowLocalQa) return "/location";
    try {
      const response = await fetch("/api/auth/security-status", { cache: "no-store" });
      if (response.ok) {
        const status = await response.json();
        if (status.is_admin === true) return "/admin";
      }
    } catch { /* A failed role lookup never grants administrator navigation. */ }
    return "/location";
  }

  async function submitPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    if (mode === "register" && password !== confirmPassword) { setError("Passwords do not match."); setBusy(false); return; }
    try {
      const endpoint = allowLocalQa
        ? (mode === "register" ? "/api/qa/register" : "/api/qa/login")
        : (mode === "register" ? "/api/auth/register" : "/api/auth/password");
      const response = await fetch(endpoint, {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(mode === "register" ? { name, email, phone: phone || undefined, password } : { email, password, ...(allowLocalQa ? { guest: guestMode } : {}) }),
        cache: "no-store",
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error ?? (mode === "register" ? "Account creation failed." : "Sign-in failed."));
      window.location.assign(mode === "register" ? "/location?created=1" : await recoveryDestination());
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "The local account service is unavailable.");
    } finally { setBusy(false); }
  }

  async function submitOtp(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    try {
      const response = await fetch(challenge ? "/api/auth/verify" : "/api/auth/otp", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(challenge ? { challenge_id: challenge.challenge_id, code: otp } : { phone: otpPhone }),
      });
      const data = await response.json();
      if (!response.ok) {
        const retryAfter = Number(response.headers.get("Retry-After"));
        const wait = Number.isFinite(retryAfter) && retryAfter > 0
          ? ` Try again in about ${retryAfter < 60 ? `${retryAfter} seconds` : `${Math.ceil(retryAfter / 60)} minutes`}.`
          : "";
        throw new Error(`${data.error || data.detail || "Request failed."}${response.status === 429 ? wait : ""}`);
      }
      if (challenge) window.location.assign(await recoveryDestination());
      else setChallenge(data as Challenge);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Verification request failed."); }
    finally { setBusy(false); }
  }

  const heading = mode === "register" ? "Create your account" : mode === "otp" ? (challenge ? "Verify your phone" : "Sign in with phone") : guestMode ? "Help a friend recover their phone" : "Find your phone";

  return <main className={styles.page}>
    <header className={styles.header}><Link className={styles.brand} href="/">TraceBack <span>AI</span></Link></header>
    <section className={styles.intro}><div className={styles.kicker}>OWNER-AUTHORIZED RECOVERY</div><h1>{heading}</h1><p>Sign in to see only devices and server-saved locations belonging to that account. Location may be last seen rather than current.</p></section>
    <section className={styles.card}>
      <nav className={styles.tabs} aria-label="Account options">
        <button className={mode === "login" && !guestMode ? styles.activeTab : ""} onClick={() => { setMode("login"); setGuestMode(false); setChallenge(null); setError(""); }}>Sign in</button>
        <button className={mode === "register" ? styles.activeTab : ""} onClick={() => { setMode("register"); setGuestMode(false); setChallenge(null); setError(""); }}>Create account</button>
        <button className={mode === "otp" ? styles.activeTab : ""} onClick={() => { setMode("otp"); setGuestMode(false); setChallenge(null); setError(""); }}>Phone OTP</button>
      </nav>

      {allowLocalQa && <aside className={styles.qaNotice} role="note" aria-label="Local QA account notice">
        <strong>Local test sign-in</strong>
        <span>This page uses the isolated local QA account store. A live website account is separate; create a local test account here before signing in on localhost.</span>
      </aside>}

      {guestMode && mode === "login" && <div className={styles.guest}><strong>Helping someone recover a phone?</strong><span>The owner must sign in with their own account. A helper cannot use this page to view devices or locations without the owner’s authentication.</span></div>}

      {mode !== "otp" ? <form onSubmit={submitPassword} className={styles.form}>
        {mode === "register" && <label>Full name<input autoComplete="name" required maxLength={100} value={name} onChange={(event) => setName(event.target.value)} /></label>}
        <label>Email address<input type="email" autoComplete={mode === "register" ? "email" : "username"} required maxLength={254} value={email} onChange={(event) => setEmail(event.target.value)} /></label>
        {mode === "register" && <label>Phone number<input type="tel" autoComplete="tel" required pattern="\+[1-9][0-9]{7,14}" placeholder="+919876543210" value={phone} onChange={(event) => setPhone(event.target.value)} /></label>}
        <label>Password<input type="password" autoComplete={mode === "register" ? "new-password" : "current-password"} required minLength={mode === "register" ? 12 : 1} maxLength={128} value={password} onChange={(event) => setPassword(event.target.value)} /></label>
        {mode === "register" && <label>Confirm password<input type="password" autoComplete="new-password" required minLength={12} maxLength={128} value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} /></label>}
        <button className={styles.primary} disabled={busy}>{busy ? "Please wait…" : mode === "register" ? "Create account" : guestMode ? "Continue as phone owner" : "Sign in securely"}</button>
      </form> : <form onSubmit={submitOtp} className={styles.form}>
        {!challenge ? <label>Mobile number<input type="tel" autoComplete="tel" required pattern="\+[1-9][0-9]{7,14}" placeholder="+919876543210" value={otpPhone} onChange={(event) => setOtpPhone(event.target.value)} /></label> : <><label>Six-digit code<input inputMode="numeric" autoComplete="one-time-code" required pattern="[0-9]{6}" value={otp} onChange={(event) => setOtp(event.target.value)} /></label><p role="status" className={styles.note}>The request was accepted. Check your SMS inbox; carrier delivery is not confirmed by this message.</p>{challenge.development_code && <p role="status" className={styles.note}>Development code supplied by the configured local API: {challenge.development_code}</p>}</>}
        <button className={styles.primary} disabled={busy}>{busy ? "Please wait…" : challenge ? "Verify and continue" : "Send verification code"}</button>
      </form>}

      {error && <p role="alert" className={styles.error}>{error}</p>}
      {mode === "register" && <p className={styles.note}>A new account is not phone-verified. Complete the configured phone-verification steps before enrolling a recovery device.</p>}
      {mode === "login" && !guestMode && <Link className={styles.guestLink} href="/login?guest=1">Helping someone else?</Link>}
      {guestMode && <Link className={styles.guestLink} href="/login">Back to sign in</Link>}
    </section>
    <aside className={styles.footer}><strong>Found a phone?</strong> This portal does not reveal an owner’s location or private details to a finder. See <Link href="/found-phone">safe found-phone steps</Link>.</aside>
  </main>;
}
