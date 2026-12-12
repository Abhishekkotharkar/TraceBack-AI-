# OSIRIS integration audit

## Reference checkout

- Repository: [simplifaisoul/osiris](https://github.com/simplifaisoul/osiris)
- Read-only reference checkout: `%TEMP%\traceback-osiris-reference` (outside the TraceBack repository; not committed)
- Inspected HEAD: `ad6ab87f2f91354e85913306d237d44a7d652c5b`
- Repository license: MIT. Preserve its copyright/permission text if copying substantial source.

## Relevant source and dependency tree

- `src/components/OsirisMap.tsx` is a roughly 3,970-line client component importing MapLibre and many OSIRIS-specific systems: aircraft, satellites, CCTV, conflict/news, cybersecurity and OSINT layers, terrain/LiDAR, transit, live cloud/wind, drawing, popups, camera previews, and AI highlight/assist modules. It is not a standalone recovery map.
- `src/components/MapControls.tsx` depends on Framer Motion, Lucide, and `src/lib/map-camera-controls.ts`; controls are tied to OSIRIS's styling and camera state.
- Supporting modules include `src/lib/map-projection.ts`, `map-palette.ts`, `map-popup.ts`, `map-camera-controls.ts`, `map-terrain.ts`, and numerous feed/OSINT layer modules. They are not required for a single owner point and accuracy polygon.
- OSIRIS pins `maplibre-gl` 6.7.0 and also includes `react-map-gl` 8.1.1. Its app uses Next.js 16, React 19, Framer Motion, Three.js, ONNX Runtime, live data feeds, and other packages. TraceBack uses Next.js 15.5.29 and React 18.3.1. Importing the OSIRIS component/dependency tree would introduce unnecessary functionality and framework/dependency drift.

## Reusable ideas

- Initialize MapLibre only in a browser component and destroy the map/listeners on unmount.
- Store marker/accuracy data in GeoJSON and use explicit sources/layers.
- Use built-in navigation/fullscreen/scale controls and preserve attribution.
- Treat the camera view as map-provider-visible metadata.

No OSIRIS implementation file is imported or copied into TraceBack. The Recovery Intelligence Engine uses a small TraceBack-owned component and the MapLibre GL JS package. This avoids carrying OSINT data layers, polling, surveillance sources, AI, scanning, or map-provider proxy code into the owner recovery app.

## Excluded OSIRIS modules

Do not import the OSIRIS feeds or controls for aircraft, ships, satellite tracking, CCTV, conflict, news, weather, fires, cyber scanning, sanctions, crypto tracing, Telegram, AI prediction, camera previews, ArcGIS/LiDAR/terrain, or its OSINT APIs. They are unrelated to consented recovery and would expand privacy, licensing, attack surface and third-party data disclosures.
