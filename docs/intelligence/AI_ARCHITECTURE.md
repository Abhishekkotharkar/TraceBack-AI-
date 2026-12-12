# Intelligence architecture

Start with explainable local rules for battery state, separation signals, and safe zones. No trained model, training dataset, or validated predictive accuracy exists in Phase 00.

The pipeline is consented input → quality checks → bounded rule/optional future model → confidence and explanation → user-controlled action. Safety and authorization checks remain outside model output.

Prefer on-device processing for sensitive context. Any later cloud learning proposal needs purpose-specific consent, minimization, dataset provenance, evaluation, bias analysis, and deletion handling. Do not train on raw recovery trails by default.

Model output cannot authorize tracking, transfer ownership, declare theft, or dispatch emergency services. See [risk scoring](RISK_SCORING.md), [false positives](FALSE_POSITIVES.md), and TB-026–TB-028 in [requirements](../../REQUIREMENTS.md).

## RIE Phase 7 recovery assistant

The web recovery assistant uses a deterministic rules engine to turn the authenticated owner's question into a bounded intent and a response assembled from FastAPI records. Device, ownership epoch, active account location consent, an active installation permission record, and the configured retention window are checked server-side for every request. No location/telemetry query runs if location access is inactive. Answers keep server-saved facts separate from accuracy interpretation, say that connection state is unknown without a heartbeat, and never infer intermediate route points. A server permission grant is not proof that the operating system still permits location; that state may change before another report arrives.

Ollama is optional, disabled by default, and used only after both a per-request owner checkbox and explicit deployment configuration. Its local endpoint is restricted to an explicitly configured loopback/private Ollama host. Only the bounded question text is sent for an allow-listed intent label; device identifiers, coordinates, telemetry, history and credentials are not passed. Ollama output is not shown as an answer or recommendation and cannot trigger a command. Timeout, malformed output or service failure falls back to local rules. No hosted/external AI provider is used. The application does not depend on Ollama.

Incident summaries are generated from the same authorized evidence only after a separate owner action and downloaded to the owner's browser. They are not sent to police, CEIR, a carrier or any other party. The assistant cannot identify suspected people, use CCTV or facial recognition, or execute Ring/Lost Mode/other commands. See [RIE API](../recovery-intelligence/RECOVERY_API.md), [RIE UI](../recovery-intelligence/RECOVERY_UI.md), TB-053 and AT-053.
