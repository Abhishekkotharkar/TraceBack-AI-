"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import styles from "./owner-recovery-viewer.module.css";

type SafeZone = { id: string; name: string; latitude: number; longitude: number; radius_m: number; enabled: boolean; notify_entry: boolean; notify_exit: boolean; monitoring_state: string; last_observed_at: string | null };
type Alert = { id: string; zone_id: string; zone_name: string; transition: "entry" | "exit"; observed_at: string; received_at: string; accuracy_m: number; distance_m: number; notification_queued: boolean };
type Geometry = { latitude: number; longitude: number; radius_m: number };

const styleUrl = process.env.NEXT_PUBLIC_TRACEBACK_MAP_STYLE_LIGHT || "https://tiles.openfreemap.org/styles/positron";
const provider = process.env.NEXT_PUBLIC_TRACEBACK_MAP_PROVIDER_NAME || "OpenFreeMap";

function circleFeature(circle: Geometry) {
  const ring: [number, number][] = [];
  const angular = circle.radius_m / 6_371_008.8;
  const latitude = circle.latitude * Math.PI / 180;
  const longitude = circle.longitude * Math.PI / 180;
  for (let bearing = 0; bearing <= 360; bearing += 6) {
    const theta = bearing * Math.PI / 180;
    const lat = Math.asin(Math.sin(latitude) * Math.cos(angular) + Math.cos(latitude) * Math.sin(angular) * Math.cos(theta));
    const lon = longitude + Math.atan2(Math.sin(theta) * Math.sin(angular) * Math.cos(latitude), Math.cos(angular) - Math.sin(latitude) * Math.sin(lat));
    ring.push([((lon * 180 / Math.PI + 540) % 360) - 180, lat * 180 / Math.PI]);
  }
  return { type: "Feature" as const, properties: {}, geometry: { type: "Polygon" as const, coordinates: [ring] } };
}

function pointFeature(latitude: number, longitude: number) {
  return { type: "Feature" as const, properties: {}, geometry: { type: "Point" as const, coordinates: [longitude, latitude] as [number, number] } };
}

export default function SafeZoneManager({ deviceId, lastLocation }: { deviceId: string; lastLocation: { latitude: number; longitude: number } | null }) {
  const mapContainer = useRef<HTMLDivElement>(null);
  const mapRef = useRef<import("maplibre-gl").Map | null>(null);
  const [zones, setZones] = useState<SafeZone[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [monitoringState, setMonitoringState] = useState("unknown");
  const [name, setName] = useState("Home");
  const [latitude, setLatitude] = useState("");
  const [longitude, setLongitude] = useState("");
  const [radius, setRadius] = useState(300);
  const [enabled, setEnabled] = useState(true);
  const [notifyEntry, setNotifyEntry] = useState(true);
  const [notifyExit, setNotifyExit] = useState(true);
  const [editing, setEditing] = useState<string | null>(null);
  const [tilesAllowed, setTilesAllowed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [mapReady, setMapReady] = useState(false);
  const selectedGeometry = useMemo<Geometry | null>(() => {
    const lat = Number(latitude), lon = Number(longitude);
    if (!latitude.trim() || !longitude.trim() || !Number.isFinite(lat) || !Number.isFinite(lon) || Math.abs(lat) > 90 || Math.abs(lon) > 180) return null;
    return { latitude: lat, longitude: lon, radius_m: radius };
  }, [latitude, longitude, radius]);
  const selectedRef = useRef<Geometry | null>(null);
  const locationRef = useRef(lastLocation);
  selectedRef.current = selectedGeometry;
  locationRef.current = lastLocation;

  const refresh = useCallback(async () => {
    if (!deviceId) return;
    setBusy(true); setError("");
    try {
      const [zonesResponse, alertsResponse] = await Promise.all([
        fetch(`/api/safe-zones?device_id=${encodeURIComponent(deviceId)}`, { cache: "no-store" }),
        fetch(`/api/geofence-alerts?device_id=${encodeURIComponent(deviceId)}&limit=50`, { cache: "no-store" }),
      ]);
      const zoneData = await zonesResponse.json();
      if (!zonesResponse.ok) throw new Error(zoneData.error || "Could not load safe zones.");
      setZones(zoneData.items || []); setMonitoringState(zoneData.monitoring_state || "unknown");
      const alertData = await alertsResponse.json();
      if (alertsResponse.ok) setAlerts(alertData.items || []);
      else if (alertsResponse.status === 403) setAlerts([]);
      else throw new Error(alertData.error || "Could not load geofence alert history.");
    } catch (reason) { setZones([]); setAlerts([]); setError(reason instanceof Error ? reason.message : "Could not load safe zones."); }
    finally { setBusy(false); }
  }, [deviceId]);

  useEffect(() => { void refresh(); setEditing(null); setMessage(""); }, [refresh]);

  useEffect(() => {
    if (!tilesAllowed || !mapContainer.current || mapRef.current) return;
    let cancelled = false;
    let map: import("maplibre-gl").Map | null = null;
    void import("maplibre-gl").then((maplibregl) => {
      if (cancelled || !mapContainer.current) return;
      const parsedStyleUrl = new URL(styleUrl);
      if (parsedStyleUrl.protocol !== "https:") {
        throw new Error("The configured map style must use HTTPS.");
      }
      const initial = selectedRef.current ?? locationRef.current;
      if (!initial) { setError("Enter the safe-zone coordinates before loading the map."); return; }
      maplibregl.setWorkerUrl(new URL("maplibre-gl/dist/maplibre-gl-worker.mjs", import.meta.url).toString());
      map = new maplibregl.Map({ container: mapContainer.current, style: styleUrl, center: [initial.longitude, initial.latitude], zoom: 13, attributionControl: { compact: false }, cooperativeGestures: true });
      mapRef.current = map;
      map.addControl(new maplibregl.NavigationControl({ showCompass: true, showZoom: true }), "top-right");
      map.on("load", () => {
        if (!map || cancelled) return;
        map.addSource("traceback-safe-zone", { type: "geojson", data: { type: "FeatureCollection", features: [] } });
        map.addLayer({ id: "traceback-safe-zone-fill", type: "fill", source: "traceback-safe-zone", filter: ["==", ["geometry-type"], "Polygon"], paint: { "fill-color": "#168c90", "fill-opacity": 0.18 } });
        map.addLayer({ id: "traceback-safe-zone-outline", type: "line", source: "traceback-safe-zone", filter: ["==", ["geometry-type"], "Polygon"], paint: { "line-color": "#087e83", "line-width": 2 } });
        map.addLayer({ id: "traceback-safe-zone-center", type: "circle", source: "traceback-safe-zone", filter: ["==", ["geometry-type"], "Point"], paint: { "circle-color": "#087e83", "circle-radius": 6, "circle-stroke-color": "#fff", "circle-stroke-width": 2 } });
        setMapReady(true);
      });
      map.on("click", (event) => {
        setLatitude(event.lngLat.lat.toFixed(6)); setLongitude(event.lngLat.lng.toFixed(6));
      });
      map.on("error", () => { if (!cancelled) setError("Map tiles could not be loaded. You can still set coordinates manually."); });
    }).catch((reason) => { if (!cancelled) setError(reason instanceof Error && reason.message.includes("HTTPS") ? reason.message : "Map selection is unavailable in this browser."); });
    return () => { cancelled = true; map?.remove(); if (mapRef.current === map) mapRef.current = null; setMapReady(false); };
  }, [tilesAllowed]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || !mapReady) return;
    const features: GeoJSON.Feature[] = zones.filter((zone) => zone.enabled).map((zone) => circleFeature({ latitude: zone.latitude, longitude: zone.longitude, radius_m: zone.radius_m }));
    if (selectedGeometry) { features.push(circleFeature(selectedGeometry)); features.push(pointFeature(selectedGeometry.latitude, selectedGeometry.longitude)); }
    const source = map.getSource("traceback-safe-zone") as import("maplibre-gl").GeoJSONSource | undefined;
    source?.setData({ type: "FeatureCollection", features });
  }, [zones, selectedGeometry, mapReady]);

  const startEdit = (zone: SafeZone) => {
    setEditing(zone.id); setName(zone.name); setLatitude(String(zone.latitude)); setLongitude(String(zone.longitude)); setRadius(zone.radius_m); setEnabled(zone.enabled); setNotifyEntry(zone.notify_entry); setNotifyExit(zone.notify_exit); setMessage("");
  };

  const clearForm = () => { setEditing(null); setName("Home"); setLatitude(""); setLongitude(""); setRadius(300); setEnabled(true); setNotifyEntry(true); setNotifyExit(true); };

  const save = async () => {
    if (!selectedGeometry) { setError("Choose the safe-zone center on the map or enter valid coordinates."); return; }
    setBusy(true); setError(""); setMessage("");
    try {
      const response = await fetch(`/api/safe-zones?device_id=${encodeURIComponent(deviceId)}${editing ? `&zone_id=${encodeURIComponent(editing)}` : ""}`, {
        method: editing ? "PUT" : "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, ...selectedGeometry, enabled, notify_entry: notifyEntry, notify_exit: notifyExit }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail?.message || data.error || "Could not save safe zone.");
      setMessage("Safe-zone settings saved."); clearForm(); await refresh();
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Could not save safe zone."); }
    finally { setBusy(false); }
  };

  const remove = async (zoneId: string) => {
    setBusy(true); setError(""); setMessage("");
    try {
      const response = await fetch(`/api/safe-zones?device_id=${encodeURIComponent(deviceId)}&zone_id=${encodeURIComponent(zoneId)}`, { method: "DELETE" });
      const data = await response.json(); if (!response.ok) throw new Error(data.detail?.message || data.error || "Could not delete safe zone.");
      if (editing === zoneId) clearForm(); setMessage("Safe zone deleted."); await refresh();
    } catch (reason) { setError(reason instanceof Error ? reason.message : "Could not delete safe zone."); }
    finally { setBusy(false); }
  };

  const locate = () => {
    if (!lastLocation) return;
    setLatitude(lastLocation.latitude.toFixed(6)); setLongitude(lastLocation.longitude.toFixed(6));
    mapRef.current?.easeTo({ center: [lastLocation.longitude, lastLocation.latitude], zoom: 15, duration: 350 });
  };

  if (!deviceId) return null;
  return <section className={styles.card} aria-busy={busy}>
    <div className={styles.cardHead}><div><h2>Safe zones</h2><p className={styles.muted}>Visible, owner-managed geofence alerts based on consented phone reports. This does not track continuously.</p></div><button className={styles.secondaryButton} onClick={() => void refresh()} disabled={busy}>Refresh</button></div>
    <div className={styles.empty}><strong>Monitoring: {monitoringState.replaceAll("_", " ")}</strong><span>Only fresh, sufficiently accurate reports can produce an entry or exit alert. Uncertain fixes are ignored.</span></div>
    {error && <div role="alert" className={styles.error}>{error}</div>}{message && <div role="status" className={styles.notice}>{message}</div>}
    <h3>Saved zones</h3>
    {zones.length === 0 ? <div className={styles.empty}>No safe zones configured.</div> : <div className={styles.history}>{zones.map((zone) => <div className={styles.historyRow} key={zone.id}><span><strong>{zone.name}</strong> · {zone.radius_m} m · {zone.enabled ? zone.monitoring_state.replaceAll("_", " ") : "disabled"}</span><span><button className={styles.textLink} onClick={() => startEdit(zone)} disabled={busy}>Edit</button> <button className={styles.textLink} onClick={() => void remove(zone.id)} disabled={busy}>Delete</button></span></div>)}</div>}
    <h3>{editing ? "Edit safe zone" : "Add safe zone"}</h3>
    <div className={styles.historyFilters}>
      <label>Zone name<input value={name} maxLength={64} onChange={(event) => setName(event.target.value)} /></label>
      <label>Latitude<input inputMode="decimal" value={latitude} onChange={(event) => setLatitude(event.target.value)} aria-label="Safe-zone latitude" /></label>
      <label>Longitude<input inputMode="decimal" value={longitude} onChange={(event) => setLongitude(event.target.value)} aria-label="Safe-zone longitude" /></label>
      <button className={styles.secondaryButton} onClick={locate} disabled={!lastLocation}>Center on last saved phone location</button>
    </div>
    <label className={styles.selectLabel}>Radius: {radius >= 1000 ? `${(radius / 1000).toFixed(radius % 1000 ? 1 : 0)} km` : `${radius} m`}<input type="range" min={100} max={50000} step={100} value={radius} onChange={(event) => setRadius(Number(event.target.value))} /></label>
    {!tilesAllowed ? <div className={styles.empty}><strong>Map privacy</strong><span>Loading map tiles sends the visible map area and ordinary network metadata, such as your IP address, to {provider}. No TraceBack account or device ID is sent in tile requests.</span><button className={styles.secondaryButton} onClick={() => { if (!selectedGeometry && !lastLocation) { setError("Enter valid coordinates before loading the map."); return; } setError(""); setTilesAllowed(true); }}>Load map for zone selection</button></div> : <div ref={mapContainer} aria-label="Click the map to select the safe-zone center" style={{ height: 320, border: "1px solid #d9e4e8", borderRadius: 14, overflow: "hidden" }} />}
    <p className={styles.muted}>Map tiles include their provider attribution. Click the map to set the center, or enter coordinates above.</p>
    <div className={styles.historyFilters}>
      <label><input type="checkbox" checked={enabled} onChange={(event) => setEnabled(event.target.checked)} /> Enable monitoring</label>
      <label><input type="checkbox" checked={notifyEntry} onChange={(event) => setNotifyEntry(event.target.checked)} /> Notify on entry</label>
      <label><input type="checkbox" checked={notifyExit} onChange={(event) => setNotifyExit(event.target.checked)} /> Notify on exit</label>
      <button className={styles.primaryButton} onClick={() => void save()} disabled={busy}>{busy ? "Saving…" : editing ? "Save changes" : "Add safe zone"}</button>
      {editing && <button className={styles.secondaryButton} onClick={clearForm} disabled={busy}>Cancel edit</button>}
    </div>
    <h3>Alert history</h3>
    {alerts.length === 0 ? <div className={styles.empty}>No geofence alerts are available. Active location consent and permission are required to view this history.</div> : <div className={styles.history}>{alerts.map((alert) => <div className={styles.historyRow} key={alert.id}><span><strong>{alert.zone_name}</strong> · {alert.transition === "entry" ? "Entered" : "Left"} · {new Date(alert.observed_at).toLocaleString()}</span><span>±{Math.round(alert.accuracy_m)} m{alert.notification_queued ? " · In-app alert queued" : " · Notification off"}</span></div>)}</div>}
  </section>;
}
