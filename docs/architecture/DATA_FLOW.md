# Data flow

Enrollment begins with an authenticated account and installation-key challenge. The backend records a cloud device and epoch, then binds a verified installation. Hardware declarations remain evidence attributes.

For an online observation, the mobile client checks consent and OS permission, validates its measurement, encrypts its local queue, and submits a uniquely identified signed event. The backend checks signature, replay, active epoch, consent, and retention before storing geography and emitting a redacted outbox event.

Owner views fetch only authorized current-epoch data. Browser events carry resource/version hints; the client refetches after authorization. Push notifications carry opaque command hints, not coordinates.

Transfer serializes on the device record, revokes old authority, creates the next epoch, and requires a newly verified installation. Late old-epoch reports are rejected. BLE reports remain ciphertext in a distinct pipeline.

See [identity](../security/DEVICE_IDENTITY.md), [event integrity](../backend/API_AUTHENTICATION.md), and [ownership transfer](../recovery/OWNERSHIP_TRANSFER.md).
