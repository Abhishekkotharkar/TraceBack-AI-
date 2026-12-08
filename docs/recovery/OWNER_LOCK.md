# Registry owner lock

Owner lock means a registry reassignment safeguard: an active record cannot be reassigned without the approved transfer or dispute workflow. It is not an operating-system activation lock, screen lock, hardware disablement, or guarantee against resale.

The server enforces current owner/epoch and transaction version. A dispute can pause registry mutations while reviewed, but it cannot silently give a claimant tracking access. Provide an appeal route and evidence review so malicious claims do not permanently trap a buyer.

Keep UI language explicit: “registry transfer restricted” rather than “phone locked.” See [transfer](OWNERSHIP_TRANSFER.md), [resale checks](STOLEN_PHONE_RESALE.md), and TB-018 in [requirements](../../REQUIREMENTS.md).
# Smart Owner Lock and recovery boundary

Owner protection is an app-local gate for sensitive TraceBack screens and actions. When enabled, use platform biometric APIs and a locally verified PIN stored only through platform protected storage. A lock event must be explicit, accessible, rate-limited, and recoverable through account authentication; it does not lock the operating system.

Sensitive server actions still require server-side authentication and step-up checks. A local PIN or biometric result must never be treated as server authorization or device-ownership proof. Do not capture biometrics or store a biometric template. Recovery is through the account's enrolled factor or one-time backup recovery code, not a bypass or hidden reset.

An ordinary app cannot prevent hardware shutdown, recovery-mode access, app removal, or factory reset. Enterprise/manufacturer protections require a supported, authorized managed-device integration; no such system-level control is implemented in this phase.

See [canonical TB-047](../../REQUIREMENTS.md), [API authorization](../security/AUTHORIZATION.md), and [platform permission limits](../mobile/DEVICE_PERMISSIONS.md).
