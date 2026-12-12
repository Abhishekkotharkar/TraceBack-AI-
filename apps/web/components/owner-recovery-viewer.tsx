"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import styles from "./owner-recovery-viewer.module.css";
import OwnerRecoveryMap from "./owner-recovery-map";
import SafeZoneManager from "./safe-zone-manager";
import OwnerRecoveryCommands from "./owner-recovery-commands";
import OwnerRecoveryAssistant from "./owner-recovery-assistant";

type Device = { id: string; label: string; platform: string };
type LocationItem = { id?: string; latitude: number; longitude: number; accuracy_m: number; observed_at: string; received_at: string; fresh: boolean; source?: string };
type Telemetry = { battery_percent: number | null; charging: boolean | null; network_type: string; observed_at: string; received_at?: string; fresh: boolean };
type LocationResponse = { items: LocationItem[]; next_cursor?: string | null; retention_days?: number; max_retention_days?: number; latest_telemetry?: Telemetry | null; server_time?: string; stale_after_seconds?: number };
type SessionMode = "owner" | "qa";
type RealtimeStatus = "connecting" | "connected" | "polling" | "offline";

function readableTime(value?: string) {
  const date = value ? new Date(value) : null;
  return !date || Number.isNaN(date.getTime()) ? "Time unavailable" : date.toLocaleString();
}

class ApiFailure extends Error {
  constructor(public status: number, message: string) { super(message); }
}
async function responseData(response: Response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const message = typeof data.detail === "string" ? data.detail : data.detail?.message;
    throw new ApiFailure(response.status, data.error || message || "The recovery service is unavailable.");
  }
  return data;
}

export default function OwnerRecoveryViewer({ allowQa = false }: { allowQa?: boolean }) {
  const [signedIn, setSignedIn] = useState(false);
  const [mode, setMode] = useState<SessionMode>("owner");
  const [devices, setDevices] = useState<Device[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [report, setReport] = useState<LocationResponse | null>(null);
  const [historyItems, setHistoryItems] = useState<LocationItem[]>([]);
  const [historyCursor, setHistoryCursor] = useState<string | null>(null);
  const [historyBusy, setHistoryBusy] = useState(false);
  const [historyError, setHistoryError] = useState("");
  const [historyDeleted, setHistoryDeleted] = useState(false);
  const [rangeStart, setRangeStart] = useState("");
  const [rangeEnd, setRangeEnd] = useState("");
  const [retentionDays, setRetentionDays] = useState(7);
  const [maxRetentionDays, setMaxRetentionDays] = useState(7);
  const [playing, setPlaying] = useState(false);
  const [playbackIndex, setPlaybackIndex] = useState(0);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [denied, setDenied] = useState(false);
  const [clock, setClock] = useState(Date.now());
  const [realtimeStatus, setRealtimeStatus] = useState<RealtimeStatus>("polling");
  const selected = useRef("");
  const sessionMode = useRef<SessionMode | null>(null);
  const generation = useRef(0);
  const inflight = useRef<AbortController | null>(null);
  const receipt = useRef(0);
  const cancelRequests = useCallback(() => {
    ++generation.current; inflight.current?.abort();
  }, []);

  const refresh = useCallback(async (silent = false) => {
    const version = ++generation.current;
    inflight.current?.abort();
    const controller = new AbortController();
    inflight.current = controller;
    if (!silent) { setBusy(true); setError(""); setDenied(false); setReport(null); setHistoryItems([]); setHistoryCursor(null); }
    const get = (path: string) => fetch(path, { cache: "no-store", signal: controller.signal });
    try {
      let activeMode = sessionMode.current ?? "owner";
      let prefix = activeMode === "qa" ? "/api/qa" : "/api";
      let response = await get(`${prefix}/devices`);
      // QA fallback is available only on first load of a development viewer.
      // An expired normal session never switches to a different QA account.
      if (response.status === 401 && sessionMode.current === null && allowQa) {
        activeMode = "qa"; prefix = "/api/qa";
        response = await get(`${prefix}/devices`);
      }
      const deviceList = await responseData(response) as Device[];
      if (!Array.isArray(deviceList)) throw new Error("Invalid device list returned by the service.");
      if (version !== generation.current) return;
      sessionMode.current = activeMode; setMode(activeMode);
      setSignedIn(true); setDevices(deviceList);
      const id = deviceList.some((device) => device.id === selected.current) ? selected.current : deviceList[0]?.id ?? "";
      selected.current = id; setSelectedId(id);
      if (id) {
        const location = await responseData(await get(`${prefix}/locations?device_id=${encodeURIComponent(id)}&limit=100`)) as LocationResponse;
        if (!Array.isArray(location.items)) throw new Error("Invalid location response returned by the service.");
        if (version !== generation.current) return;
        receipt.current = Date.now(); setClock(receipt.current); setReport(location); setHistoryItems(location.items); setHistoryCursor(location.next_cursor || null); setRetentionDays(location.retention_days || 7); setMaxRetentionDays(location.max_retention_days || 7); if (!silent) { setPlaybackIndex(Math.max(0, location.items.length - 1)); setPlaying(false); } setHistoryDeleted(false);
      }
    } catch (reason) {
      if (version !== generation.current || controller.signal.aborted) return;
      setReport(null); setHistoryItems([]); setHistoryCursor(null);
      if (reason instanceof ApiFailure && reason.status === 401) {
        setSignedIn(false); setDevices([]); selected.current = ""; setSelectedId("");
      }
      setDenied(reason instanceof ApiFailure && reason.status === 403);
      setError(!navigator.onLine ? "Offline — reconnect this browser to check the saved report." : reason instanceof Error ? reason.message : "Could not connect to the recovery service.");
    } finally {
      if (version === generation.current && !silent) setBusy(false);
    }
  }, [allowQa]);

  const orderedHistory = useMemo(() => [...historyItems].sort((a, b) => Date.parse(a.observed_at) - Date.parse(b.observed_at)), [historyItems]);
  const loadHistory = useCallback(async (append = false) => {
    if (!selectedId) return;
    setHistoryBusy(true); setHistoryError(""); setPlaying(false);
    try {
      const params = new URLSearchParams({ device_id: selectedId, limit: "100" });
      if (rangeStart) params.set("start_at", new Date(rangeStart).toISOString());
      if (rangeEnd) params.set("end_at", new Date(rangeEnd).toISOString());
      if (append && historyCursor) params.set("cursor", historyCursor);
      const prefix = (sessionMode.current ?? mode) === "qa" ? "/api/qa" : "/api";
      const result = await responseData(await fetch(`${prefix}/locations?${params}`, { cache: "no-store" })) as LocationResponse;
      const merged = append ? [...historyItems, ...result.items] : result.items;
      setHistoryItems(merged); setHistoryCursor(result.next_cursor || null); setPlaybackIndex(Math.max(0, merged.length - 1));
    } catch (reason) {
      setHistoryItems([]); setHistoryCursor(null); setReport(null);
      setDenied(reason instanceof ApiFailure && reason.status === 403);
      setHistoryError(reason instanceof Error ? reason.message : "Could not load location history.");
    } finally { setHistoryBusy(false); }
  }, [selectedId, rangeStart, rangeEnd, historyCursor, historyItems, mode]);

  const updateRetention = useCallback(async (days: number) => {
    if (!selectedId) return;
    setHistoryBusy(true); setHistoryError(""); setPlaying(false);
    try {
      const prefix = (sessionMode.current ?? mode) === "qa" ? "/api/qa" : "/api";
      const response = await fetch(`${prefix}/locations/retention?device_id=${encodeURIComponent(selectedId)}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ retention_days: days }), cache: "no-store" });
      await responseData(response); setRetentionDays(days); setRangeStart(""); setRangeEnd(""); setHistoryCursor(null);
      await refresh();
    } catch (reason) { setHistoryError(reason instanceof Error ? reason.message : "Could not update retention."); }
    finally { setHistoryBusy(false); }
  }, [selectedId, refresh, mode]);

  const deleteHistory = useCallback(async () => {
    if (!selectedId || !window.confirm("Delete this device’s saved location history? This cannot be undone.")) return;
    setHistoryBusy(true); setHistoryError(""); setPlaying(false);
    try {
      const prefix = (sessionMode.current ?? mode) === "qa" ? "/api/qa" : "/api";
      await responseData(await fetch(`${prefix}/locations?device_id=${encodeURIComponent(selectedId)}`, { method: "DELETE", cache: "no-store" }));
      setHistoryItems([]); setHistoryCursor(null); setReport((current) => current ? { ...current, items: [] } : current); setHistoryDeleted(true);
    } catch (reason) { setHistoryError(reason instanceof Error ? reason.message : "Could not delete location history."); }
    finally { setHistoryBusy(false); }
  }, [selectedId, mode]);

  useEffect(() => {
    if (!playing || orderedHistory.length < 2) return;
    const timer = setInterval(() => setPlaybackIndex((index) => (index + 1) % orderedHistory.length), 1200);
    return () => clearInterval(timer);
  }, [playing, orderedHistory.length]);

  useEffect(() => {
    void refresh();
    const tick = setInterval(() => setClock(Date.now()), 15_000);
    const resumed = () => { if (document.visibilityState === "visible") void refresh(); };
    const offline = () => { ++generation.current; inflight.current?.abort(); setReport(null); setHistoryItems([]); setHistoryCursor(null); setBusy(false); setError("Offline — reconnect this browser to check the saved report."); };
    document.addEventListener("visibilitychange", resumed);
    window.addEventListener("online", resumed);
    window.addEventListener("offline", offline);
    return () => {
      cancelRequests(); clearInterval(tick);
      document.removeEventListener("visibilitychange", resumed);
      window.removeEventListener("online", resumed); window.removeEventListener("offline", offline);
    };
  }, [refresh, cancelRequests]);

  useEffect(() => {
    if (!signedIn || !selectedId) { setRealtimeStatus("polling"); return; }
    const configuredUrl = process.env.NEXT_PUBLIC_TRACEBACK_WS_URL?.trim();
    const canUseSocket = mode === "owner" && !!configuredUrl;
    let stopped = false;
    let socket: WebSocket | null = null;
    let reconnectTimer: ReturnType<typeof setTimeout> | undefined;
    let locationRefreshTimer: ReturnType<typeof setTimeout> | undefined;
    let attempts = 0;
    const poll = () => {
      // Keep a slow anti-entropy poll even with an open socket: Redis pub/sub
      // is intentionally not a durable event log and may lose notifications.
      if (!stopped && navigator.onLine && document.visibilityState === "visible") void refresh(true);
    };
    const pollTimer = setInterval(poll, 90_000);
    const scheduleLocationRefresh = () => {
      if (locationRefreshTimer) clearTimeout(locationRefreshTimer);
      locationRefreshTimer = setTimeout(() => { if (!stopped) void refresh(true); }, 750);
    };
    const connect = async () => {
      if (stopped) return;
      if (!navigator.onLine) { setRealtimeStatus("offline"); scheduleReconnect(); return; }
      if (!canUseSocket) { setRealtimeStatus("polling"); return; }
      setRealtimeStatus("connecting");
      try {
        const response = await fetch("/api/realtime/location-ticket", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ device_id: selectedId }), cache: "no-store" });
        const data = await responseData(response) as { ticket?: string };
        if (!data.ticket) throw new Error("Realtime ticket was not returned.");
        if (stopped) return;
        socket = new WebSocket(configuredUrl!);
        socket.onopen = () => {
          attempts = 0;
          socket?.send(JSON.stringify({ type: "authenticate", ticket: data.ticket }));
        };
        socket.onmessage = (event) => {
          try {
            const message = JSON.parse(String(event.data)) as { type?: string; device_id?: string };
            if (message.device_id && message.device_id !== selectedId) return;
            if (message.type === "ready") { setRealtimeStatus("connected"); void refresh(true); }
            else if (message.type === "location.available") scheduleLocationRefresh();
          } catch { /* Ignore malformed, non-authoritative event hints. */ }
        };
        socket.onerror = () => socket?.close();
        socket.onclose = (event) => { if (!stopped) { setRealtimeStatus(navigator.onLine ? "polling" : "offline"); if (event.code === 4401 || event.code === 4403) void refresh(true); scheduleReconnect(); } };
      } catch {
        if (!stopped) { setRealtimeStatus(navigator.onLine ? "polling" : "offline"); scheduleReconnect(); }
      }
    };
    const scheduleReconnect = () => {
      if (stopped || !canUseSocket) return;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      if (locationRefreshTimer) clearTimeout(locationRefreshTimer);
      const base = Math.min(120_000, 2_000 * (2 ** Math.min(attempts, 6)));
      attempts++;
      reconnectTimer = setTimeout(() => { void connect(); }, base + Math.floor(Math.random() * Math.min(base / 4, 2_000)));
    };
    const onOnline = () => { if (canUseSocket) { if (socket && socket.readyState < WebSocket.CLOSING) socket.close(); else void connect(); } else { setRealtimeStatus("polling"); void refresh(true); } };
    const onOffline = () => setRealtimeStatus("offline");
    window.addEventListener("online", onOnline); window.addEventListener("offline", onOffline);
    if (canUseSocket) void connect(); else setRealtimeStatus("polling");
    return () => {
      stopped = true;
      if (reconnectTimer) clearTimeout(reconnectTimer);
      clearInterval(pollTimer);
      window.removeEventListener("online", onOnline); window.removeEventListener("offline", onOffline);
      socket?.close(1000, "Device selection changed");
    };
  }, [signedIn, selectedId, mode, refresh]);

  async function signOut() {
    ++generation.current; inflight.current?.abort(); setReport(null); setHistoryItems([]); setHistoryCursor(null); setBusy(true);
    try {
      await fetch(mode === "qa" ? "/api/qa/logout" : "/api/auth/logout", { method: "POST", cache: "no-store" });
    } finally { window.location.assign("/login"); }
  }

  const latest = report?.items[0];
  const selectedHistoryPoint = orderedHistory[playbackIndex];
  const mapPoint = useMemo(() => selectedHistoryPoint ? { latitude: selectedHistoryPoint.latitude, longitude: selectedHistoryPoint.longitude, accuracy_m: selectedHistoryPoint.accuracy_m, observed_at: selectedHistoryPoint.observed_at } : latest ? { latitude: latest.latitude, longitude: latest.longitude, accuracy_m: latest.accuracy_m, observed_at: latest.observed_at } : null, [latest, selectedHistoryPoint]);
  const telemetry = report?.latest_telemetry;
  const serverNow = (report?.server_time ? Date.parse(report.server_time) : receipt.current) + Math.max(0, clock - receipt.current);
  const recent = !!latest?.fresh && serverNow - Date.parse(latest.observed_at) <= (report?.stale_after_seconds ?? 900) * 1000;
  const deviceName = devices.find((device) => device.id === selectedId)?.label;
  const selectedPlatform = devices.find((device) => device.id === selectedId)?.platform || "unknown";

  return <main className={styles.page}>
    <header className={styles.header}>
      <Link href="/" className={styles.brand}>TraceBack <span>AI</span></Link>
      <div className={styles.headerRight}>
        <span className={styles.badge}>{realtimeStatus === "connected" ? "REAL-TIME CHANNEL" : realtimeStatus === "offline" ? "OFFLINE" : "POLLING"}</span>
        {signedIn && <button className={styles.signout} onClick={signOut} disabled={busy}>Sign out</button>}
      </div>
    </header>
    {!signedIn ? <>
      <section className={styles.intro}><div className={styles.kicker}>PRIVATE RECOVERY</div><h1>Find your phone</h1><p>Sign in with the account that owns the registered phone. Only location reports saved by the server are shown.</p></section>
      <section className={styles.card}>
        {busy ? <div className={styles.empty}>Checking your session…</div> : <><h2>Sign in to continue</h2><p className={styles.muted}>{error || "Sign in as the owner to see registered devices. Anonymous visitors cannot view device locations."}</p><div className={styles.actions}><Link className={styles.primaryLink} href="/login">Sign in</Link><Link className={styles.secondaryLink} href="/login?register=1">Create account</Link></div></>}
      </section>
    </> : <>
      <section className={styles.finderLayout} aria-label="Device recovery map">
        <aside className={styles.devicePanel} aria-busy={busy}>
          <div className={styles.panelToolbar}>
            <span className={styles.panelEyebrow}>YOUR DEVICES</span>
            <button className={styles.iconButton} onClick={() => void refresh()} disabled={busy} aria-label="Refresh device and location">↻</button>
          </div>
          <h1>Find your phone</h1>
          <p className={styles.panelDescription}>Select a device to view its latest server-saved report.</p>
          {devices.length === 0 ? <div className={styles.empty}><strong>No registered devices</strong><span>This account has no enrolled phones yet.</span><Link className={styles.primaryLink} href="/download">Get TraceBack for Android</Link></div> : <>
            <label className={styles.selectLabel}>Device<select value={selectedId} onChange={(event) => { selected.current = event.target.value; setSelectedId(event.target.value); void refresh(); }}>{devices.map((device) => <option key={device.id} value={device.id}>{device.label} · {device.platform}</option>)}</select></label>
            <div className={styles.deviceIdentity}>
              <div className={styles.deviceIcon} aria-hidden="true">▯</div>
              <div className={styles.deviceIdentityText}><h2>{deviceName || "Selected device"}</h2><span>{selectedPlatform}</span></div>
              <span className={styles.onThisDevice}>Registered</span>
            </div>
            {error && <div role="alert" className={styles.error}>{denied && <strong>Location access paused — </strong>}{error}</div>}
            {busy ? <div className={styles.empty}>Loading saved report…</div> : error ? <div className={styles.empty}>Location details are hidden until the server verifies access again.</div> : !latest ? <div className={styles.empty}><strong>{historyDeleted ? "History deleted" : "Not synced"}</strong><span>{historyDeleted ? "Saved server history was deleted. New reports can appear after the owner enables location consent." : "No location has reached the server. A point stored only on the phone cannot be viewed here."}</span></div> : <>
              <div className={styles.lastSeenBlock}>
                <div className={styles.lastSeenLabel}>{recent ? "Last update" : "Last seen"}</div>
                <strong>{readableTime(latest.observed_at)}</strong>
                <span>Accuracy ±{Math.round(latest.accuracy_m)} m</span>
                <span className={styles.coordinates}>{latest.latitude.toFixed(6)}, {latest.longitude.toFixed(6)}</span>
              </div>
              <div className={styles.details}>
                <div><span>Server received</span><strong>{readableTime(latest.received_at)}</strong></div>
                <div><span>Source</span><strong>{latest.source || "Not reported"}</strong></div>
                <div><span>Connection</span><strong>Unknown</strong></div>
                <div><span>Battery at report</span><strong>{telemetry?.battery_percent == null ? "Not reported" : `${telemetry.battery_percent}%`}{telemetry?.charging == null ? "" : telemetry.charging ? " · Charging" : " · Not charging"}</strong></div>
                <div><span>Network at report</span><strong>{!telemetry || telemetry.network_type === "unknown" ? "Not reported" : telemetry.network_type === "offline" ? "Phone reported offline" : telemetry.network_type}</strong></div>
              </div>
              <p className={styles.muted}>This is the phone’s last authorized report, not proof it is online now. The map pin marks the observation; its circle shows reported accuracy.</p>
            </>}
            {mode === "owner" && selectedId && <OwnerRecoveryCommands key={`commands-${selectedId}`} deviceId={selectedId} platform={selectedPlatform} />}
          </>}
        </aside>
        <div className={styles.mapPanel}>
          {mapPoint && latest && !busy && !error ? <OwnerRecoveryMap key={selectedId} point={mapPoint} history={orderedHistory} fullscreen /> : <div className={styles.mapEmpty}>
            <div className={styles.mapEmptyIcon} aria-hidden="true">⌖</div>
            <h2>{busy ? "Checking for a saved location" : error ? "Location unavailable" : devices.length === 0 ? "Register a phone to begin" : "No server-saved location"}</h2>
            <p>{busy ? "The map will use only a location report returned for your account." : error ? "The recovery service could not verify this report. No saved point is shown." : devices.length === 0 ? "After you register a phone and enable location sharing, authorized reports can appear here." : "A phone-only preview is not remotely available. The map will appear after a consented report reaches the server."}</p>
          </div>}
        </div>
      </section>
      {devices.length > 0 && selectedId && <section className={styles.belowPanels}>
        {mode === "owner" && <OwnerRecoveryAssistant key={`assistant-${selectedId}`} deviceId={selectedId} />}
        <section className={styles.card}>
        <div className={styles.cardHead}><div><h2>Location history</h2><p className={styles.muted}>Recorded fixes only. Playback advances between actual reports; the connector does not show a verified route.</p></div></div>
        <p className={styles.muted}>Times below use this browser’s local time. The server validates each range and only returns retained reports.</p>
        <div className={styles.historyFilters}>
          <label>From<input type="datetime-local" value={rangeStart} onChange={(event) => setRangeStart(event.target.value)} /></label>
          <label>To<input type="datetime-local" value={rangeEnd} onChange={(event) => setRangeEnd(event.target.value)} /></label>
          <button className={styles.secondaryButton} onClick={() => void loadHistory(false)} disabled={historyBusy}>{historyBusy ? "Loading…" : "Apply range"}</button>
        </div>
        <div className={styles.historySettings}>
          <label>Keep location history<select value={retentionDays} onChange={(event) => void updateRetention(Number(event.target.value))} disabled={historyBusy}>{[1, 3, 7].filter((days) => days <= maxRetentionDays).map((days) => <option value={days} key={days}>{days} {days === 1 ? "day" : "days"}</option>)}</select></label>
          <button className={styles.dangerButton} onClick={() => void deleteHistory()} disabled={historyBusy}>Delete this device’s history</button>
        </div>
        {historyError && <div role="alert" className={styles.error}>{historyError}</div>}
        {orderedHistory.length === 0 ? <div className={styles.empty}><strong>No saved fixes in this range</strong><span>Only locations received by the server appear here.</span></div> : <>
          <div className={styles.playback}>
            <button className={styles.secondaryButton} onClick={() => setPlaybackIndex((index) => Math.max(0, index - 1))} disabled={playbackIndex <= 0}>Previous fix</button>
            <button className={styles.primaryButton} onClick={() => setPlaying((value) => !value)}>{playing ? "Pause playback" : "Play recorded fixes"}</button>
            <button className={styles.secondaryButton} onClick={() => setPlaybackIndex((index) => Math.min(orderedHistory.length - 1, index + 1))} disabled={playbackIndex >= orderedHistory.length - 1}>Next fix</button>
          </div>
          <p className={styles.muted}>{readableTime(orderedHistory[playbackIndex]?.observed_at)} · Accuracy ±{Math.round(orderedHistory[playbackIndex]?.accuracy_m ?? 0)} m · Fix {playbackIndex + 1} of {orderedHistory.length}</p>
          <div className={styles.history}><h3>Recorded fixes</h3>{[...orderedHistory].reverse().map((point) => <div className={styles.historyRow} key={point.id || `${point.observed_at}-${point.latitude}`}><span>{readableTime(point.observed_at)} · {point.source || "reported"}</span><span>±{Math.round(point.accuracy_m)} m · {readableTime(point.received_at)}</span></div>)}</div>
          {historyCursor && <button className={styles.secondaryButton} onClick={() => void loadHistory(true)} disabled={historyBusy}>Load older fixes</button>}
        </>}
        </section>
        {mode === "owner" && <SafeZoneManager key={`zones-${selectedId}`} deviceId={selectedId} lastLocation={latest ? { latitude: latest.latitude, longitude: latest.longitude } : null} />}
      </section>}
    </>}
    <footer className={styles.footer}>Owner-authorized saved reports · A normal app cannot report after removal, reset or power-off.</footer>
  </main>;
}
