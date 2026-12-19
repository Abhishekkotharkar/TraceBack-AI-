"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import styles from "./owner-recovery-map.module.css";

export type RecoveryMapPoint = {
  latitude: number;
  longitude: number;
  accuracy_m: number;
  observed_at?: string;
};

type MapState = "idle" | "loading" | "ready" | "error";

const LIGHT_STYLE_URL = process.env.NEXT_PUBLIC_TRACEBACK_MAP_STYLE_LIGHT || "https://tiles.openfreemap.org/styles/liberty";
const DARK_STYLE_URL = process.env.NEXT_PUBLIC_TRACEBACK_MAP_STYLE_DARK || "https://tiles.openfreemap.org/styles/dark";
const PROVIDER_NAME = process.env.NEXT_PUBLIC_TRACEBACK_MAP_PROVIDER_NAME || "OpenFreeMap";

function validHttpsStyleUrl(value: string) {
  try { return new URL(value).protocol === "https:"; }
  catch { return false; }
}

function pointFeature(point: RecoveryMapPoint) {
  return {
    type: "Feature" as const,
    properties: { role: "device-location" },
    geometry: { type: "Point" as const, coordinates: [point.longitude, point.latitude] as [number, number] },
  };
}

function historyFeatures(points: RecoveryMapPoint[]) {
  const ordered = [...points].filter((point) => Number.isFinite(point.latitude) && Number.isFinite(point.longitude))
    .sort((a, b) => Date.parse(a.observed_at || "") - Date.parse(b.observed_at || ""));
  const features: GeoJSON.Feature[] = ordered.map((point, index) => ({
    type: "Feature", properties: { role: ordered.length === 1 ? "last-known" : index === 0 ? "first-recorded" : index === ordered.length - 1 ? "last-known" : "recorded-fix" },
    geometry: { type: "Point", coordinates: [point.longitude, point.latitude] },
  }));
  if (ordered.length > 1) features.unshift({
    type: "Feature", properties: { role: "visual-connector" },
    geometry: { type: "LineString", coordinates: ordered.map((item) => [item.longitude, item.latitude]) },
  });
  return { type: "FeatureCollection" as const, features };
}

function accuracyFeature(point: RecoveryMapPoint) {
  const earthRadiusM = 6_371_008.8;
  const radiusM = Math.max(1, Math.min(point.accuracy_m, 100_000));
  const angular = radiusM / earthRadiusM;
  const latitude = point.latitude * Math.PI / 180;
  const longitude = point.longitude * Math.PI / 180;
  const ring: [number, number][] = [];

  for (let bearing = 0; bearing <= 360; bearing += 7.5) {
    const bearingRad = bearing * Math.PI / 180;
    const nextLatitude = Math.asin(Math.sin(latitude) * Math.cos(angular) + Math.cos(latitude) * Math.sin(angular) * Math.cos(bearingRad));
    const nextLongitude = longitude + Math.atan2(Math.sin(bearingRad) * Math.sin(angular) * Math.cos(latitude), Math.cos(angular) - Math.sin(latitude) * Math.sin(nextLatitude));
    const normalizedLongitude = ((nextLongitude * 180 / Math.PI + 540) % 360) - 180;
    ring.push([normalizedLongitude, nextLatitude * 180 / Math.PI]);
  }

  return {
    type: "Feature" as const,
    properties: { role: "accuracy-area" },
    geometry: { type: "Polygon" as const, coordinates: [ring] },
  };
}

function mapBounds(point: RecoveryMapPoint): [[number, number], [number, number]] {
  const latDelta = Math.min(point.accuracy_m, 100_000) / 111_320;
  const lonScale = Math.max(Math.cos(point.latitude * Math.PI / 180), 0.01);
  const lonDelta = Math.min(180, Math.min(point.accuracy_m, 100_000) / (111_320 * lonScale));
  return [[point.longitude - lonDelta, Math.max(-85, point.latitude - latDelta)], [point.longitude + lonDelta, Math.min(85, point.latitude + latDelta)]];
}

export default function OwnerRecoveryMap({ point, history = [], fullscreen = false }: { point: RecoveryMapPoint; history?: RecoveryMapPoint[]; fullscreen?: boolean }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const mapRef = useRef<import("maplibre-gl").Map | null>(null);
  const pointRef = useRef(point);
  const historyRef = useRef(history);
  pointRef.current = point;
  historyRef.current = history;
  const tilesAllowed = true;
  const [retryGeneration, setRetryGeneration] = useState(0);
  const [theme, setTheme] = useState<"light" | "dark">("light");
  const [perspective, setPerspective] = useState(false);
  const [mapState, setMapState] = useState<MapState>("idle");
  const [mapError, setMapError] = useState("");
  const styleUrl = theme === "dark" ? DARK_STYLE_URL : LIGHT_STYLE_URL;
  const validPoint = Number.isFinite(point.latitude) && point.latitude >= -90 && point.latitude <= 90
    && Number.isFinite(point.longitude) && point.longitude >= -180 && point.longitude <= 180
    && Number.isFinite(point.accuracy_m) && point.accuracy_m >= 0;

  const focusSelectedDevice = useCallback(() => {
    const map = mapRef.current;
    if (!map || !validPoint) return;
    map.fitBounds(mapBounds(pointRef.current), { padding: 64, maxZoom: 17, duration: 450 });
  }, [validPoint]);

  useEffect(() => {
    if (!tilesAllowed || !containerRef.current || !validPoint) return;
    if (!validHttpsStyleUrl(styleUrl)) {
      setMapState("error");
      setMapError("The configured map style must use HTTPS.");
      return;
    }

    let cancelled = false;
    let map: import("maplibre-gl").Map | null = null;
    let styleLoaded = false;
    let loadTimer: ReturnType<typeof setTimeout> | undefined;
    let animationFrame: number | undefined;
    setMapState("loading");
    setMapError("");

    void import("maplibre-gl").then((maplibregl) => {
      if (cancelled || !containerRef.current) return;
      maplibregl.setWorkerUrl(new URL("maplibre-gl/dist/maplibre-gl-worker.mjs", import.meta.url).toString());
      map = new maplibregl.Map({
        container: containerRef.current,
        style: styleUrl,
        center: [pointRef.current.longitude, pointRef.current.latitude],
        zoom: 15,
        pitch: 0,
        attributionControl: { compact: false },
        cooperativeGestures: true,
        maxPitch: 60,
      });
      mapRef.current = map;
      map.addControl(new maplibregl.NavigationControl({ showCompass: true, showZoom: true, visualizePitch: true }), "top-right");
      map.addControl(new maplibregl.FullscreenControl(), "top-right");
      map.addControl(new maplibregl.ScaleControl({ unit: "metric" }), "bottom-left");

      const syncLocationLayers = () => {
        if (!map || cancelled) return;
        const currentPoint = pointRef.current;
        const accuracy = accuracyFeature(currentPoint);
        const location = pointFeature(currentPoint);
        const track = historyFeatures(historyRef.current);
        const accuracySource = map.getSource("traceback-accuracy") as import("maplibre-gl").GeoJSONSource | undefined;
        const locationSource = map.getSource("traceback-location") as import("maplibre-gl").GeoJSONSource | undefined;
        const historySource = map.getSource("traceback-history") as import("maplibre-gl").GeoJSONSource | undefined;
        if (accuracySource) accuracySource.setData(accuracy);
        else map.addSource("traceback-accuracy", { type: "geojson", data: accuracy });
        if (locationSource) locationSource.setData(location);
        else map.addSource("traceback-location", { type: "geojson", data: location });
        if (historySource) historySource.setData(track);
        else map.addSource("traceback-history", { type: "geojson", data: track });

        if (!map.getLayer("traceback-accuracy-fill")) map.addLayer({
          id: "traceback-accuracy-fill", type: "fill", source: "traceback-accuracy",
          paint: { "fill-color": "#3978f6", "fill-opacity": 0.16 },
        });
        if (!map.getLayer("traceback-accuracy-outline")) map.addLayer({
          id: "traceback-accuracy-outline", type: "line", source: "traceback-accuracy",
          paint: { "line-color": "#2466e8", "line-width": 2, "line-opacity": 0.72 },
        });
        if (!map.getLayer("traceback-location-halo")) map.addLayer({
          id: "traceback-location-halo", type: "circle", source: "traceback-location",
          paint: { "circle-radius": 15, "circle-color": "#3978f6", "circle-opacity": 0.2 },
        });
        if (!map.getLayer("traceback-location-point")) map.addLayer({
          id: "traceback-location-point", type: "circle", source: "traceback-location",
          paint: { "circle-radius": 7, "circle-color": "#2169e8", "circle-stroke-width": 3, "circle-stroke-color": "#ffffff" },
        });
        if (!map.getLayer("traceback-history-line")) map.addLayer({
          id: "traceback-history-line", type: "line", source: "traceback-history", filter: ["==", ["get", "role"], "visual-connector"],
          paint: { "line-color": "#118d91", "line-width": 3, "line-opacity": 0.7, "line-dasharray": [2, 2] },
        });
        if (!map.getLayer("traceback-history-points")) map.addLayer({
          id: "traceback-history-points", type: "circle", source: "traceback-history", filter: ["!", ["==", ["get", "role"], "visual-connector"]],
          paint: { "circle-radius": 5, "circle-color": ["match", ["get", "role"], "start", "#35a66f", "end", "#d85151", "#118d91"], "circle-stroke-width": 2, "circle-stroke-color": "#fff" },
        });
        if (!map.getLayer("traceback-history-labels")) map.addLayer({
          id: "traceback-history-labels", type: "symbol", source: "traceback-history", filter: ["in", ["get", "role"], ["literal", ["first-recorded", "last-known"]]],
          layout: { "text-field": ["case", ["==", ["get", "role"], "first-recorded"], "First recorded", "Last Known Location"], "text-offset": [0, 1.2], "text-size": 12 },
          paint: { "text-color": "#17313d", "text-halo-color": "#ffffff", "text-halo-width": 1.5 },
        });
      };

      map.on("style.load", () => {
        styleLoaded = true;
        syncLocationLayers();
        let lastFrame = 0;
        const animateMarker = (time: number) => {
          if (cancelled || !map || !map.getLayer("traceback-location-halo")) return;
          if (time - lastFrame >= 90) {
            const phase = (time % 1800) / 1800;
            map.setPaintProperty("traceback-location-halo", "circle-radius", 11 + phase * 15);
            map.setPaintProperty("traceback-location-halo", "circle-opacity", 0.30 * (1 - phase));
            lastFrame = time;
          }
          animationFrame = requestAnimationFrame(animateMarker);
        };
        if (!window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
          animationFrame = requestAnimationFrame(animateMarker);
        }
        if (loadTimer) clearTimeout(loadTimer);
        setMapState("ready");
      });
      map.on("error", () => {
        if (cancelled) return;
        if (!styleLoaded) {
          setMapState("error");
          setMapError("Map style could not be loaded. Your saved report details remain available below.");
        } else {
          setMapError("Some map tiles could not be loaded. Your saved report details remain available below.");
        }
      });
      loadTimer = setTimeout(() => {
        if (!cancelled && map?.isStyleLoaded() !== true) {
          setMapState("error");
          setMapError("The map did not finish loading. Check your connection and try again.");
        }
      }, 15_000);
    }).catch(() => {
      if (!cancelled) {
        setMapState("error");
        setMapError("Map rendering is unavailable in this browser. The saved report details remain available below.");
      }
    });

    return () => {
      cancelled = true;
      if (animationFrame !== undefined) cancelAnimationFrame(animationFrame);
      if (loadTimer) clearTimeout(loadTimer);
      map?.remove();
      if (mapRef.current === map) mapRef.current = null;
    };
  }, [tilesAllowed, retryGeneration, styleUrl, validPoint]);

  useEffect(() => {
    const map = mapRef.current;
    if (!map || mapState !== "ready" || !validPoint) return;
    (map.getSource("traceback-accuracy") as import("maplibre-gl").GeoJSONSource | undefined)?.setData(accuracyFeature(point));
    (map.getSource("traceback-location") as import("maplibre-gl").GeoJSONSource | undefined)?.setData(pointFeature(point));
    (map.getSource("traceback-history") as import("maplibre-gl").GeoJSONSource | undefined)?.setData(historyFeatures(history));
    map.easeTo({ center: [point.longitude, point.latitude], duration: 300 });
  }, [point, history, mapState, validPoint]);

  const coordinateDescription = useMemo(() => `${point.latitude.toFixed(5)}, ${point.longitude.toFixed(5)}`, [point.latitude, point.longitude]);

  useEffect(() => {
    const map = mapRef.current;
    if (map && mapState === "ready") map.easeTo({ pitch: perspective ? 45 : 0, duration: 300 });
  }, [perspective, mapState]);

  useEffect(() => {
    if (mapState === "ready" && !validPoint) {
      mapRef.current?.remove();
      mapRef.current = null;
      setMapState("error");
      setMapError("The server returned an invalid location report. No map marker was rendered.");
    }
  }, [mapState, validPoint]);

  if (!validPoint) return <div className={styles.error} role="status">The server returned an invalid location report. No map marker was rendered.</div>;

  return <section className={`${styles.shell} ${fullscreen ? styles.fullscreen : ""}`} aria-labelledby="recovery-map-title">
    <div className={styles.heading}>
      <div><h3 id="recovery-map-title">Saved device location</h3><p>{history.length === 1 ? "Last Known Location · one server-recorded observation; not a live fix." : "Only server-recorded fixes are shown. The dashed connector is a visual aid, not a verified route."}</p></div>
      <div className={styles.actions}>
        <button type="button" className={styles.controlButton} aria-label="Center on selected device" onClick={focusSelectedDevice}>Center device</button>
        <button type="button" className={styles.controlButton} aria-pressed={theme === "dark"} onClick={() => setTheme((current) => current === "light" ? "dark" : "light")}>{theme === "light" ? "Dark map" : "Light map"}</button>
        <button type="button" className={styles.controlButton} aria-pressed={perspective} onClick={() => setPerspective((current) => !current)}>{perspective ? "2D view" : "Tilt view"}</button>
      </div>
    </div>

    <div ref={containerRef} className={styles.map} role="application" aria-label={`Map showing the selected device's last server-reported location near ${coordinateDescription}`} />
    <p className={styles.providerNote}>Map tiles load automatically from {PROVIDER_NAME}. Tile requests reveal the viewed area and your browser&apos;s network address to the provider. TraceBack does not add your account or device ID to tile requests. The animated marker stays on the saved observation; its accuracy circle shows uncertainty, not an exact search boundary. Map imagery and attribution are provided by {PROVIDER_NAME}.</p>
    {mapState === "loading" && <div className={styles.status} role="status">Loading map…</div>}
    {mapState === "error" && <div className={styles.error} role="alert">{mapError || "The map is unavailable. Report time and accuracy remain available below."}<button type="button" onClick={() => { setMapError(""); setMapState("loading"); setRetryGeneration((generation) => generation + 1); }}>Try again</button></div>}
    {mapState === "ready" && mapError && <p className={styles.warning} role="status">{mapError}</p>}
    <p className={styles.providerNote}>The perspective control tilts the map; it does not add terrain elevation.</p>
  </section>;
}
