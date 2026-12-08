# User stories

| Story | Requirement | Verification focus |
| --- | --- | --- |
| As an owner without my phone, I can use a prepared fallback to sign in. | TB-003 | Lost-SIM recovery without weak bypass |
| As an owner, I can distinguish recent evidence from old evidence. | TB-010 | Timestamp, source, accuracy and stale-state UI |
| As a permission-denying user, I can still view my passport. | TB-007 | Denial path remains usable |
| As a seller, I can hand over ownership without keeping tracking access. | TB-017 | Epoch revocation and queued-event rejection |
| As a buyer, I can see uncertainty in a verification result. | TB-016 | Unknown is not described as clean |
| As a helper, I lose access when a grant expires. | TB-019 | API and subscription checks |
| As a finder, I can stop participation and purge queued reports. | TB-024 | Withdrawal and local queue behavior |
| As an operator, I can investigate abuse with minimal access. | TB-015 | Scoped approval and audit |

The [requirements register](../../REQUIREMENTS.md) owns acceptance; stories explain user intent. Prioritize stories with negative-case tests, not only successful screens.
