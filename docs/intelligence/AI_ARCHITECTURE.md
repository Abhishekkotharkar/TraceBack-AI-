# Intelligence architecture

Start with explainable local rules for battery state, separation signals, and safe zones. No trained model, training dataset, or validated predictive accuracy exists in Phase 00.

The pipeline is consented input → quality checks → bounded rule/optional future model → confidence and explanation → user-controlled action. Safety and authorization checks remain outside model output.

Prefer on-device processing for sensitive context. Any later cloud learning proposal needs purpose-specific consent, minimization, dataset provenance, evaluation, bias analysis, and deletion handling. Do not train on raw recovery trails by default.

Model output cannot authorize tracking, transfer ownership, declare theft, or dispatch emergency services. See [risk scoring](RISK_SCORING.md), [false positives](FALSE_POSITIVES.md), and TB-026–TB-028 in [requirements](../../REQUIREMENTS.md).
