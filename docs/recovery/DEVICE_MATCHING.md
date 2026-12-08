# Device matching

Match evidence can include authenticated registry references, owner-supplied purchase records, declared IMEI, installation key proof, and authorized management attestations. Each source has different trust and spoofing properties.

Separate candidate discovery from authorization. Similar model, serial declaration, or IMEI may flag a review but never grants location access, merges accounts, transfers ownership, or reconnects a reset installation.

The development API accepts a manual, checksum-validated IMEI from the authenticated current owner, stores it encrypted and returns only a masked suffix. Barcode/OCR extraction and purchase-document review are not yet implemented. No automatic consumer IMEI access is assumed.

Duplicate claims create a restricted dispute case. Reviewers see only necessary evidence and record reasons; automated scores cannot label a person a thief. The unknown result remains a valid outcome.

See [passport](DEVICE_PASSPORT.md), [owner lock](OWNER_LOCK.md), [risk scoring](../intelligence/RISK_SCORING.md), and TB-045 in [requirements](../../REQUIREMENTS.md).
