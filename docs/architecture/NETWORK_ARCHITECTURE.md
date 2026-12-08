# Network architecture

Expose HTTPS through Nginx only. Route each Next.js surface and /api/v1 to the appropriate application, using distinct origins for privileged surfaces and narrow CORS allowlists. Production PostgreSQL and Redis have no public ingress.

Keep application and worker credentials separate. Restrict egress to approved provider endpoints where feasible; use timeouts, bounded retries, TLS verification, and SSRF-resistant URL handling. Uploaded evidence is not fetched from arbitrary user-supplied URLs.

Use secure host-only cookies and CSRF defense for browser sessions. Mobile clients use short-lived bearer tokens plus installation proof for device-origin operations. WebSocket handshakes validate origin and session, then authorize every subscription and subsequent delivery.

Rate limiting is layered: edge IP controls reduce load; application subject/device/purpose controls enforce policy. See [rate limiting](../backend/RATE_LIMITING.md), [API security](../security/API_SECURITY.md), and [deployment](../devops/DEPLOYMENT.md).
