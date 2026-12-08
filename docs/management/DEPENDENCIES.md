# Dependencies

```mermaid
flowchart TD
  P00[00 Baseline] --> G[Explicit Phase 01 instruction]
  G --> P01[01 Foundation]
  P01 --> P02[02 Identity]
  P02 --> P03[03 Android]
  P02 --> P04[04 iOS]
  P03 --> P05[05 User web internal MVP]
  P04 --> P05
  P05 --> P06[06 Ownership and operations]
  P06 --> P07[07 Assistance]
  P06 --> P08[08 BLE research]
  P08 -->|Affirmative evidence gate| P09[09 Finding pilot]
  P05 --> P10[10 Intelligence]
  P06 --> P11[11 Enterprise]
  P05 --> P12[12 Review selected release scope]
  P07 -. if enabled .-> P12
  P09 -. if enabled .-> P12
  P10 -. if enabled .-> P12
  P11 -. if enabled .-> P12
  P12 --> P13[13 Staged release]
```

The iOS phase uses stable identity contracts and Android contract feedback, but native implementation need not wait for complete Android delivery once authorized. BLE-dependent separation features require Phase 08 evidence. Optional-track exclusion must be recorded in the release manifest.

External dependencies: SMS provider, Google identity configuration, APNs/FCM credentials, tile provider, macOS runner, physical devices, legal entity, security reviewers, and enterprise contracts. See [blockers](BLOCKERS.md).
