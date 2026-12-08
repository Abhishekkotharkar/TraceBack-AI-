# False-positive management

Define the event being detected before measuring quality: physical separation, low-battery reporting opportunity, or poor evidence quality are different targets. Record denominators and ground-truth collection methods.

Measure false alerts per user-hour, missed events, precision/recall where appropriate, detection delay, dismissals, and battery impact. Test quiet indoor use, crowded transit, weak GPS, radio interference, suspended apps, and low-power modes.

Use user feedback to adjust local preferences without silently training on sensitive trails. Provide cooldown, snooze, and a clear off switch. A false alert must not create a theft report or emergency escalation.

Acceptance thresholds are a Phase 10 decision based on evidence, not invented accuracy claims. See [separation guard](SEPARATION_GUARD.md), [risk scoring](RISK_SCORING.md), and [test strategy](../testing/TEST_STRATEGY.md).
