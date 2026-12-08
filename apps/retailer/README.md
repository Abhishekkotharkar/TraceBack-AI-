# Retailer portal

The retailer interface is implemented at [`apps/web/app/retailer`](../web/app/retailer/page.tsx) and documented in [`docs/web/RETAILER_PORTAL.md`](../../docs/web/RETAILER_PORTAL.md). It uses same-origin BFF routes for pending retailer applications and owner-authorized device checks. The app does not simulate a successful check when the API is unavailable.

Retailer approval is a manual internal review. The current status token is owner-issued, single-use and time-limited. Results do not include owner identity/location and do not claim clean title. No government, business-registry, CEIR, or telecom integration is configured.
