# Rate limiting

Policy P02 in [REQUIREMENTS.md](../../REQUIREMENTS.md) is the only numeric limit authority. Apply limits by purpose and multiple dimensions: IP/network, normalized phone keyed digest, account, installation, device, merchant, and tenant as appropriate.

Use atomic Redis operations for counters, with bounded key lifetime and no plaintext phone number in keys. OTP sends need account-independent responses so limits do not disclose membership. Challenge attempt limits also persist in durable challenge state. Account recovery code verification is limited to 5 attempts per 15 minutes for both the normalized account phone and trusted source IP; both dimensions are enforced in Redis per numeric policy P02 in [REQUIREMENTS.md](../../REQUIREMENTS.md).

When Redis is unavailable, fail closed on OTP, verification, and security-sensitive mutations. Document a deliberate fallback for ordinary reads rather than accidentally removing all controls. Edge throttles complement application checks.

Return 429 with a safe retry indication. Monitor aggregate denials and provider cost; do not log submitted OTPs or raw identifiers. See [API security](../security/API_SECURITY.md).

Safe-zone reads use an account/device limit of 120 per hour. Writes use 20 create and 40 update/delete operations per account/device per hour; alert-history reads use 120 per account/device per hour. Ownership, epoch, consent and installation checks still apply after throttling. Tune only through a requirement change in P02/TB-051 review.

The RIE assistant applies 30 requests per hour across account, device and trusted source-IP dimensions. It audits the authenticated query but does not persist question content. Ollama uses the same API limit; a classifier timeout falls back to local rules and must not be retried in a tight loop. See TB-053.
