# Infrastructure

This directory contains the development Compose stack and an optional Nginx TLS edge profile. PostgreSQL/PostGIS and Redis remain private; the API is available only through loopback in local development or the edge network. The API container uses a non-root account and its Docker build context excludes secrets and `confidential/`.

Create local `.env.traceback` and `.env.database` files from the root examples before starting the stack. Do not add secrets, certificates, real user data, or location trails to version control or image layers. The edge profile requires a real hostname, mounted TLS certificate/key, and matching `TRACEBACK_TRUSTED_PROXY_CIDRS` in the API configuration.

The Compose and Nginx files have not been built or runtime-tested. This is not a production deployment. See the [Docker setup](../docs/devops/DOCKER_SETUP.md), [production readiness decision](../docs/devops/PRODUCTION_READINESS.md), and [Phase 13 report](../docs/management/PHASE_13.md).
