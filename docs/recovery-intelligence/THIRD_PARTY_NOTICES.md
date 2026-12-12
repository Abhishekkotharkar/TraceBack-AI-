# Recovery Intelligence Engine third-party notices

## OSIRIS reference

The inspected OSIRIS repository declares the MIT License. The reference clone is outside the project and no OSIRIS source is copied into TraceBack. If future work copies substantial source, carry forward the copyright and license notice and review all nested licenses separately.

## MapLibre GL JS

MapLibre GL JS is the map renderer; its package metadata declares BSD-3-Clause. Its package license is included in the installed dependency. Keep the package-lock version and license metadata in dependency review/SBOM work.

## OpenFreeMap styles and OpenStreetMap data

The initial light/dark style defaults use OpenFreeMap's public styles. Preserve the style-provided attribution (including OpenFreeMap/OpenMapTiles/OpenStreetMap contributors where provided). OpenFreeMap's public tile service has no TraceBack SLA. The provider can infer the viewed area from tile coordinates; its privacy policy describes its request/error logging. Show the map disclosure before loading external tiles and review the provider's current [privacy policy](https://openfreemap.org/privacy/), [service terms](https://openfreemap.org/), style attribution and availability before production.

## Configuration policy

`NEXT_PUBLIC_TRACEBACK_MAP_STYLE_LIGHT` and `NEXT_PUBLIC_TRACEBACK_MAP_STYLE_DARK` are public style URLs, not secrets. Do not place private API keys in these variables. A provider that requires secret credentials needs a separately reviewed server-side proxy or provider design; do not add a proxy by importing OSIRIS code.
