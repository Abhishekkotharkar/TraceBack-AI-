"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import styles from "./owner-recovery-viewer.module.css";

type Device = { id: string; label: string; platform: string };
type LocationItem = { latitude: number; longitude: number; accuracy_m: number; observed_at: string; received_at: string; fresh: boolean };
type LocationResponse = { items: LocationItem[]; error?: string };

function readableTime(value: string) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Time unavailable" : date.toLocaleString();
}

export default function OwnerRecoveryViewer() {
  const [signedIn, setSignedIn] = useState(false);
  const [guestMode, setGuestMode] = useState(false);
  const [createdNotice, setCreatedNotice] = useState(false);
  const [devices, setDevices] = useState<Device[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [locations, setLocations] = useState<LocationItem[]>([]);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");

  const refreshLocations = useCallback(async (id: string) => {
    if (!id) return;
    const response = await fetch(`/api/qa/locations?device_id=${encodeURIComponent(id)}`, { cache: "no-store" });
    const data = (await response.json().catch(() => ({}))) as LocationResponse;
    if (response.status === 401) {
      setSignedIn(false); setDevices([]); setLocations([]);
      throw new Error("Your session expired. Sign in again.");
    }
    if (!response.ok) throw new Error(data.error ?? "Could not load saved locations.");
    setLocations(Array.isArray(data.items) ? data.items : []);
  }, []);

  const refreshDevices = useCallback(async () => {
    setError("");
    const response = await fetch("/api/qa/devices", { cache: "no-store" });
    const data = (await response.json().catch(() => ({}))) as Device[] | { error?: string };
    if (response.status === 401) {
      setSignedIn(false); setDevices([]); setLocations([]);
      return;
    }
    if (!response.ok || !Array.isArray(data)) throw new Error(!Array.isArray(data) ? data.error ?? "The recovery service is unavailable." : "Could not load devices.");
    setSignedIn(true); setDevices(data);
    const currentId = data.some((device) => device.id === selectedId) ? selectedId : data[0]?.id ?? "";
    setSelectedId(currentId);
    if (currentId) await refreshLocations(currentId);
    else setLocations([]);
  }, [refreshLocations, selectedId]);

  useEffect(() => {
    setCreatedNotice(new URLSearchParams(window.location.search).get("created") === "1");
    setGuestMode(sessionStorage.getItem("traceback_qa_guest_session") === "1");
    let active = true;
    setBusy(true);
    refreshDevices().catch((reason: unknown) => {
      if (active) setError(reason instanceof Error ? reason.message : "Could not connect to the recovery service.");
    }).finally(() => { if (active) setBusy(false); });
    return () => { active = false; };
  }, [refreshDevices]);

  async function refresh() {
    setBusy(true); setError("");
    try { await refreshDevices(); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Refresh failed."); }
    finally { setBusy(false); }
  }

  async function selectDevice(id: string) {
    setSelectedId(id); setLocations([]); setBusy(true); setError("");
    try { await refreshLocations(id); }
    catch (reason) { setError(reason instanceof Error ? reason.message : "Could not load locations."); }
    finally { setBusy(false); }
  }

  async function signOut() {
    setBusy(true);
    try { await fetch("/api/qa/logout", { method: "POST", cache: "no-store" }); }
    finally { sessionStorage.removeItem("traceback_qa_guest_session"); window.location.assign("/"); }
  }

  const latest = locations[0];
  const mapHref = useMemo(() => latest ? `https://www.openstreetmap.org/?mlat=${latest.latitude}&mlon=${latest.longitude}#map=17/${latest.latitude}/${latest.longitude}` : "", [latest]);

  return <main className={styles.page}>
    <header className={styles.header}>
      <Link href="/" className={styles.brand}>TraceBack <span>AI</span></Link>
      <div className={styles.headerRight}>{guestMode && <span className={styles.guestBadge}>GUEST SESSION</span>}<span className={styles.badge}>OWNER RECOVERY</span></div>
    </header>
    <section className={styles.intro}>
      <div className={styles.kicker}>PRIVATE RECOVERY PORTAL</div>
      <h1>{signedIn ? "Your saved device location" : "Find your phone"}</h1>
      <p>Only location reports saved by the API are shown. Phone-only fixes are not remotely available. Location can be stale; check the observation time and accuracy.</p>
    </section>

    {createdNotice && <p className={styles.notice}>Account created. Phone verification is still required before device enrollment.</p>}
    {!signedIn ? <section className={styles.card}>
      {busy ? <div className={styles.empty}>Checking your session…</div> : <>
        <h2>Sign in to continue</h2>
        <p className={styles.muted}>{error || "Sign in as the owner to see registered devices. Guest help uses the owner’s own temporary sign-in; anonymous visitors cannot view device locations."}</p>
        <div className={styles.actions}><Link className={styles.primaryLink} href="/login">Sign in</Link><Link className={styles.secondaryLink} href="/login?register=1">Create account</Link><Link className={styles.textLink} href="/login?guest=1">Help a friend (guest)</Link></div>
      </>}
    </section> : <>
      <section className={styles.card}>
        <div className={styles.cardHead}><div><h2>Registered devices</h2><p className={styles.muted}>Choose the owner device to check.</p></div><button className={styles.secondaryButton} onClick={refresh} disabled={busy}>Refresh</button></div>
        {error && <p role="alert" className={styles.error}>{error}</p>}
        {devices.length === 0 ? <div className={styles.empty}><strong>No registered devices</strong><span>This signed-in account has no device enrolled in the API yet.</span></div> : <label className={styles.selectLabel}>Device<select value={selectedId} onChange={(event) => selectDevice(event.target.value)}>{devices.map((device) => <option key={device.id} value={device.id}>{device.label} · {device.platform}</option>)}</select></label>}
      </section>
      {devices.length > 0 && <section className={styles.card}>
        <div className={styles.cardHead}><div><h2>Saved location</h2><p className={styles.muted}>Server report for the selected owner device.</p></div><span className={latest?.fresh ? styles.fresh : styles.stale}>{latest ? (latest.fresh ? "RECENT REPORT" : "LAST SEEN") : "NO REPORT"}</span></div>
        {busy ? <div className={styles.empty}>Loading server report…</div> : !latest ? <div className={styles.empty}><strong>Not synced</strong><span>No location has reached the server. A location visible only on the phone cannot be shown here.</span></div> : <>
          <div className={styles.locationSummary}><div className={styles.pin} aria-hidden="true">⌖</div><div><div className={styles.status}>{latest.fresh ? "Recent server report" : "Last seen"}</div><div className={styles.coords}>{latest.latitude.toFixed(6)}, {latest.longitude.toFixed(6)}</div><div className={styles.muted}>Accuracy ±{Math.round(latest.accuracy_m)} m</div></div></div>
          <div className={styles.details}><div><span>Observed on phone</span><strong>{readableTime(latest.observed_at)}</strong></div><div><span>Received by server</span><strong>{readableTime(latest.received_at)}</strong></div></div>
          <a className={styles.primaryLink} href={mapHref} target="_blank" rel="noreferrer">View saved point on OpenStreetMap ↗</a>
          <p className={styles.mapNote}>Opening the OpenStreetMap link shares these coordinates with OpenStreetMap.</p>
          {locations.length > 1 && <div className={styles.history}><h3>Recent reports</h3>{locations.slice(0, 10).map((point) => <div className={styles.historyRow} key={`${point.observed_at}-${point.latitude}-${point.longitude}`}><span>{readableTime(point.observed_at)}</span><span>±{Math.round(point.accuracy_m)} m · {point.fresh ? "Recent" : "Last seen"}</span></div>)}</div>}
        </>}
      </section>}
      <button className={styles.signout} onClick={signOut} disabled={busy}>Sign out</button>
    </>}
    <footer className={styles.footer}>Owner-authorized reports only · No live tracking claim · A normal app cannot report after it is removed, reset or switched off.</footer>
  </main>;
}
