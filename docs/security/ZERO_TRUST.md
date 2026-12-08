# Zero trust boundaries

Treat network position, device possession claims, and staff status as insufficient authority. Authenticate each actor and authorize each resource operation using current policy.

Service credentials are scoped to purpose and environment. Workers revalidate state before delivery; a trusted queue does not make an old command safe. Database roles separate migration, application, audit export, and backup duties.

Clients report capability and consent evidence, but the server remains responsible for grants, ownership, and revocation. Installation proof identifies a credential holder, not an untampered physical device. Attestation, if later adopted, is an additional signal with a documented failure path.

See [authorization](AUTHORIZATION.md), [API security](API_SECURITY.md), and [network architecture](../architecture/NETWORK_ARCHITECTURE.md). Avoid marketing “zero trust” as a completed certification.
