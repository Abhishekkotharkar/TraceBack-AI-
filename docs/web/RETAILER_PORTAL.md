# Retailer portal

The `/retailer` surface in `apps/web` now uses same-origin server routes to connect the signed-in account to the FastAPI retailer endpoints. The Next.js BFF forwards only allow-listed fields, requires the HttpOnly access cookie, enforces same-origin on writes, refreshes sessions using the rotating refresh cookie, disables caching, and leaves account/rate authorization to the API. The portal displays pending, verified, rejected, auth, validation, and unavailable states without substituting fake results.

## Current workflows

- Retailer application submits a business name; status remains `pending` until a privileged MFA-protected admin records an internal manual decision. No business registry or identity provider is integrated.
- A verified retailer enters a seller-issued single-use status token and one IMEI. The backend consumes a valid token, applies keyed private matching, and returns only match/status/message/referral ID. The portal does not show owner identity, location, prior ownership history, or exact recovery details.
- A flagged result can be referred to manual review. An unknown/no-report result is explicitly not proof of clean title. The portal is not a live location radar; BLE finding remains gated research.

The API returns authorization, validation and service-unavailable states without a synthetic successful result. The page requires a signed-in session. `apps/retailer` remains a documentation entry point to this shared Next.js surface, not a separate deployment. See [used-phone checks](../recovery/STOLEN_PHONE_RESALE.md), [API endpoints](../backend/API_ENDPOINTS.md), and TB-016/TB-018 in [requirements](../../REQUIREMENTS.md).
