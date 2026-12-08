"use client";

import { FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import styles from "./page.module.css";

type Mode = "login" | "register" | "otp";
type Challenge = { challenge_id: string; development_code?: string };

export default function Login() {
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

  async function submitPassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); setBusy(true); setError("");
    if (mode === "register" && password !== confirmPassword) { setError("Passwords do not match."); setBusy(false); return; }
    try {
      const response = await fetch(mode === "register" ? "/api/qa/register" : "/api/qa/login", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(mode === "register" ? { name, email, phone: phone || undefined, password } : { email, password, guest: guestMode }),
        cache: "no-store",
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.error ?? (mode === "register" ? "Account creation failed." : "Sign-in failed."));
      if (guestMode) sessionStorage.setItem("traceback_qa_guest_session", "1");
      else sessionStorage.removeItem("traceback_qa_guest_session");
      window.location.assign(mode === "register" ? "/location?created=1" : "/location");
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
      if (!response.ok) throw new Error(data.error || "Request failed.");
      if (challenge) window.location.assign("/dashboard");
      else setChallenge(data as Challenge);
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Verification request failed."); }
    finally { setBusy(false); }
  }

  const heading = mode === "register" ? "Create your account" : mode === "otp" ? (challenge ? "Verify your phone" : "Sign in with phone") : guestMode ? "Help a friend recover their phone" : "Find your phone";

  return <main className={styles.page}>
    <header className={styles.header}><Link className={styles.brand} href="/">TraceBack <span>AI</span></Link><span className={styles.badge}>LOCAL QA PORTAL</span></header>
    <section className={styles.intro}><div className={styles.kicker}>OWNER-AUTHORIZED RECOVERY</div><h1>{heading}</h1><p>Sign in to see only devices and server-saved locations belonging to that account. Location may be last seen rather than current.</p></section>
    <section className={styles.card}>
      <nav className={styles.tabs} aria-label="Account options">
        <button className={mode === "login" && !guestMode ? styles.activeTab : ""} onClick={() => { setMode("login"); setGuestMode(false); setChallenge(null); setError(""); }}>Sign in</button>
        <button className={mode === "register" ? styles.activeTab : ""} onClick={() => { setMode("register"); setGuestMode(false); setChallenge(null); setError(""); }}>Create account</button>
        <button className={mode === "otp" ? styles.activeTab : ""} onClick={() => { setMode("otp"); setGuestMode(false); setChallenge(null); setError(""); }}>Phone OTP</button>
      </nav>

      {guestMode && mode === "login" && <div className={styles.guest}><strong>Helping a friend?</strong><span>The phone owner must sign in here with their own account. This temporary browser session expires after 30 minutes. It does not grant anonymous or cross-account location access.</span></div>}

      {mode !== "otp" ? <form onSubmit={submitPassword} className={styles.form}>
        {mode === "register" && <label>Full name<input autoComplete="name" required maxLength={100} value={name} onChange={(event) => setName(event.target.value)} /></label>}
        <label>Email address<input type="email" autoComplete={mode === "register" ? "email" : "username"} required maxLength={254} value={email} onChange={(event) => setEmail(event.target.value)} /></label>
        {mode === "register" && <label>Phone number<input type="tel" autoComplete="tel" required pattern="\+[1-9][0-9]{7,14}" placeholder="+919876543210" value={phone} onChange={(event) => setPhone(event.target.value)} /></label>}
        <label>Password<input type="password" autoComplete={mode === "register" ? "new-password" : "current-password"} required minLength={mode === "register" ? 12 : 1} maxLength={128} value={password} onChange={(event) => setPassword(event.target.value)} /></label>
        {mode === "register" && <label>Confirm password<input type="password" autoComplete="new-password" required minLength={12} maxLength={128} value={confirmPassword} onChange={(event) => setConfirmPassword(event.target.value)} /></label>}
        <button className={styles.primary} disabled={busy}>{busy ? "Please wait…" : mode === "register" ? "Create account" : guestMode ? "Continue as phone owner" : "Sign in securely"}</button>
      </form> : <form onSubmit={submitOtp} className={styles.form}>
        {!challenge ? <label>Mobile number<input type="tel" autoComplete="tel" required pattern="\+[1-9][0-9]{7,14}" placeholder="+919876543210" value={otpPhone} onChange={(event) => setOtpPhone(event.target.value)} /></label> : <><label>Six-digit code<input inputMode="numeric" autoComplete="one-time-code" required pattern="[0-9]{6}" value={otp} onChange={(event) => setOtp(event.target.value)} /></label>{challenge.development_code && <p role="status" className={styles.note}>Development code supplied by the configured local API: {challenge.development_code}</p>}</>}
        <button className={styles.primary} disabled={busy}>{busy ? "Please wait…" : challenge ? "Verify and continue" : "Send verification code"}</button>
      </form>}

      {error && <p role="alert" className={styles.error}>{error}</p>}
      {mode === "register" && <p className={styles.note}>A new account is not phone-verified. Device enrollment remains blocked until phone ownership is verified through the configured provider or approved local QA fixture.</p>}
      {mode === "login" && !guestMode && <Link className={styles.guestLink} href="/login?guest=1">Help a friend find their phone</Link>}
      {guestMode && <Link className={styles.guestLink} href="/login">Back to my account sign-in</Link>}
    </section>
    <aside className={styles.footer}><strong>Found a phone?</strong> This portal does not reveal an owner’s location or private details to a finder. See <Link href="/found-phone">safe found-phone steps</Link>.</aside>
  </main>;
}
