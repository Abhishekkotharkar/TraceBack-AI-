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
type LocationResponse = { items: LocationItem[]; next_cursor?: string | null; retention_days?: number; max_retention_days?: number; latest_telemetry?: Telemetry | null; connection_status?: "online" | "stale" | "unknown"; last_contact_at?: string | null; server_time?: string; stale_after_seconds?: number };
type SessionMode = "owner" | "qa";
type RealtimeStatus = "connecting" | "connected" | "polling" | "offline";
type DashboardTheme = "light" | "dark";
type PlaybackSpeed = 1 | 2 | 5;

function readableTime(value?: string) {
  const date = value ? new Date(value) : null;
  return !date || Number.isNaN(date.getTime()) ? "Time unavailable" : date.toLocaleString();
}

function localDateTimeInput(value: Date) {
  const local = new Date(value.getTime() - value.getTimezoneOffset() * 60_000);
  return local.toISOString().slice(0, 16);
}

class ApiFailure extends Error {
  constructor(public status: number, message: string, public code?: string) { super(message); }
}
async function responseData(response: Response) {
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = data.detail && typeof data.detail === "object" ? data.detail : null;
    const message = typeof data.detail === "string" ? data.detail : detail?.message;
    const code = typeof detail?.code === "string" ? detail.code : undefined;
    throw new ApiFailure(response.status, data.error || message || "The recovery service is unavailable.", code);
  }
  return data;
}

export default function OwnerRecoveryViewer({ allowQa = false, historyOnly = false, baselineApi = false }: { allowQa?: boolean; historyOnly?: boolean; baselineApi?: boolean }) {
  const [signedIn, setSignedIn] = useState(false);
  const [mode, setMode] = useState<SessionMode>("owner");
  const [devices, setDevices] = useState<Device[]>([]);
  const [selectedId, setSelectedId] = useState("");
  const [report, setReport] = useState<LocationResponse | null>(null);
  const [historyItems, setHistoryItems] = useState<LocationItem[]>([]);
  const [historyCursor, setHistoryCursor] = useState<string | null>(null);
  const [historyBusy, setHistoryBusy] = useState(false);
  const [historyPagesLoaded, setHistoryPagesLoaded] = useState(0);
  const [historyError, setHistoryError] = useState("");
  const [historyDeleted, setHistoryDeleted] = useState(false);
  const [rangeStart, setRangeStart] = useState("");
  const [rangeEnd, setRangeEnd] = useState("");
  const [retentionDays, setRetentionDays] = useState(7);
  const [maxRetentionDays, setMaxRetentionDays] = useState(7);
  const [playing, setPlaying] = useState(false);
  const [playbackIndex, setPlaybackIndex] = useState(0);
  const [playbackSpeed, setPlaybackSpeed] = useState<PlaybackSpeed>(1);
  const [busy, setBusy] = useState(true);
  const [error, setError] = useState("");
  const [denied, setDenied] = useState(false);
  const [deniedCode, setDeniedCode] = useState<string | null>(null);
  const [clock, setClock] = useState(Date.now());
  const [realtimeStatus, setRealtimeStatus] = useState<RealtimeStatus>("polling");
  const [theme, setTheme] = useState<DashboardTheme>("light");
  const [addressResult, setAddressResult] = useState<{ key: string; value: string; attribution: string; provider: string } | null>(null);
  const [addressBusy, setAddressBusy] = useState(false);
  const [addressError, setAddressError] = useState("");
  const addressRequest = useRef<AbortController | null>(null);
  const historyRequest = useRef<AbortController | null>(null);
  const historyGeneration = useRef(0);
  const autoHistoryKey = useRef("");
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
    if (!silent) { setBusy(true); setError(""); setHistoryError(""); setDenied(false); setDeniedCode(null); setReport(null); setHistoryItems([]); setHistoryCursor(null); }
    const get = (path: string) => fetch(path, { cache: "no-store", signal: controller.signal });
    try {
      const activeMode = sessionMode.current ?? (allowQa ? "qa" : "owner");
      const prefix = activeMode === "qa" ? "/api/qa" : "/api";
      const response = await get(`${prefix}/devices`);
      const deviceList = await responseData(response) as Device[];
      if (!Array.isArray(deviceList)) throw new Error("Invalid device list returned by the service.");
      if (version !== generation.current) return;
      setError(""); setDenied(false); setDeniedCode(null);
      sessionMode.current = activeMode; setMode(activeMode);
      setSignedIn(true); setDevices(deviceList);
      const id = deviceList.some((device) => device.id === selected.current) ? selected.current : deviceList[0]?.id ?? "";
      selected.current = id; setSelectedId(id);
      if (id) {
        const location = await responseData(await get(`${prefix}/locations?device_id=${encodeURIComponent(id)}&limit=200`)) as LocationResponse;
        if (!Array.isArray(location.items)) throw new Error("Invalid location response returned by the service.");
        if (version !== generation.current) return;
        receipt.current = Date.now(); setClock(receipt.current); setReport(location);
        // Polling refreshes the device report, but history may already contain
        // older pages or a date-filtered snapshot. Replacing it with the latest
        // 200 unfiltered rows breaks playback and can mix date ranges.
        if (!silent) {
          setHistoryItems(location.items); setHistoryCursor(location.next_cursor || null);
          setPlaybackIndex(Math.max(0, location.items.length - 1)); setPlaying(false); setHistoryDeleted(false);
        }
        setRetentionDays(location.retention_days || 7); setMaxRetentionDays(location.max_retention_days || 7);
      }
    } catch (reason) {
      if (version !== generation.current || controller.signal.aborted) return;
      const accessFailure = reason instanceof ApiFailure && (reason.status === 401 || reason.status === 403);
      if (!silent || accessFailure) { setReport(null); setHistoryItems([]); setHistoryCursor(null); }
      if (reason instanceof ApiFailure && reason.status === 401) {
        setSignedIn(false); setDevices([]); selected.current = ""; setSelectedId("");
      }
      setDenied(reason instanceof ApiFailure && reason.status === 403);
      setDeniedCode(reason instanceof ApiFailure && reason.status === 403 ? reason.code ?? null : null);
      const message = !navigator.onLine ? "Offline — reconnect this browser to check the saved report." : reason instanceof Error ? reason.message : "Could not connect to the recovery service.";
      setError(message);
      if (!silent) setHistoryError(message);
    } finally {
      if (version === generation.current && !silent) setBusy(false);
    }
  }, [allowQa]);

  const orderedHistory = useMemo(() => [...historyItems].sort((a, b) => Date.parse(a.observed_at) - Date.parse(b.observed_at)), [historyItems]);
  const loadHistory = useCallback(async (append = false, rangeOverride?: { start?: string; end?: string }) => {
    if (!selectedId) return;
    historyRequest.current?.abort();
    const controller = new AbortController();
    historyRequest.current = controller;
    const requestVersion = ++historyGeneration.current;
    const startValue = rangeOverride?.start ?? rangeStart;
    const endValue = rangeOverride?.end ?? rangeEnd;
    const parsedStart = startValue ? new Date(startValue) : null;
    const parsedEnd = endValue ? new Date(endValue) : null;
    if ((parsedStart && Number.isNaN(parsedStart.getTime())) || (parsedEnd && Number.isNaN(parsedEnd.getTime()))) {
      setHistoryError("Choose valid start and end times."); setHistoryBusy(false); return;
    }
    if (parsedStart && parsedEnd && parsedStart >= parsedEnd) {
      setHistoryError("The start time must be earlier than the end time."); setHistoryBusy(false); return;
    }
    setHistoryBusy(true); setHistoryPagesLoaded(0); setHistoryError(""); setPlaying(false);
    if (!append) { setHistoryItems([]); setHistoryCursor(null); }
    let cursor = append ? historyCursor : null;
    let merged = append ? [...historyItems] : [];
    try {
      const prefix = (sessionMode.current ?? mode) === "qa" ? "/api/qa" : "/api";
      let page = 0;
      do {
        const params = new URLSearchParams({ device_id: selectedId, limit: "200" });
        if (startValue) {
          const start = new Date(startValue);
          if (Number.isNaN(start.getTime())) throw new Error("Choose a valid start time.");
          params.set("start_at", start.toISOString());
        }
        if (endValue) {
          const end = new Date(endValue);
          if (Number.isNaN(end.getTime())) throw new Error("Choose a valid end time.");
          params.set("end_at", end.toISOString());
        }
        if (cursor) params.set("cursor", cursor);
        const result = await responseData(await fetch(`${prefix}/locations?${params}`, { cache: "no-store", signal: controller.signal })) as LocationResponse;
        if (!Array.isArray(result.items)) throw new Error("Invalid location history response.");
        if (requestVersion !== historyGeneration.current || controller.signal.aborted) return;
        merged = [...merged, ...result.items];
        cursor = result.next_cursor || null;
        setHistoryItems(merged); setHistoryCursor(cursor); setHistoryPagesLoaded(page + 1);
        page += 1;
      } while (cursor && page < 100);
      setDenied(false); setDeniedCode(null); setError("");
      setPlaybackIndex(Math.max(0, merged.length - 1)); setHistoryDeleted(false);
      if (cursor) setHistoryError(`Loaded ${merged.length.toLocaleString()} reports. More retained fixes are available; load older fixes to continue.`);
    } catch (reason) {
      if (controller.signal.aborted || requestVersion !== historyGeneration.current) return;
      setDenied(reason instanceof ApiFailure && reason.status === 403);
      setDeniedCode(reason instanceof ApiFailure && reason.status === 403 ? reason.code ?? null : null);
      setHistoryError(!navigator.onLine ? "Offline — reconnect this browser to load more saved history." : reason instanceof Error ? reason.message : "Could not load location history.");
    } finally { if (requestVersion === historyGeneration.current) setHistoryBusy(false); }
  }, [selectedId, rangeStart, rangeEnd, historyCursor, historyItems, mode]);

  const updateRetention = useCallback(async (days: number) => {
    if (!selectedId) return;
    setHistoryBusy(true); setHistoryError(""); setPlaying(false);
    try {
      const prefix = (sessionMode.current ?? mode) === "qa" ? "/api/qa" : "/api";
      const response = await fetch(`${prefix}/locations/retention?device_id=${encodeURIComponent(selectedId)}`, { method: "PUT", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ retention_days: days }), cache: "no-store" });
      const updated = await responseData(response) as { retention_days?: number; max_retention_days?: number };
      setRetentionDays(updated.retention_days || days);
      if (updated.max_retention_days) setMaxRetentionDays(updated.max_retention_days);
      setRangeStart(""); setRangeEnd("");
      const location = await responseData(await fetch(`${prefix}/locations?device_id=${encodeURIComponent(selectedId)}&limit=200`, { cache: "no-store" })) as LocationResponse;
      if (!Array.isArray(location.items)) throw new Error("Invalid location response returned by the service.");
      setReport(location); setHistoryItems(location.items); setHistoryCursor(location.next_cursor || null);
      setRetentionDays(location.retention_days || updated.retention_days || days); setMaxRetentionDays(location.max_retention_days || updated.max_retention_days || maxRetentionDays);
      setPlaybackIndex(Math.max(0, location.items.length - 1)); setHistoryPagesLoaded(location.items.length ? 1 : 0); setHistoryDeleted(false);
    } catch (reason) { setHistoryError(reason instanceof Error ? reason.message : "Could not update retention."); }
    finally { setHistoryBusy(false); }
  }, [selectedId, mode, maxRetentionDays]);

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
    const timer = setInterval(() => setPlaybackIndex((index) => {
      if (index >= orderedHistory.length - 1) { setPlaying(false); return index; }
      return index + 1;
    }), 1200 / playbackSpeed);
    return () => clearInterval(timer);
  }, [playing, orderedHistory.length, playbackSpeed]);

  useEffect(() => {
    historyRequest.current?.abort();
    ++historyGeneration.current;
    setPlaying(false);
    setHistoryItems([]); setHistoryCursor(null); setHistoryError(""); setPlaybackIndex(0);
  }, [selectedId]);

  useEffect(() => {
    const key = `${selectedId}:${rangeStart}:${rangeEnd}`;
    if (!historyOnly || !selectedId || !historyCursor || historyBusy || autoHistoryKey.current === key) return;
    autoHistoryKey.current = key;
    void loadHistory(true);
  }, [historyOnly, selectedId, rangeStart, rangeEnd, historyCursor, historyBusy, loadHistory]);

  useEffect(() => {
    const savedTheme = window.localStorage.getItem("traceback-dashboard-theme");
    if (savedTheme === "light" || savedTheme === "dark") setTheme(savedTheme);
  }, []);

  useEffect(() => {
    window.localStorage.setItem("traceback-dashboard-theme", theme);
  }, [theme]);

  useEffect(() => {
    addressRequest.current?.abort();
    setAddressResult(null); setAddressError(""); setAddressBusy(false);
  }, [selectedId]);

  useEffect(() => {
    void refresh();
    const tick = setInterval(() => setClock(Date.now()), 15_000);
    const resumed = () => { if (document.visibilityState === "visible") void refresh(); };
    const offline = () => { ++generation.current; inflight.current?.abort(); setReport(null); setHistoryItems([]); setHistoryCursor(null); setBusy(false); setError("Offline — reconnect this browser to check the saved report."); setHistoryError("Offline — reconnect this browser to check saved location history."); setHistoryBusy(false); setPlaying(false); };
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
    const canUseSocket = !baselineApi && mode === "owner" && !!configuredUrl;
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
    const pollTimer = setInterval(poll, 30_000);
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
  }, [signedIn, selectedId, mode, refresh, baselineApi]);

  async function signOut() {
    ++generation.current; inflight.current?.abort(); setReport(null); setHistoryItems([]); setHistoryCursor(null); setBusy(true);
    try {
      await fetch(mode === "qa" ? "/api/qa/logout" : "/api/auth/logout", { method: "POST", cache: "no-store" });
    } finally { window.location.assign("/login"); }
  }

  const latest = report?.items[0];
  const selectedHistoryPoint = orderedHistory[playbackIndex];
  const selectedMapPoint = useMemo(() => selectedHistoryPoint ? { latitude: selectedHistoryPoint.latitude, longitude: selectedHistoryPoint.longitude, accuracy_m: selectedHistoryPoint.accuracy_m, observed_at: selectedHistoryPoint.observed_at } : null, [selectedHistoryPoint]);
  const mapPoint = selectedMapPoint || (latest ? { latitude: latest.latitude, longitude: latest.longitude, accuracy_m: latest.accuracy_m, observed_at: latest.observed_at } : null);
  const telemetry = report?.latest_telemetry;
  const connectionStatus = report?.connection_status ?? (telemetry?.fresh ? "online" : telemetry ? "stale" : "unknown");
  const lastContact = report?.last_contact_at || telemetry?.received_at;
  const serverNow = (report?.server_time ? Date.parse(report.server_time) : receipt.current) + Math.max(0, clock - receipt.current);
  const recent = !!latest?.fresh && serverNow - Date.parse(latest.observed_at) <= (report?.stale_after_seconds ?? 900) * 1000;
  const deviceName = devices.find((device) => device.id === selectedId)?.label;
  const selectedPlatform = devices.find((device) => device.id === selectedId)?.platform || "unknown";
  const addressPoint = selectedHistoryPoint || latest || null;
  const addressKey = addressPoint ? `${selectedId}:${addressPoint.latitude}:${addressPoint.longitude}:${addressPoint.observed_at}` : "";
  const getAddress = async () => {
    if (!addressPoint?.id || !addressKey || addressBusy || mode !== "owner") return;
    const controller = new AbortController();
    addressRequest.current?.abort(); addressRequest.current = controller;
    setAddressBusy(true); setAddressError("");
    try {
      const params = new URLSearchParams({ device_id: selectedId, location_id: addressPoint.id });
      const response = await fetch(`/api/locations/address?${params}`, { cache: "no-store", signal: controller.signal });
      const data = await response.json().catch(() => ({})) as { address?: unknown; attribution?: unknown; provider?: unknown; detail?: { message?: string } | string; error?: string };
      if (!response.ok) throw new Error(data.error || (typeof data.detail === "object" ? data.detail?.message : data.detail) || "Address lookup is unavailable right now.");
      if (!controller.signal.aborted && typeof data.address === "string" && data.address.trim()) setAddressResult({ key: addressKey, value: data.address, attribution: typeof data.attribution === "string" ? data.attribution : "Map data attribution unavailable", provider: typeof data.provider === "string" ? data.provider : "Configured geocoder" });
      else if (!controller.signal.aborted) setAddressError("No nearby address was found for this report.");
    } catch (reason) {
      if (!controller.signal.aborted) setAddressError(reason instanceof Error ? reason.message : "Address lookup is unavailable right now.");
    } finally { if (!controller.signal.aborted) setAddressBusy(false); }
  };

  const applyQuickRange = (range: "today" | "24h" | 1 | 3 | 7 | "retained") => {
    const end = new Date();
    const retention = Math.max(1, Math.min(retentionDays, maxRetentionDays));
    const start = new Date(end);
    if (range === "today") {
      start.setHours(0, 0, 0, 0);
      const cutoff = new Date(end.getTime() - retention * 24 * 60 * 60 * 1000);
      if (start < cutoff) start.setTime(cutoff.getTime());
    } else {
      const hours = range === "24h" ? 24 : range === "retained" ? retention * 24 : Math.min(range, retention) * 24;
      start.setTime(end.getTime() - hours * 60 * 60 * 1000);
    }
    const startInput = localDateTimeInput(start);
    const endInput = localDateTimeInput(end);
    setRangeStart(startInput); setRangeEnd(endInput);
    void loadHistory(false, { start: startInput, end: endInput });
  };

  function historyControls() {
    return <>
      {baselineApi && <p className={styles.muted} role="status">This server provides its most recent saved fixes only. Date filters, retention changes, deletion, and older-page loading are unavailable on this API release.</p>}
      {!baselineApi && <><div className={styles.historyQuickFilters} role="group" aria-label="Quick date filters">
        <button type="button" onClick={() => applyQuickRange("today")} disabled={historyBusy || busy}>Today</button>
        <button type="button" onClick={() => applyQuickRange("24h")} disabled={historyBusy || busy}>24 hours</button>
        <button type="button" onClick={() => applyQuickRange(3)} disabled={historyBusy || busy || retentionDays < 3}>3 days</button>
        <button type="button" onClick={() => applyQuickRange(7)} disabled={historyBusy || busy || retentionDays < 7 || maxRetentionDays < 7}>7 days</button>
        <button type="button" onClick={() => applyQuickRange("retained")} disabled={historyBusy || busy}>All retained</button>
      </div>
      <div className={styles.historyFilters}>
        <label>From<input type="datetime-local" value={rangeStart} onChange={(event) => setRangeStart(event.target.value)} /></label>
        <label>To<input type="datetime-local" value={rangeEnd} onChange={(event) => setRangeEnd(event.target.value)} /></label>
        <button className={styles.secondaryButton} onClick={() => void loadHistory(false)} disabled={historyBusy || busy}>{historyBusy || busy ? "Loading…" : "Apply range"}</button>
      </div>
      <div className={styles.historySettings}>
        <label>Keep location history<select value={retentionDays} onChange={(event) => void updateRetention(Number(event.target.value))} disabled={historyBusy || busy}>{[1, 3, 7].filter((days) => days <= maxRetentionDays).map((days) => <option value={days} key={days}>{days} {days === 1 ? "day" : "days"}</option>)}</select></label>
        <button className={styles.dangerButton} onClick={() => void deleteHistory()} disabled={historyBusy || busy}>Delete this device’s history</button>
      </div></>}
      {historyError && !(historyOnly && error) && historyError !== error && <div role="alert" className={styles.error}>{historyError}</div>}
      {(historyBusy || busy) && orderedHistory.length === 0 && <div className={styles.empty} role="status"><strong>Loading location history…</strong><span>Fetching only server-saved reports for this selected device.</span></div>}
      {!historyBusy && !busy && orderedHistory.length === 0 ? <div className={styles.empty}><strong>{historyDeleted ? "History deleted" : "No saved fixes in this range"}</strong><span>{historyDeleted ? "Saved server history was deleted. New reports can appear after the owner enables location consent." : "Only locations received by the server appear here. A phone-only preview is not part of account history."}</span></div> : orderedHistory.length > 0 && <>
        <div className={styles.selectedFix} aria-live="polite">
          <div><span className={styles.panelEyebrow}>SELECTED SERVER FIX</span><strong>{readableTime(selectedHistoryPoint?.observed_at)}</strong><span>Accuracy ±{Math.round(selectedHistoryPoint?.accuracy_m ?? 0)} m · Fix {playbackIndex + 1} of {orderedHistory.length}</span><small>Received by server {readableTime(selectedHistoryPoint?.received_at)}</small></div>
          {historyOnly && mode === "owner" && !baselineApi && selectedHistoryPoint?.id && <div className={styles.historyAddress}>
            {addressResult?.key === addressKey ? <><strong>{addressResult.value}</strong><small>{addressResult.attribution} · {new URL(addressResult.provider).hostname}</small></> : <button type="button" className={styles.secondaryButton} onClick={() => void getAddress()} disabled={addressBusy}>{addressBusy ? "Looking up address…" : "Look up this fix’s address"}</button>}
            <small>Address lookup sends this selected saved point to the configured provider. The returned feature may be approximate.</small>
            {addressError && <span role="status" className={styles.addressError}>{addressError}</span>}
          </div>}
          {historyOnly && mode === "qa" && <span className={styles.addressError}>Address lookup is disabled for isolated QA data.</span>}
        </div>
        <div className={styles.playback}>
          <button className={styles.secondaryButton} onClick={() => { setPlaying(false); setPlaybackIndex((index) => Math.max(0, index - 1)); }} disabled={playbackIndex <= 0}>Previous fix</button>
          <button className={styles.primaryButton} onClick={() => {
            if (playing) { setPlaying(false); return; }
            if (playbackIndex >= orderedHistory.length - 1) setPlaybackIndex(0);
            setPlaying(true);
          }} disabled={orderedHistory.length < 2 || historyBusy}>{playing ? "Pause playback" : "Play recorded fixes"}</button>
          <button className={styles.secondaryButton} onClick={() => { setPlaying(false); setPlaybackIndex((index) => Math.min(orderedHistory.length - 1, index + 1)); }} disabled={playbackIndex >= orderedHistory.length - 1}>Next fix</button>
          <div className={styles.speedControls} role="group" aria-label="Playback speed">
            {([1, 2, 5] as const).map((speed) => <button type="button" key={speed} aria-pressed={playbackSpeed === speed} onClick={() => setPlaybackSpeed(speed)}>{speed}x</button>)}
          </div>
        </div>
        <label className={styles.playbackSlider}>Playback position<input aria-label="Playback position" type="range" min={0} max={Math.max(0, orderedHistory.length - 1)} step={1} value={Math.min(playbackIndex, Math.max(0, orderedHistory.length - 1))} onChange={(event) => { setPlaying(false); setPlaybackIndex(Number(event.target.value)); }} disabled={orderedHistory.length < 2 || historyBusy} /><span><time>{readableTime(orderedHistory[0]?.observed_at)}</time><time>{readableTime(orderedHistory[orderedHistory.length - 1]?.observed_at)}</time></span></label>
        <div className={styles.historyTimeline} aria-label="Recorded location timeline">
          <h2>Recorded fixes</h2>
          {orderedHistory.map((point, index) => <button type="button" className={`${styles.timelineItem} ${playbackIndex === index ? styles.timelineSelected : ""}`} key={point.id || `${point.observed_at}-${point.latitude}`} onClick={() => { setPlaying(false); setPlaybackIndex(index); }} aria-current={playbackIndex === index ? "true" : undefined}>
            <span className={styles.timelineDot} aria-hidden="true" />
            <span className={styles.timelineMain}><strong>{readableTime(point.observed_at)}</strong><small>{point.source || "Reported location"} · received {readableTime(point.received_at)}</small></span>
            <span className={styles.accuracyBadge}>±{Math.round(point.accuracy_m)} m</span>
          </button>)}
        </div>
        {!baselineApi && historyCursor && <button className={styles.secondaryButton} onClick={() => void loadHistory(true)} disabled={historyBusy}>{historyBusy ? `Loading page ${historyPagesLoaded + 1}…` : `Load older fixes (${historyCount}+ loaded)`}</button>}
      </>}
    </>;
  }

  const historyCount = orderedHistory.length.toLocaleString();
  const historyCountLabel = baselineApi ? `${historyCount} recent recorded ${orderedHistory.length === 1 ? "location" : "locations"}` : historyCursor ? `At least ${historyCount} recorded locations` : `${historyCount} recorded ${orderedHistory.length === 1 ? "location" : "locations"}`;

  const historyPanel = devices.length > 0 && selectedId ? <section id="location-history" className={historyOnly ? styles.historyPage : styles.historyWorkspace} aria-labelledby="history-title">
    <div className={styles.historyHeading}>
      <div>
        <span className={styles.panelEyebrow}>LOCATION &amp; EVIDENCE</span>
        <h1 id="history-title">Location history</h1>
        <p>Recorded server fixes only. Playback visits reported points; the connector is a visual aid, not a verified route.</p>
      </div>
      {historyOnly && <label className={styles.historyDeviceSelect}>Device<select value={selectedId} onChange={(event) => { selected.current = event.target.value; setSelectedId(event.target.value); void refresh(); }}>{devices.map((device) => <option key={device.id} value={device.id}>{device.label} · {device.platform}</option>)}</select></label>}
    </div>
    {historyOnly ? <div className={styles.historyPageGrid}>
      <div className={styles.historyMapPanel}>
        {selectedMapPoint && !error && !busy ? <OwnerRecoveryMap key={`history-map-${selectedId}`} point={selectedMapPoint} history={orderedHistory} fullscreen /> : <div className={styles.historyMapEmpty}><strong>{busy ? "Loading recorded locations" : error ? "History map unavailable" : "No recorded locations"}</strong><span>{busy ? "The map will show only authorized server reports." : error || "A map point appears after a consented location report reaches the server."}</span></div>}
      </div>
      <div className={styles.historyCard}>
        <div className={styles.historyStats}><strong>{historyCountLabel}</strong><span>{baselineApi ? "Most recent server reports" : historyBusy ? `Loading history · ${historyPagesLoaded} page${historyPagesLoaded === 1 ? "" : "s"} read` : `Retention: ${retentionDays} day${retentionDays === 1 ? "" : "s"}`}</span></div>
        {historyControls()}
      </div>
    </div> : <div className={styles.historyCard}>
      <div className={styles.historyStats}><strong>{historyCountLabel}</strong><span>{baselineApi ? "Most recent server reports" : historyBusy ? `Loading history · ${historyPagesLoaded} page${historyPagesLoaded === 1 ? "" : "s"} read` : `Retention: ${retentionDays} day${retentionDays === 1 ? "" : "s"}`}</span></div>
      {historyControls()}
    </div>}
    {historyOnly && mode === "owner" && !baselineApi && <OwnerRecoveryCommands key={`history-commands-${selectedId}`} deviceId={selectedId} platform={selectedPlatform} />}
  </section> : null;
  const historyAccess = !signedIn ? <section className={styles.historyPage}><div className={styles.historyHeading}><div><span className={styles.panelEyebrow}>OWNER-AUTHORIZED RECOVERY</span><h1>Location history</h1><p>Sign in with the account that owns the registered device. Only server-saved reports are shown.</p></div></div><section className={styles.card}>{busy ? <div className={styles.empty} role="status">Checking your session…</div> : <><h2>Sign in to continue</h2><p className={styles.muted}>{error || "Sign in as the owner to view location history."}</p><div className={styles.actions}><Link className={styles.primaryLink} href="/login">Sign in</Link></div></>}</section></section> : historyPanel || <section className={styles.historyPage}><div className={styles.historyHeading}><div><span className={styles.panelEyebrow}>LOCATION &amp; EVIDENCE</span><h1>Location history</h1><p>History appears after a phone is registered to this account and sends consented reports.</p></div></div><div className={styles.empty}><strong>{busy ? "Loading registered devices…" : error ? "History unavailable" : "No registered devices"}</strong><span>{busy ? "Checking owner-authorized devices." : error || "Register a phone in the Android app to review server-saved reports."}</span></div></section>;

  return <main className={styles.page} data-theme={theme}>
    <header className={styles.header}>
      <Link href="/" className={styles.brand}>TraceBack <span>AI</span></Link>
      <div className={styles.headerRight}>
        {signedIn && <button className={styles.themeButton} type="button" onClick={() => setTheme((current) => current === "light" ? "dark" : "light")} aria-label={`Switch to ${theme === "light" ? "dark" : "light"} theme`}>{theme === "light" ? "Dark theme" : "Light theme"}</button>}
        {signedIn && <Link className={styles.secondaryLink} href={historyOnly ? "/location" : "/history"}>{historyOnly ? "Find phone" : "Location history"}</Link>}
        <span className={styles.badge}>{realtimeStatus === "connected" ? "REAL-TIME CHANNEL" : realtimeStatus === "offline" ? "OFFLINE" : "POLLING"}</span>
        {signedIn && <button className={styles.signout} onClick={signOut} disabled={busy}>Sign out</button>}
      </div>
    </header>
    {historyOnly ? historyAccess : !signedIn ? <>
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
          {devices.length === 0 ? <div className={styles.empty}><strong>No registered devices</strong><span>Signing in does not enroll a phone. Verify phone ownership and register the device in the Android app; local-only phone locations do not sync to this page.</span><Link className={styles.primaryLink} href="/download">Get TraceBack for Android</Link></div> : <>
            <label className={styles.selectLabel}>Device<select value={selectedId} onChange={(event) => { selected.current = event.target.value; setSelectedId(event.target.value); void refresh(); }}>{devices.map((device) => <option key={device.id} value={device.id}>{device.label} · {device.platform}</option>)}</select></label>
            <div className={styles.deviceIdentity}>
              <div className={styles.deviceIcon} aria-hidden="true">▯</div>
              <div className={styles.deviceIdentityText}><h2>{deviceName || "Selected device"}</h2><span>{selectedPlatform}</span></div>
              <span className={styles.onThisDevice}>Registered</span>
            </div>
            {error && <div role="alert" className={styles.error}>{denied && <strong>Location access paused — </strong>}{error}</div>}
            {denied && <div className={styles.empty}>
              <strong>Restore sharing from the enrolled phone</strong>
              <span>Open TraceBack → Recovery → Locate a device. Tap “Record location consent.” If Android location access is off, restore it in Android settings, then start cloud location reporting. Refresh this page after the phone confirms a new report.</span>
              {deniedCode && deniedCode !== "location_consent_required" && deniedCode !== "location_permission_required" && <span>For other access errors, sign out and back in with the owner account, then refresh.</span>}
            </div>}
            {busy ? <div className={styles.empty}>Loading saved report…</div> : error ? <div className={styles.empty}>Location details are hidden until the server verifies access again.</div> : !latest ? <div className={styles.empty}><strong>{historyDeleted ? "No server-saved location" : "Not synced"}</strong><span>{historyDeleted ? "No saved location is available for this device." : "No location has reached the server. A point stored only on the phone cannot be viewed here."}</span></div> : <>
              <div className={styles.lastSeenBlock}>
                <div className={styles.lastSeenLabel}>{recent ? "Last update" : "Last seen"}</div>
                <strong>{readableTime(latest.observed_at)}</strong>
                <span>Accuracy ±{Math.round(latest.accuracy_m)} m</span>
                <span className={styles.coordinates}>{latest.latitude.toFixed(6)}, {latest.longitude.toFixed(6)}</span>
              </div>
              <div className={styles.details}>
                <div><span>Server received</span><strong>{readableTime(latest.received_at)}</strong></div>
                <div><span>Source</span><strong>{latest.source || "Not reported"}</strong></div>
                <div><span>Connection</span><strong className={`${styles.connectionState} ${connectionStatus === "online" ? styles.connectionOnline : connectionStatus === "stale" ? styles.connectionStale : ""}`}>{connectionStatus === "online" ? "Online at last contact" : connectionStatus === "stale" ? "No recent device sync" : "No contact reported"}{lastContact ? ` · ${readableTime(lastContact)}` : ""}</strong></div>
                <div><span>Battery at report</span><strong>{telemetry?.battery_percent == null ? "Not reported" : <>{telemetry.battery_percent}%{telemetry.fresh ? "" : " · older report"}</>}{telemetry?.charging == null ? "" : telemetry.charging ? " · ⚡ Charging" : " · Not charging"}</strong></div>
                <div><span>Network at report</span><strong>{!telemetry || telemetry.network_type === "unknown" ? "Not reported" : telemetry.network_type === "offline" ? "Phone reported offline" : telemetry.network_type}</strong></div>
              </div>
              {!baselineApi && <div className={styles.addressCard}>
                <div><strong>Nearby address</strong><span>Optional lookup for the selected saved point.</span></div>
                {addressResult?.key === addressKey ? <><p>{addressResult.value}</p><small>{addressResult.attribution} · {new URL(addressResult.provider).hostname}</small></> : mode === "qa" ? <span className={styles.addressError}>Address lookup is disabled for isolated QA data.</span> : <button type="button" className={styles.secondaryButton} onClick={() => void getAddress()} disabled={addressBusy || !addressPoint?.id}>{addressBusy ? "Looking up…" : "Show nearby address"}</button>}
                {addressError && <span role="status" className={styles.addressError}>{addressError}</span>}
                {mode !== "qa" && <small>Only when you choose lookup, TraceBack resolves this selected saved point through its configured geocoder. Coordinates are sent to that provider; results describe the nearest mapped feature and can be approximate.</small>}
              </div>}
              {addressPoint && <div className={styles.quickActions}>
                <a className={styles.secondaryButton} href={`https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(`${addressPoint.latitude},${addressPoint.longitude}`)}`} target="_blank" rel="noreferrer">Get directions</a>
                <small>Opens Google Maps and shares this selected saved point with Google.</small>
              </div>}
              <p className={styles.muted}>This is the phone’s last authorized report, not proof it is online now. The map pin marks the observation; its circle shows reported accuracy.</p>
            </>}
            {mode === "owner" && selectedId && (baselineApi ? <p className={styles.muted} role="status">Remote controls, address lookup, and advanced recovery tools are unavailable on this server release.</p> : <OwnerRecoveryCommands key={`commands-${selectedId}`} deviceId={selectedId} platform={selectedPlatform} />)}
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
      {!baselineApi && devices.length > 0 && selectedId && <section className={styles.belowPanels}>
        {mode === "owner" && <OwnerRecoveryAssistant key={`assistant-${selectedId}`} deviceId={selectedId} />}
        {mode === "owner" && <SafeZoneManager key={`zones-${selectedId}`} deviceId={selectedId} lastLocation={latest ? { latitude: latest.latitude, longitude: latest.longitude } : null} />}
      </section>}
      {historyPanel}
    </>}
    <footer className={styles.footer}>Owner-authorized saved reports · A normal app cannot report after removal, reset or power-off.</footer>
  </main>;
}
