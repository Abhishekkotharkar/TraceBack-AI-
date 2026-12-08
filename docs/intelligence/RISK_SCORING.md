# Risk scoring

A proposed score ranks evidence quality or prompts owner review; it is not a probability of theft unless independently calibrated and validated for that exact use.

Possible inputs include report age, signal consistency, recent user actions, and known capability gaps. Exclude protected traits and speculative personal behavior. Missing inputs lower confidence rather than become suspicious by default.

Show contributing factors and permit dismissal. Scores cannot silently enable tracking, override transfer consent, accuse a merchant, or send emergency requests. Keep consequential authorization deterministic and separately tested.

Evaluation requires labeled, consented scenarios, calibration checks, and subgroup/device-condition analysis. See [AI architecture](AI_ARCHITECTURE.md), [false positives](FALSE_POSITIVES.md), and TB-028 in [requirements](../../REQUIREMENTS.md).
