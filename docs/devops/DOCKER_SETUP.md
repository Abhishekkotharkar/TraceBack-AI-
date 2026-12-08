# Docker setup

The local Compose stack contains PostgreSQL/PostGIS, Redis and FastAPI. PostgreSQL and Redis are on an internal network and have no host-published ports. FastAPI binds its development port to loopback. An optional `edge` profile adds Nginx; it requires TLS files and configuration review.

For local development, copy `.env.example` to `.env.traceback` and `.env.database.example` to `.env.database`, then replace all placeholder credentials with random local values. Keep both files outside version control. The API settings file contains credentials; the database file contains only the database initialization variables. Do not put API signing keys in the database container's environment.

The `edge` profile is not enabled by default. Before enabling it, replace `api.example.invalid` in `infrastructure/nginx/templates/traceback.conf.template` with the approved hostname, provision `/infrastructure/tls/fullchain.pem` and `privkey.pem` through an approved secret/certificate process, and set `TRACEBACK_TRUSTED_PROXY_CIDRS=172.30.123.2/32` in `.env.traceback`. The Nginx config overwrites `X-Forwarded-For` with its actual peer address; do not change it to append client-supplied forwarding headers. Confirm the fixed network does not overlap deployed networks and update both Nginx address and trusted CIDR together if it changes.

Example development commands from the repository root:

```powershell
docker compose -f infrastructure/docker-compose.yml up --build
docker compose -f infrastructure/docker-compose.yml --profile edge up --build
```

The second command exposes ports 80 and 443 and must only be used with a reviewed hostname and valid certificate. This configuration has not been built or runtime-tested in Phase 13 because the Docker daemon is unavailable. Pin production images by digest, set resource/health policies, and use managed secrets before deployment. A local Compose stack is not production readiness.

See [production readiness](PRODUCTION_READINESS.md), [deployment](DEPLOYMENT.md), and [network architecture](../architecture/NETWORK_ARCHITECTURE.md).
